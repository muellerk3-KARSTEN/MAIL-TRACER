"""Einlesen: Quelle → Nachricht → Bestand → Suchverzeichnis → Gespräche → Anhänge.

Wiederaufnahme: Alle paar hundert Nachrichten wird zusammen mit den Nachrichten auch die Stelle in der Datei
festgeschrieben. Ein Abbruch kostet höchstens die Arbeit seit dem letzten Festschreiben, nie den Bestand.
Doppeltes wird zu einer Nachricht mit mehreren Fundorten. Gelöscht wird beim Einlesen nie etwas.
"""
from __future__ import annotations

import hashlib
import io
import json
import logging
import time
import uuid
from pathlib import Path

from . import MailFehler, auslesen, erkennung, nachricht, outlook, quellen, satz
from .speicher import Bestand, jetzt, packe

log = logging.getLogger("mailtrace")
BUENDEL, SEKUNDEN = 400, 2.0
# Kleine und eingebettete Bilder sind Logos, keine Schreiben.
SCANS = "eingebettet=0 AND groesse>8000 AND hinweis NOT LIKE '%exterkennung hat keinen%' AND ((zustand='ohne_text' AND endung IN ('pdf','png','jpg','jpeg','tif','tiff','bmp','webp')) OR (zustand='teilweise' AND endung='pdf'))"
UNGELESEN = "('offen','ohne_text','verschluesselt','fehler','nicht_unterstuetzt','zu_gross','teilweise')"


class Lauf:
    """Ein Einlesevorgang mit Fortschritt. abbrechen() wirkt nach dem laufenden Bündel."""

    def __init__(self, b: Bestand):
        self.b, self.halt, self.kennung = b, False, uuid.uuid4().hex[:12]
        self.phase, self.menge, self.von, self.jetzt = "sucht", 0, 0, ""
        self.zahl = {"neu": 0, "doppelt": 0, "unveraendert": 0, "geloescht": 0, "fehler": 0, "anhaenge": 0, "dateien": 0, "gesperrt": 0, "bewegt": 0}
        self.fremd: list[dict] = []
        self.ocr = False

    def abbrechen(self):
        self.halt = True

    def zustand(self) -> dict:
        return {"phase": self.phase, "menge": self.menge, "von": self.von, "jetzt": self.jetzt, "zahl": self.zahl, "stand": self.b.stand}

    # ------------------------------------------------ Quelle
    def quelle(self, pfad: str, name: str = "", abschliessen: bool = True) -> dict | None:
        wurzel = Path(pfad)
        if not wurzel.exists():
            raise MailFehler("Diesen Ordner oder diese Datei gibt es nicht. Ist der Datenträger angeschlossen?")
        if wurzel.resolve() == self.b.root.resolve() or self.b.root.resolve() in wurzel.resolve().parents:
            raise MailFehler("Das ist der Bestand von MailTrace selbst. Bitte den Ordner mit den Mails wählen.")
        funde, self.fremd = quellen.untersuche(wurzel)
        if not funde:
            if self.fremd:
                raise MailFehler("Hier liegen nur Dateien, die MailTrace noch nicht lesen kann: {0}.", self.fremd[0]["art"])
            raise MailFehler("Hier wurden keine E-Mails gefunden. Lesbar sind Thunderbird-Ordner, MBOX, EML, Maildir und Outlook-Dateien (PST, OST, MSG).")
        q = self._quelle_id(str(wurzel), name or wurzel.name, "ordner")
        ordner, bekannt = {}, {z[0]: z[1:] for z in self.b.zeilen("SELECT pfad, id, groesse, zeit, fertig, stelle, lauf FROM datei WHERE quelle=?", q)}
        self.phase, self.von, self.b.im_lauf = "liest", 0, True
        offen = []
        for f in funde:
            st = f["pfad"].stat()
            alt = bekannt.get(str(f["pfad"]))
            if alt and alt[1] == st.st_size and abs(alt[2] - st.st_mtime) < 0.001 and alt[3]:
                self.zahl["unveraendert"] += 1
                continue
            offen.append((f, st, alt))
            self.von += st.st_size
        for f, st, alt in offen:
            if self.halt:
                break
            self.jetzt = f["ordner"]
            if f["ordner"] not in ordner:
                ordner[f["ordner"]] = self._ordner_id(q, f["ordner"])
            self._datei(q, ordner[f["ordner"]], f, st, alt)
        self._buendel_ende()
        self.b.tue("UPDATE quelle SET zuletzt=? WHERE id=?", jetzt(), q)
        return self.abschluss() if abschliessen else None

    def abgelegt(self, name: str, daten: bytes) -> None:
        """Eine ins Fenster gezogene Datei (EML oder MBOX). Danach abschluss() aufrufen."""
        self.phase = "liest"
        q = self._quelle_id("ablage:", "Hineingezogen", "ablage")
        o = self._ordner_id(q, "Hineingezogen")
        pfad = "ablage:" + hashlib.sha256(daten).hexdigest()
        if name.rsplit(".", 1)[-1].lower() in quellen.FREMD:
            raise MailFehler("Hier liegen nur Dateien, die MailTrace noch nicht lesen kann: {0}.", quellen.FREMD[name.rsplit(".", 1)[-1].lower()])
        with self.b.vorgang() as db:
            db.execute("INSERT OR IGNORE INTO datei(quelle, ordner, pfad, art, groesse) VALUES(?,?,?,?,?)", (q, o, pfad, "ablage", len(daten)))
            did = db.execute("SELECT id FROM datei WHERE pfad=?", (pfad,)).fetchone()[0]
            if daten.lstrip()[:5] == b"From " and not name.lower().endswith(".eml"):
                for stelle, _, roh in quellen.mbox(io.BytesIO(daten)):
                    self._nachricht(db, o, did, name, stelle, roh, None)
            else:
                self._nachricht(db, o, did, name, 0, daten, None)
            db.execute("DELETE FROM fundort WHERE datei=? AND lauf<>?", (did, self.kennung))
            db.execute("UPDATE datei SET fertig=1 WHERE id=?", (did,))

    def _quelle_id(self, pfad: str, name: str, art: str) -> int:
        self.b.tue("INSERT INTO quelle(name, art, pfad, angelegt) VALUES(?,?,?,?) ON CONFLICT(pfad) DO NOTHING", name, art, pfad, jetzt())
        return self.b.wert("SELECT id FROM quelle WHERE pfad=?", pfad)

    def _ordner_id(self, q: int, pfad: str) -> int:
        self.b.tue("INSERT INTO ordner(quelle, pfad, rolle) VALUES(?,?,?) ON CONFLICT DO NOTHING", q, pfad, quellen.rolle(pfad))
        return self.b.wert("SELECT id FROM ordner WHERE quelle=? AND pfad=?", q, pfad)

    # ------------------------------------------------ eine Datei
    _db = None

    def _buendel_anfang(self):
        if self._db is None:
            self._vorgang = self.b.vorgang()
            self._db = self._vorgang.__enter__()
            self._seit, self._zaehler = time.monotonic(), 0
        return self._db

    def _buendel_ende(self):
        if self._db is not None:
            self._db = None
            self._vorgang.__exit__(None, None, None)

    def _buendel_verwerfen(self, fehler):
        if self._db is not None:
            self._db = None
            try:
                self._vorgang.__exit__(type(fehler), fehler, fehler.__traceback__)
            except type(fehler):
                pass

    def _datei(self, q: int, o: int, f: dict, st, alt) -> None:
        pfad, db = str(f["pfad"]), self._buendel_anfang()
        ab, lauf = 0, self.kennung
        if alt and not alt[3] and alt[1] == st.st_size and abs(alt[2] - st.st_mtime) < 0.001:
            ab, lauf = alt[4], alt[5]          # unterbrochen: an derselben Stelle weiter
        did = alt[0] if alt else db.execute("INSERT INTO datei(quelle, ordner, pfad, art) VALUES(?,?,?,?)", (q, o, pfad, f["art"])).lastrowid
        db.execute("UPDATE datei SET groesse=?, zeit=?, fertig=0, stelle=?, lauf=?, fehler='' WHERE id=?", (st.st_size, st.st_mtime, ab, lauf, did))
        anfang, self._lauf = self.menge, lauf
        self.menge = anfang + ab
        try:
            with open(pfad, "rb") as strom:
                if f["art"] == "mbox":
                    for stelle, naechste, roh in quellen.mbox(strom, ab):
                        db = self._buendel_anfang()
                        self._nachricht(db, o, did, pfad, stelle, roh, None)
                        self.menge = anfang + naechste
                        self._zaehler += 1
                        if self._zaehler >= BUENDEL or time.monotonic() - self._seit > SEKUNDEN:
                            # naechste zeigt hinter die From-Zeile der folgenden Mail; gemerkt wird deren Anfang.
                            db.execute("UPDATE datei SET stelle=? WHERE id=?", (self._zeilenanfang(strom, naechste, st.st_size), did))
                            self._buendel_ende()
                            if self.halt:
                                return
                elif f["art"] in ("pst", "msg"):
                    self._outlook(q, f, did, pfad)
                    if self.halt:
                        return
                else:
                    roh = strom.read(quellen.MAX_MAIL + 1)
                    self._nachricht(db, o, did, pfad, 0, roh if len(roh) <= quellen.MAX_MAIL else None, quellen.maildir_zustand(Path(pfad).name) if f["art"] == "maildir" else None)
                    self._zaehler += 1
        except (OSError, ValueError) as fehler:
            db = self._buendel_anfang()
            text = fehler.strerror if isinstance(fehler, OSError) and fehler.strerror else str(fehler)
            db.execute("UPDATE datei SET fehler=? WHERE id=?", (text, did))
            self._problem(db, pfad, 0, "datei", satz("Diese Datei ließ sich nicht vollständig lesen: {0}", text))
            return
        finally:
            self.menge = anfang + st.st_size if not self.halt else self.menge
        db = self._buendel_anfang()
        nach = Path(pfad).stat() if Path(pfad).exists() else None
        if not nach or nach.st_size != st.st_size or abs(nach.st_mtime - st.st_mtime) >= 0.001:
            # Thunderbird hat währenddessen geschrieben. Gelesenes bleibt, die Datei gilt aber nicht als fertig.
            self.zahl["bewegt"] += 1
            db.execute("UPDATE datei SET fertig=0, stelle=0, groesse=-1 WHERE id=?", (did,))
            self._problem(db, pfad, 0, "bewegt", "Diese Datei hat sich beim Lesen verändert, vermutlich durch das laufende Mailprogramm. Bitte später noch einmal nach neuen Mails sehen.")
            return
        # Erst jetzt, da die Datei ganz gelesen ist, gelten die alten Fundorte darin als überholt.
        db.execute("DELETE FROM fundort WHERE datei=? AND lauf<>?", (did, lauf))
        db.execute("UPDATE datei SET fertig=1, stelle=? WHERE id=?", (st.st_size, did))
        self.zahl["dateien"] += 1
        if self._zaehler >= BUENDEL or time.monotonic() - self._seit > SEKUNDEN:
            self._buendel_ende()

    def _outlook(self, q: int, f: dict, did: int, pfad: str) -> None:
        """PST-Dateien lassen sich nicht mitten im Lesen fortsetzen. Nach einem Abbruch beginnt die Datei von vorn; schon Vorhandenes wird erkannt."""
        ordner, unlesbar = {}, 0
        for n, m in enumerate(outlook.lies_datei(Path(pfad), f["art"])):
            if m["keine_mail"]:
                if f["art"] == "msg":
                    self._problem(self._buendel_anfang(), pfad, 0, "outlook", "Diese Outlook-Datei enthält keine Mail, sondern zum Beispiel einen Termin, Kontakt oder eine Aufgabe.")
                continue
            unlesbar += not m["lesbar"]
            name = "/".join(filter(None, (f["ordner"], m["ordner"])))
            if name not in ordner:
                ordner[name] = self._ordner_id(q, name)
            if m["lesbar"]:
                z = {"gelesen": bool(m["gelesen"]) if f["art"] == "pst" else None, "markiert": None, "geloescht": False, "labels": []}
                self._nachricht(self._buendel_anfang(), ordner[name], did, pfad, n, m["roh"], z)
                self._zaehler += 1
            self.jetzt = name
            if self._zaehler >= BUENDEL or time.monotonic() - self._seit > SEKUNDEN:
                self._buendel_ende()
                self._buendel_anfang()
            if self.halt:
                return
        if unlesbar:
            self._problem(self._buendel_anfang(), pfad, 0, "outlook", satz("{0} Nachrichten in dieser Outlook-Datei ließen sich nicht lesen.", unlesbar))

    @staticmethod
    def _zeilenanfang(strom, stelle: int, groesse: int) -> int:
        if stelle >= groesse:
            return groesse
        merke = strom.tell()
        strom.seek(max(0, stelle - 500))
        stueck = strom.read(stelle - max(0, stelle - 500))
        strom.seek(merke)
        return max(0, stelle - 500) + stueck.rindex(b"From ")

    def _problem(self, db, datei, stelle, art, text):
        self.zahl["fehler"] += 1
        db.execute("INSERT INTO problem(zeit, datei, stelle, art, text) VALUES(?,?,?,?,?)", (jetzt(), datei, stelle, art, text))

    _lauf = ""

    # ------------------------------------------------ eine Nachricht
    def _nachricht(self, db, ordner: int, datei: int, name: str, stelle: int, roh: bytes | None, zustand: dict | None) -> None:
        lauf = self._lauf or self.kennung
        if roh is None:
            return self._problem(db, name, stelle, "gross", "Eine Nachricht ist größer als 250 MB und wurde übersprungen.")
        rein, zusatz = nachricht.verwaltung_trennen(roh)
        z = zustand or nachricht.zustand(zusatz)
        if z["geloescht"]:
            self.zahl["geloescht"] += 1
            return
        sha = hashlib.sha256(rein).hexdigest()
        if db.execute("SELECT 1 FROM gesperrt WHERE sha=?", (sha,)).fetchone():
            self.zahl["gesperrt"] += 1
            return
        treffer = db.execute("SELECT id FROM mail WHERE sha=?", (sha,)).fetchone() or db.execute("SELECT mail FROM fundort WHERE sha=? LIMIT 1", (sha,)).fetchone()
        if treffer:
            mid = treffer[0]
        else:
            try:
                n = nachricht.lies(rein)
            except Exception as fehler:
                if rein.strip():
                    self._problem(db, name, stelle, "nachricht", satz("Eine Nachricht ließ sich nicht lesen: {0}", type(fehler).__name__))
                return
            gleich = db.execute("SELECT id FROM mail WHERE abdruck=?", (n["abdruck"],)).fetchone()
            self.b.lege_original_ab(sha, rein)
            mid = gleich[0] if gleich else self._neu(db, n, sha)
            treffer = gleich
        self.zahl["doppelt" if treffer else "neu"] += 1
        db.execute("INSERT INTO fundort(mail, ordner, datei, stelle, sha, zusatz, labels, gelesen, markiert, lauf) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (mid, ordner, datei, stelle, sha, zusatz.decode("latin-1"), json.dumps(z["labels"], ensure_ascii=False), z["gelesen"], z["markiert"], lauf))

    def _neu(self, db, n: dict, sha: str) -> int:
        mid = db.execute("INSERT INTO mail(abdruck, sha, mid, antwort_auf, bezuege, betreff, thema, von_name, von, domain, gesendet, zone, empfangen, groesse, liste, frage, anhaenge, offen, vorschau, maengel, importiert) "
                         "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         (n["abdruck"], sha, n["mid"], n["antwort_auf"], json.dumps(n["bezuege"]), n["betreff"], n["thema"], n["von_name"], n["von"], n["domain"], n["gesendet"], n["zone"], n["empfangen"], n["groesse"],
                          n["liste"], n["frage"], sum(not a["eingebettet"] for a in n["anhaenge"]), sum(not a["eingebettet"] for a in n["anhaenge"]), n["vorschau"], json.dumps(n["maengel"]), jetzt())).lastrowid
        db.execute("INSERT INTO inhalt VALUES(?,?,?,?,?)", (mid, packe(n["eigen"]), packe(n["zitat"]), packe(n["signatur"]), json.dumps([[a, len(t)] for a, t in n["abschnitte"]])))
        leute = [("von", n["von_name"], n["von"]), *n["empfaenger"]]
        db.executemany("INSERT INTO adresse VALUES(?,?,?,?,?)", [(mid, r, nm, a, a.rsplit("@", 1)[-1] if a else "") for r, nm, a in leute])
        db.executemany("INSERT INTO anhang(mail, nr, name, typ, endung, groesse, sha, eingebettet) VALUES(?,?,?,?,?,?,?,?)",
                       [(mid, a["nr"], a["name"], a["typ"], a["endung"], a["groesse"], a["sha"], a["eingebettet"]) for a in n["anhaenge"]])
        for feld in ("betreff", "eigen", "zitat", "signatur"):
            _funde(db, mid, feld, n[feld], n["gesendet"])
        db.execute("INSERT INTO volltext(rowid, betreff, eigen, zitat, signatur, personen, dateiname, anhang) VALUES(?,?,?,?,?,?,?,'')",
                   (mid, n["betreff"], n["eigen"], n["zitat"], n["signatur"], _personen(leute), "\n".join(a["name"] for a in n["anhaenge"])))
        return mid

    # ------------------------------------------------ danach
    def abschluss(self) -> dict:
        try:
            self._buendel_ende()
            self.phase = "ordnet"
            from . import wissen
            unveraendert = not any(self.zahl.get(k) for k in ("neu", "doppelt", "geloescht", "entfernt", "dateien")) and not wissen.faellig(self.b)
            if not unveraendert:
                nachfuehren(self.b)
            self._anhaenge()
            if not self.halt and (not unveraendert or wissen.faellig(self.b)):
                self.phase, self.menge, self.von, self.jetzt = "verknuepft", 0, 0, ""
                wissen.berechne(self.b, self)
        finally:
            self.b.im_lauf = False
        self.phase = "fertig"
        return {**self.zahl, "abgebrochen": self.halt, "fremd": self.fremd[:50], "fremd_anzahl": len(self.fremd)}

    def _anhaenge(self) -> None:
        """Liest noch offene Anhänge. Gleiche Dateien nur einmal. Kann jederzeit unterbrochen und fortgesetzt werden."""
        offen = self.b.zeilen("SELECT a.id, a.mail, a.nr, a.endung, a.typ, a.sha, a.name FROM anhang a WHERE a.zustand='offen' ORDER BY a.mail DESC")
        self.phase, self.menge, self.von = "anhaenge", 0, len(offen)
        leser, je_mail = auslesen.Leser(), {}
        for z in offen:
            je_mail.setdefault(z[1], []).append(z)
        try:
            for mail, teile in je_mail.items():
                if self.halt:
                    return
                baum, ergebnis = None, []
                for aid, _, nr, endung, typ, sha, name in teile:
                    self.jetzt = name
                    r = self.b.zeilen("SELECT zustand, hinweis, f_text(text) FROM anhang WHERE sha=? AND endung=? AND zustand<>'offen' LIMIT 1", sha, endung)
                    if r:
                        r = r[0]
                    elif not auslesen.art(endung, typ) or (auslesen.art(endung, typ) == "bild" and not self.ocr):
                        r = auslesen.lies(b"", endung, typ)
                    else:
                        if baum is None:
                            baum = anhangdaten(self.b, mail)
                        r = leser.lies(baum.get(nr, b""), endung, typ, self.ocr)
                    ergebnis.append((aid, name, r))
                    self.menge += 1
                    self.zahl["anhaenge"] += 1
                gesendet = self.b.wert("SELECT gesendet FROM mail WHERE id=?", mail)
                # still: Während des Lesens bleiben Suchergebnisse stehen; nach jedem Block werden sie einmal aufgefrischt.
                with self.b.vorgang(still=self.menge % 200 > len(teile)) as db:
                    for aid, name, (zustand, hinweis, text) in ergebnis:
                        db.execute("UPDATE anhang SET zustand=?, hinweis=?, text=? WHERE id=?", (zustand, hinweis, packe(text), aid))
                        if text:
                            _funde(db, mail, "anhang", text, gesendet, aid)
                    db.execute(f"UPDATE mail SET offen=(SELECT count(*) FROM anhang WHERE mail=? AND eingebettet=0 AND zustand IN {UNGELESEN}) WHERE id=?", (mail, mail))
                    if any(r[2] for _, _, r in ergebnis):
                        verzeichne(db, mail)
            with self.b.vorgang() as db:
                _wortschatz(db)
        finally:
            leser.beenden()


def _personen(leute) -> str:
    return "\n".join(f"{n} {a}" for r, n, a in leute if r != "antwort")


def _funde(db, mail: int, feld: str, text: str, gesendet: str, anhang: int = 0) -> None:
    db.executemany("INSERT INTO fund(mail, art, wert, norm, zahl, waehrung, feld, anhang, von, bis, methode, sicher) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                   [(mail, f["art"], f["wert"], f["norm"], f["zahl"], f["waehrung"], feld, anhang, f["von"], f["bis"], f["methode"], f["sicher"]) for f in erkennung.finde(text, gesendet)])


def verzeichne(db, mail: int) -> None:
    """Schreibt den Eintrag im Suchverzeichnis neu, mit den Texten der Anhänge."""
    m = db.execute("SELECT m.betreff, f_text(i.eigen), f_text(i.zitat), f_text(i.signatur) FROM mail m JOIN inhalt i ON i.mail=m.id WHERE m.id=?", (mail,)).fetchone()
    leute = db.execute("SELECT rolle, name, adresse FROM adresse WHERE mail=?", (mail,)).fetchall()
    anh = db.execute("SELECT name, f_text(text) FROM anhang WHERE mail=?", (mail,)).fetchall()
    db.execute("DELETE FROM volltext WHERE rowid=?", (mail,))
    db.execute("INSERT INTO volltext(rowid, betreff, eigen, zitat, signatur, personen, dateiname, anhang) VALUES(?,?,?,?,?,?,?,?)",
               (mail, *m, _personen(leute), "\n".join(a[0] for a in anh), "\n".join(a[1] for a in anh)))


def _wortschatz(db) -> None:
    db.execute("INSERT OR IGNORE INTO wort SELECT term, f_norm(term), f_stamm(term) FROM wortschatz WHERE length(term) <= 60")


def anhangdaten(b: Bestand, mail: int) -> dict[int, bytes]:
    from email import message_from_bytes
    m = message_from_bytes(b.original(b.wert("SELECT sha FROM mail WHERE id=?", mail)))
    noetig = {z[0] for z in b.zeilen("SELECT nr FROM anhang WHERE mail=?", mail)}
    return {nr: nachricht.anhangbytes(t) for nr, t in enumerate(nachricht.teile(m)) if nr in noetig}


# ---------------------------------------------------------------- Beziehungen zwischen Nachrichten
def nachfuehren(b: Bestand) -> None:
    """Status aus den Fundorten, Richtung, Gespräche, beantwortete Fragen, Wortschatz."""
    zeilen = b.zeilen("SELECT id, mid, antwort_auf, bezuege, von, gesendet FROM mail")
    eltern: dict = {}

    def wurzel(x):
        while eltern.setdefault(x, x) != x:
            eltern[x] = eltern[eltern[x]]
            x = eltern[x]
        return x
    vorhanden, antworten = set(), {}
    for id, mid, auf, bez, von, _ in zeilen:
        k = mid or f"#{id}"
        if mid:
            vorhanden.add(mid)
        bezug = json.loads(bez) if bez != "[]" else []
        for x in dict.fromkeys([auf, *bezug]):
            if x and x != k:
                eltern[wurzel(x)] = wurzel(k)
                antworten.setdefault(x, []).append((von, _))
    erste: dict = {}
    for id, mid, *_ in sorted(zeilen, key=lambda z: (z[5] or "9", z[0])):
        erste.setdefault(wurzel(mid or f"#{id}"), id)
    gruppe = [(erste[wurzel(mid or f"#{id}")], int(any(v and v != von and (not z or not ges or z >= ges) for v, z in antworten.get(mid, ())) if mid else 0), id) for id, mid, _, _, von, ges in zeilen]
    alt = {z[0]: z[1:] for z in b.zeilen("SELECT id, gespraech, beantwortet FROM mail")}
    fehlend = [(m, erste[w]) for m in antworten if m not in vorhanden and (w := wurzel(m)) in erste]
    eigene = [a.lower() for a in b.einstellung("eigene_adressen", [])]
    with b.vorgang() as db:
        db.executemany("UPDATE mail SET gespraech=?, beantwortet=? WHERE id=?", [g for g in gruppe if alt.get(g[2]) != (g[0], g[1])])
        db.execute("DELETE FROM fehlend")
        db.executemany("INSERT OR IGNORE INTO fehlend VALUES(?,?)", fehlend)
        # Gelesen ist, was an einem Fundort gelesen ist. Steht es nirgends, bleibt es unbekannt.
        db.execute("UPDATE mail SET gelesen=f.g, markiert=f.m FROM (SELECT mail, max(gelesen) g, max(markiert) m FROM fundort GROUP BY mail) f WHERE f.mail=mail.id AND (mail.gelesen IS NOT f.g OR mail.markiert IS NOT f.m)")
        richtungen(db, eigene)
        _wortschatz(db)


def richtungen(db, eigene: list[str]) -> None:
    if not eigene:
        db.execute("UPDATE mail SET richtung='' WHERE richtung<>''")
        return
    p = ",".join("?" * len(eigene))
    db.execute(f"UPDATE mail SET richtung=CASE WHEN von='' THEN '' WHEN von IN ({p}) THEN 'gesendet' ELSE 'empfangen' END", eigene)


def adressvorschlag(b: Bestand) -> list[dict]:
    """Welche Adressen gehören vermutlich mir? Absender aus „Gesendet“-Ordnern und Empfänger im Posteingang."""
    return b.alle("SELECT adresse, sum(n) anzahl FROM (SELECT m.von adresse, count(*)*5 n FROM mail m JOIN fundort f ON f.mail=m.id JOIN ordner o ON o.id=f.ordner WHERE o.rolle='gesendet' AND m.von<>'' GROUP BY 1 "
                  "UNION ALL SELECT a.adresse, count(*) FROM adresse a JOIN fundort f ON f.mail=a.mail JOIN ordner o ON o.id=f.ordner WHERE o.rolle='eingang' AND a.rolle='an' AND a.adresse<>'' GROUP BY 1) GROUP BY 1 ORDER BY 2 DESC LIMIT 12")


# ---------------------------------------------------------------- Entfernen und neu aufbauen
JE_MAIL = ("inhalt", "adresse", "anhang", "fund", "fundort", "aussage", "vorgang_mail")


def betroffen(b: Bestand, quelle: int | None = None, mails: list[int] | None = None) -> dict:
    """Was beim Entfernen verschwindet und was bleibt. Ändert nichts."""
    if quelle:
        # Entfernt wird nur, was in keiner anderen Quelle liegt.
        alle = {z[0] for z in b.zeilen("SELECT DISTINCT f.mail FROM fundort f JOIN ordner o ON o.id=f.ordner WHERE o.quelle=?", quelle)}
        sonst = {z[0] for z in b.zeilen("SELECT DISTINCT f.mail FROM fundort f JOIN ordner o ON o.id=f.ordner WHERE o.quelle<>?", quelle)}
        return {"mails": sorted(alle - sonst), "bleiben": len(alle & sonst)}
    da = {z[0] for z in b.zeilen("SELECT id FROM mail")}
    return {"mails": sorted(da & set(mails or [])), "bleiben": 0}


def entferne(lauf: Lauf, quelle: int | None = None, mails: list[int] | None = None) -> dict:
    """Löscht aus dem Bestand, nie aus der Quelle. Einzeln Entferntes wird gemerkt, damit es nicht wiederkommt."""
    b = lauf.b
    weg = betroffen(b, quelle, mails)
    ids = weg["mails"]
    lauf.phase, lauf.von = "entfernt", len(ids)
    with b.vorgang() as db:
        db.execute("CREATE TEMP TABLE weg(id INTEGER PRIMARY KEY)")
        try:
            db.executemany("INSERT INTO weg VALUES(?)", [(i,) for i in ids])
            if quelle:
                db.execute("DELETE FROM fundort WHERE ordner IN (SELECT id FROM ordner WHERE quelle=?)", (quelle,))
                db.execute("DELETE FROM datei WHERE quelle=?", (quelle,))
                db.execute("DELETE FROM ordner WHERE quelle=?", (quelle,))
                db.execute("DELETE FROM quelle WHERE id=?", (quelle,))
            else:
                db.execute("INSERT OR IGNORE INTO gesperrt SELECT sha, ? FROM mail WHERE id IN (SELECT id FROM weg) UNION SELECT sha, ? FROM fundort WHERE mail IN (SELECT id FROM weg)", (jetzt(), jetzt()))
            db.execute("DELETE FROM korrektur WHERE a IN (SELECT abdruck FROM mail JOIN weg USING(id)) OR b IN (SELECT abdruck FROM mail JOIN weg USING(id))")
            db.execute("DELETE FROM notiz WHERE ziel IN (SELECT abdruck FROM mail JOIN weg USING(id))")
            for t in JE_MAIL:
                db.execute(f"DELETE FROM {t} WHERE mail IN (SELECT id FROM weg)")
            for t in ("beziehung", "widerspruch"):
                db.execute(f"DELETE FROM {t} WHERE a IN (SELECT id FROM weg) OR b IN (SELECT id FROM weg)")
            db.execute("DELETE FROM volltext WHERE rowid IN (SELECT id FROM weg)")
            db.execute("DELETE FROM mail WHERE id IN (SELECT id FROM weg)")
            db.execute("DELETE FROM original WHERE sha NOT IN (SELECT sha FROM mail) AND sha NOT IN (SELECT sha FROM fundort)")
            db.execute("DELETE FROM dokument WHERE sha NOT IN (SELECT sha FROM anhang)")
            # SQLite vergibt frei gewordene Nummern am Ende neu.
            db.execute("UPDATE einstellung SET wert=min(CAST(wert AS INTEGER), (SELECT coalesce(max(id),0) FROM mail)) WHERE id IN ('aussagen_bis','schlagwort_bis')")
            # Gelöschte Wörter stünden sonst noch im Verzeichnis.
            db.execute("INSERT INTO volltext(volltext) VALUES('optimize')")
            db.execute("DELETE FROM wort WHERE wort NOT IN (SELECT term FROM wortschatz)")
        finally:
            db.execute("DROP TABLE weg")
    lauf.menge = len(ids)
    lauf.zahl["entfernt"] = len(ids)
    erg = lauf.abschluss()
    aufraeumen(b)
    return {**erg, "entfernt": len(ids), "bleiben": weg["bleiben"]}


def aufraeumen(b: Bestand) -> None:
    """Gibt frei gewordenen Platz an die Festplatte zurück. Gelingt es gerade nicht, holt es der nächste Lauf nach."""
    frei, seiten = b.wert("PRAGMA freelist_count"), b.wert("PRAGMA page_count")
    try:
        with b.schreibsperre:
            if frei > 0.1 * seiten:
                b.db.execute("VACUUM")
            b.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except Exception as f:
        log.warning("Aufräumen: %s", type(f).__name__)


def baue_neu(lauf: Lauf) -> dict:
    """Suchverzeichnis, erkannte Nummern und Wortschatz neu aus den gespeicherten Texten. Originale und Korrekturen bleiben."""
    b = lauf.b
    ids = [z[0] for z in b.zeilen("SELECT id FROM mail ORDER BY id")]
    lauf.phase, lauf.von = "baut", len(ids)
    with b.vorgang() as db:
        db.execute("INSERT INTO volltext(volltext) VALUES('delete-all')")
        for t in ("fund", "wort", "dokument", "aussage", "schlagwort"):
            db.execute(f"DELETE FROM {t}")
        db.execute("DELETE FROM einstellung WHERE id IN ('aussagen_bis','schlagwort_bis')")
        for n, i in enumerate(ids):
            m = db.execute("SELECT betreff, gesendet FROM mail WHERE id=?", (i,)).fetchone()
            t = db.execute("SELECT f_text(eigen), f_text(zitat), f_text(signatur) FROM inhalt WHERE mail=?", (i,)).fetchone()
            for feld, text in zip(("betreff", "eigen", "zitat", "signatur"), (m[0], *t)):
                _funde(db, i, feld, text, m[1])
            for aid, text in db.execute("SELECT id, f_text(text) FROM anhang WHERE mail=?", (i,)).fetchall():
                if text:
                    _funde(db, i, "anhang", text, m[1], aid)
            verzeichne(db, i)
            lauf.menge = n + 1
        _wortschatz(db)
    return lauf.abschluss()
