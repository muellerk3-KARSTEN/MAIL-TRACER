"""Alles, was das Fenster aufrufen kann. Eine Funktion je Aufruf; der Server prüft Zugang und Größe."""
from __future__ import annotations

import contextlib
import csv
import io
import os
import re
import string
import threading
import uuid
from pathlib import Path

from . import MailFehler, __version__, abfrage, akte, anzeige, auslesen, bericht, einlesen, quellen, speicher, suche, wissen
from .speicher import jetzt

FUNKTIONEN = {}


class Datei:
    def __init__(self, name: str, daten: bytes, typ: str = "application/octet-stream"):
        self.name, self.daten, self.typ = name, daten, typ


def ruf(f):
    FUNKTIONEN[f.__name__] = f
    return f


# ---------------------------------------------------------------- Bestand
@ruf
def stand(app, d):
    b, g = app.b, speicher.geraet()
    aus = {"version": __version__, "offen": bool(b), "gesperrt": app.gesperrt, "meldung": app.meldung, "bekannt": [x for x in g.get("bekannt", []) if speicher.ist_bestand(Path(x["pfad"]))], "ansicht": g.get("ansicht", {}),
           "vorschlag": str(Path.home() / "MailTrace-Bestand"), "lauf": app.laufstand()}
    if b:
        aus.update(name=b.info["name"], pfad=str(b.root), verschluesselt=bool(b.schluessel), mails=b.wert("SELECT count(*) FROM mail"), eigene=b.einstellung("eigene_adressen", []), adressen_gefragt=b.einstellung("adressen_gefragt", False),
                   groesse=(b.root / "bestand.db").stat().st_size, probleme=b.wert("SELECT count(*) FROM problem"), beispiel=b.einstellung("beispiel", False),
                   anhaenge_offen=b.wert("SELECT count(*) FROM anhang WHERE zustand='offen'"),
                   gesperrte=b.wert("SELECT count(*) FROM gesperrt"), scans=b.wert("SELECT count(*) FROM anhang WHERE " + einlesen.SCANS), texterkennung=all(app.texterkennung()), vorgaenge=b.wert("SELECT count(*) FROM vorgang"), veraltet=wissen.veraltet(b),
                   zweck=b.info.get("zweck", ""), entscheidungen=b.wert("SELECT count(*) FROM korrektur"))
    return aus


@ruf
def anlegen(app, d):
    app.uebernimm(speicher.anlegen(Path(os.path.expanduser(d["pfad"])).absolute(), d.get("name", ""), d.get("passwort", ""), d.get("zweck", ""), d.get("freigabe", "")))


@ruf
def oeffnen(app, d):
    app.oeffne(Path(d["pfad"]), d.get("passwort"))


@ruf
def schliessen(app, d):
    app.schliesse()


@ruf
def beispiel(app, d):
    """Ein eigener kleiner Bestand mit erfundenen Mails. Berührt keinen echten Bestand."""
    import shutil

    from . import beispiel as bsp
    ziel = speicher.konfig_ordner() / "beispiel"
    app.schliesse()
    if ziel.exists():
        shutil.rmtree(ziel)
    ordner = bsp.thunderbird(ziel / "mails")
    b = speicher.anlegen(ziel / "bestand", "Beispiel")
    b.setze_einstellung("beispiel", True)
    b.setze_einstellung("eigene_adressen", [bsp.ICH[1], bsp.ICH2[1]])
    b.setze_einstellung("adressen_gefragt", True)
    for k, n in ((ordner / "post.example", "Privat"), (ordner / "werkraum.example", "Büro")):
        einlesen.Lauf(b).quelle(str(k), n)
    app.uebernimm(b, merken=False)


@ruf
def ansicht(app, d):
    """Darstellung (Sprache, Farben, Breiten, Layouts) gilt für diesen Rechner und enthält keine Mailinhalte."""
    if len(str(d.get("werte"))) > 60_000 or not isinstance(d.get("werte"), dict):
        raise ValueError
    speicher.geraet_aendern(ansicht=d["werte"])


@ruf
def sichern(app, d):
    if app.lauf_aktiv():
        raise MailFehler("Gerade werden Mails eingelesen. Bitte danach sichern oder das Einlesen anhalten.")
    return {"pfad": str(app.bestand().sichere(Path(os.path.expanduser(d["pfad"]))))}


# ---------------------------------------------------------------- Einlesen
@ruf
def quellenwahl(app, d):
    return {"thunderbird": quellen.thunderbird()}


@ruf
def ordnerwahl(app, d):
    """Unterordner und Maildateien eines Ordners, für die Auswahl im Fenster."""
    p = d.get("pfad") or ""
    if not p:
        orte = [Path.home(), *(q for n in ("Documents", "Dokumente", "Downloads", "Desktop", "Schreibtisch") if (q := Path.home() / n).is_dir())]
        if os.name == "nt":
            orte += [q for c in string.ascii_uppercase if (q := Path(f"{c}:\\")).exists()]
        else:
            orte += [q for w in ("/media", "/mnt", f"/media/{Path.home().name}", f"/run/media/{Path.home().name}") if Path(w).is_dir() for q in Path(w).iterdir() if q.is_dir()]
        return {"pfad": "", "eltern": None, "eintraege": [{"name": q.name or str(q), "pfad": str(q), "ordner": True} for q in dict.fromkeys(orte)]}
    q = Path(p)
    if not q.is_dir():
        raise MailFehler("Diesen Ordner gibt es nicht.")
    eintraege = []
    try:
        for x in sorted(q.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
            if x.name.startswith((".", "$")) and x.name not in (".thunderbird",):
                continue
            if x.is_dir():
                eintraege.append({"name": x.name, "pfad": str(x), "ordner": True})
            elif x.suffix.lower() in (".eml", ".mbox", ".mbx", ".pst", ".ost", ".msg") or (not x.suffix and quellen.ist_mbox(x)):
                eintraege.append({"name": x.name, "pfad": str(x), "ordner": False, "fremd": x.suffix.lower().lstrip(".") in quellen.FREMD, "groesse": x.stat().st_size})
            if len(eintraege) >= 1000:
                break
    except PermissionError:
        raise MailFehler("Auf diesen Ordner darf das Programm nicht zugreifen.") from None
    return {"pfad": str(q), "eltern": str(q.parent) if q.parent != q else "", "eintraege": eintraege}


@ruf
def einlesen_starten(app, d):
    b = app.bestand()
    if app.lauf_aktiv():
        raise MailFehler("Es läuft gerade schon ein Vorgang. Bitte warten oder ihn anhalten.")
    auftraege = d["quellen"]
    if d.get("adressen"):
        alt = b.einstellung("eigene_adressen", [])
        b.setze_einstellung("eigene_adressen", list(dict.fromkeys([*alt, *(a.lower() for a in d["adressen"] if "@" in a)])))
        b.setze_einstellung("adressen_gefragt", True)

    app.starte_lauf({"tun": "einlesen", "quellen": [{"pfad": str(q["pfad"]), "name": str(q.get("name", ""))} for q in auftraege]})
    return app.laufstand()


@ruf
def auffrischen(app, d):
    """Alle bekannten Quellen erneut ansehen. Unverändertes wird übersprungen."""
    b = app.bestand()
    q = b.alle("SELECT pfad, name FROM quelle WHERE art='ordner'")
    if not q and not b.wert("SELECT count(*) FROM anhang WHERE zustand='offen'"):
        raise MailFehler("Es gibt noch keine Quelle.")
    app.starte_lauf({"tun": "auffrischen"})
    return app.laufstand()


@ruf
def lauf(app, d):
    return app.laufstand()


@ruf
def anhalten(app, d):
    if app.lauf:
        app.lauf.abbrechen()


@ruf
def ablegen(app, d):
    if app.lauf_aktiv():
        raise MailFehler("Gerade wird eingelesen. Bitte die Datei danach noch einmal hineinziehen.")
    x = einlesen.Lauf(app.bestand())
    x.abgelegt(re.sub(r"[\x00-\x1f]", "", d["name"])[:300], d["_rumpf"])
    return x.abschluss()


@ruf
def adressen(app, d):
    b = app.bestand()
    if "setze" in d:
        b.setze_einstellung("eigene_adressen", list(dict.fromkeys(a.strip().lower() for a in d["setze"] if "@" in a))[:50])
        b.setze_einstellung("adressen_gefragt", True)
        if not app.lauf_aktiv():          # wer „ich“ ist, entscheidet mit über Zusagen und Vorgänge
            einlesen.nachfuehren(b)
            _rechne_neu(app)
    return {"eigene": b.einstellung("eigene_adressen", []), "vorschlag": einlesen.adressvorschlag(b)}


@ruf
def probleme(app, d):
    b = app.bestand()
    return {"probleme": b.alle("SELECT * FROM problem ORDER BY id DESC LIMIT 300"), "anhaenge": b.alle("SELECT zustand, count(*) anzahl FROM anhang WHERE eingebettet=0 GROUP BY zustand ORDER BY 2 DESC"),
            "quellen": b.alle("SELECT q.id, q.name, q.pfad, q.zuletzt, (SELECT count(DISTINCT f.mail) FROM fundort f JOIN ordner o ON o.id=f.ordner WHERE o.quelle=q.id) mails, (SELECT count(*) FROM datei WHERE quelle=q.id AND fertig=0) offen FROM quelle q ORDER BY q.name")}


# ---------------------------------------------------------------- Suchen und Lesen
def _baum(d):
    if d.get("baum") is not None:
        return abfrage.pruefe(d["baum"])
    x = abfrage.lies(d.get("text", ""))
    if d.get("innerhalb"):
        y = abfrage.lies(d["innerhalb"])
        x = abfrage._fasse("und", [t for t in (y, x) if t]) if x or y else None
    return x


@ruf
def suchen(app, d):
    b = app.bestand()
    x = _baum(d)
    r = suche.suche(b, x, d.get("einheit", "mails"), d.get("sortierung", "datum"), max(0, int(d.get("ab", 0))), min(200, int(d.get("anzahl", 60))), bool(d.get("ungewisse")), bool(d.get("facetten", True)))
    if d.get("merken") and x:
        def merke():
            with contextlib.suppress(Exception), b.vorgang(still=True) as db:
                db.execute("DELETE FROM suche WHERE art='verlauf' AND abfrage=?", (r["abfrage"],))
                db.execute("INSERT INTO suche VALUES(?,?,?,'verlauf',?,?)", (uuid.uuid4().hex, "", r["abfrage"], jetzt(), r["mails"]))
                db.execute("DELETE FROM suche WHERE art='verlauf' AND id NOT IN (SELECT id FROM suche WHERE art='verlauf' ORDER BY zeit DESC, rowid DESC LIMIT 40)")
        # Während des Einlesens schreibt der andere Prozess. Die Suche wartet darauf nicht.
        threading.Thread(target=merke, daemon=True).start() if app.lauf_aktiv() else merke()
    return r


@ruf
def uebersetzen(app, d):
    """Text ⇄ Baum, ohne zu suchen. Für den Wechsel zwischen Abfragezeile und grafischer Suche."""
    x = _baum(d)
    return {"baum": x, "abfrage": abfrage.schreibe(x)}


@ruf
def mail(app, d):
    b = app.bestand()
    begriffe = None
    if d.get("abfrage"):
        begriffe = b.gemerkt(f"suche:{abfrage.schreibe(x)}", lambda: suche._werte(b, x))[0].begriffe if (x := abfrage.lies(d["abfrage"])) else None
    m = anzeige.nachricht_fuers_fenster(b, int(d["id"]), begriffe)
    if not m:
        raise MailFehler("Diese Nachricht gibt es nicht.")
    m.update(akte.fuer_mail(b, int(d["id"])))
    return m


@ruf
def anhangtext(app, d):
    a = app.bestand().eins("SELECT name, f_text(text) text, zustand, hinweis FROM anhang WHERE id=?", int(d["id"]))
    if not a:
        raise MailFehler("Diesen Anhang gibt es nicht.")
    a["text"] = a["text"][:400_000]
    return a


@ruf
def navigation(app, d):
    b = app.bestand()
    ordner = b.gemerkt("navigation", lambda: b.alle("SELECT q.id quelle, q.name konto, o.pfad, o.rolle, count(DISTINCT f.mail) anzahl, count(DISTINCT CASE WHEN f.gelesen=0 THEN f.mail END) ungelesen FROM fundort f JOIN ordner o ON o.id=f.ordner "
                                                    "JOIN quelle q ON q.id=o.quelle GROUP BY o.id ORDER BY q.name, CASE o.rolle WHEN 'eingang' THEN 0 WHEN 'gesendet' THEN 1 WHEN 'entwurf' THEN 2 WHEN 'archiv' THEN 3 WHEN '' THEN 4 ELSE 5 END, o.pfad"))
    labels = sorted(((k, m.bit_count()) for k, m in suche.mehrfach(b, "labels").items()), key=lambda x: -x[1])[:40]
    return {"ordner": ordner, "labels": labels, "gespeichert": b.alle("SELECT id, name, abfrage FROM suche WHERE art='gespeichert' ORDER BY lower(name)"), "verlauf": b.alle("SELECT abfrage, anzahl, zeit FROM suche WHERE art='verlauf' ORDER BY zeit DESC, rowid DESC LIMIT 15")}


@ruf
def suche_speichern(app, d):
    b = app.bestand()
    a = abfrage.schreibe(abfrage.lies(d["abfrage"]))
    if not a:
        raise MailFehler("Bitte zuerst etwas suchen, dann lässt sich die Suche speichern.")
    id = d.get("id") or uuid.uuid4().hex
    b.tue("INSERT INTO suche VALUES(?,?,?,'gespeichert',?,0) ON CONFLICT(id) DO UPDATE SET name=excluded.name, abfrage=excluded.abfrage", id, (d.get("name") or a).strip()[:120], a, jetzt(), still=True)
    return {"id": id}


@ruf
def suche_loeschen(app, d):
    b = app.bestand()
    if d.get("verlauf"):
        b.tue("DELETE FROM suche WHERE art='verlauf'", still=True)
    else:
        b.tue("DELETE FROM suche WHERE id=? AND art='gespeichert'", d["id"], still=True)


@ruf
def vorschlaege(app, d):
    """Vervollständigung: Personen, Domains, Ordner, Labels oder Wörter aus dem eigenen Bestand."""
    from .woerter import norm
    b, feld, w = app.bestand(), abfrage.ALIAS.get(d.get("feld", "").lower(), ""), norm(d.get("wert", ""))
    if feld in ("von", "an", "cc", "bcc", "beteiligt"):
        z = b.gemerkt("personenliste", lambda: [(n, a, z, f"{norm(n)} {norm(a)}") for n, a, z in b.zeilen("SELECT max(name), adresse, count(*) FROM adresse WHERE adresse<>'' GROUP BY adresse ORDER BY 3 DESC")])
        return [{"text": f"{n} <{a}>" if n else a, "wert": a, "anzahl": c} for n, a, c, k in z if all(t in k for t in w.split())][:8]
    if feld == "domain":
        z = b.gemerkt("domains", lambda: b.zeilen("SELECT domain, count(DISTINCT mail) FROM adresse WHERE domain<>'' GROUP BY 1 ORDER BY 2 DESC"))
        return [{"text": x, "wert": x, "anzahl": c} for x, c in z if w in norm(x)][:8]
    if feld in ("ordner", "label", "konto"):
        m = suche.mehrfach(b, {"label": "labels", "konto": "quellen"}.get(feld, feld))
        z = {}
        for k, v in m.items():
            n = k.split("\x1f")[-1]
            z[n] = z.get(n, 0) + v.bit_count()
        return [{"text": k, "wert": k, "anzahl": v} for k, v in sorted(z.items(), key=lambda x: -x[1]) if w in norm(k)][:8]
    if feld in ("hat", "ist", "typ"):
        return [{"text": k, "wert": k} for k in {"hat": abfrage.HAT, "ist": abfrage.IST, "typ": abfrage.TYPEN}[feld] if k.startswith(w)]
    return []


# ---------------------------------------------------------------- Vorgänge und Zusammenhänge
@ruf
def vorgaenge(app, d):
    b, treffer = app.bestand(), None
    if d.get("abfrage"):
        treffer = b.gemerkt(f"suche:{abfrage.schreibe(x)}", lambda: suche._werte(b, x))[1] if (x := abfrage.lies(d["abfrage"])) else None
    return akte.vorgaenge(b, str(d.get("text", "")), d.get("nur", ""), d.get("sortierung", "letzte"), max(0, int(d.get("ab", 0))), min(300, int(d.get("anzahl", 100))), treffer)


@ruf
def vorgang(app, d):
    return akte.akte(app.bestand(), int(d["id"]), str(d.get("stichtag") or ""))


@ruf
def entdeckungen(app, d):
    return akte.entdeckungen(app.bestand(), str(d.get("art", "")), min(400, int(d.get("anzahl", 40))))


@ruf
def personen(app, d):
    return akte.personen(app.bestand(), str(d.get("text", "")))


@ruf
def person(app, d):
    return akte.person(app.bestand(), str(d["adresse"]))


@ruf
def themen(app, d):
    return akte.themen(app.bestand(), str(d.get("stamm", "")))


def _rechne_neu(app):
    """Nach einer Entscheidung die Vorgänge neu zusammensetzen: kleine Bestände sofort, große im Hintergrund."""
    b = app.bestand()
    if b.wert("SELECT count(*) FROM mail") <= akte.KLEIN:
        akte.wissen.verknuepfe(b)
        return {"fertig": True}
    app.starte_lauf({"tun": "verknuepfen"})
    return {"fertig": False}


@ruf
def entscheiden(app, d):
    if app.lauf_aktiv():
        raise MailFehler("Gerade läuft ein Vorgang im Hintergrund. Bitte danach entscheiden.")
    b = app.bestand()
    r = _rechne_neu(app) if akte.entscheide(b, d) else {"fertig": True}
    if r["fertig"] and d.get("mail"):
        r["vorgang"] = b.wert("SELECT vorgang FROM vorgang_mail WHERE mail=?", int(d["mail"]))
    return r


@ruf
def entscheidungen(app, d):
    b = app.bestand()
    if d.get("zuruecknehmen"):
        if app.lauf_aktiv():
            raise MailFehler("Gerade läuft ein Vorgang im Hintergrund. Bitte danach entscheiden.")
        akte.zuruecknehmen(b, d["zuruecknehmen"])
        _rechne_neu(app)
    return akte.entscheidungen(b)


@ruf
def notiz(app, d):
    return akte.notiz(app.bestand(), d)


@ruf
def vergleich(app, d):
    """Zwei Suchen gegenüberstellen: neu, weggefallen, anders gruppiert. Die Unterschiede sind selbst wieder Suchen."""
    b = app.bestand()
    x, y = abfrage.lies(d["a"]), abfrage.lies(d["b"])
    if not x or not y:
        raise MailFehler("Zum Vergleichen braucht es zwei Suchen mit mindestens einer Bedingung.")
    m, n = (b.gemerkt(f"suche:{abfrage.schreibe(z)}", lambda z=z: suche._werte(b, z))[1] for z in (x, y))
    g = dict(b.zeilen("SELECT id, gespraech FROM mail"))
    from collections import Counter
    zx, zy = (Counter(g[i] for i in suche.mitglieder(z) if i in g) for z in (m, n))

    def ohne(p, q):
        return abfrage.schreibe(abfrage._fasse("und", [p, {"art": "nicht", "teil": q}]))
    return {"a": abfrage.schreibe(x), "b": abfrage.schreibe(y), "neu": (n & ~m).bit_count(), "weg": (m & ~n).bit_count(), "gleich": (m & n).bit_count(), "neu_abfrage": ohne(y, x), "weg_abfrage": ohne(x, y),
            "gespraeche_neu": len(zy.keys() - zx.keys()), "gespraeche_weg": len(zx.keys() - zy.keys()), "gespraeche_anders": sum(zx[k] != zy[k] for k in zx.keys() & zy.keys())}


# ---------------------------------------------------------------- Entfernen, Sicherung, Pflege
@ruf
def entfernen_vorschau(app, d):
    b = app.bestand()
    r = einlesen.betroffen(b, int(d["quelle"]) if d.get("quelle") else None, _auswahl(b, d))
    ids = r["mails"]
    return {"mails": len(ids), "bleiben": r["bleiben"], "notizen": sum(b.wert(f"SELECT count(*) FROM notiz n JOIN mail m ON m.abdruck=n.ziel WHERE m.id IN ({','.join('?' * len(t))})", *t) for t in (ids[i:i + 900] for i in range(0, len(ids), 900))) if ids else 0}


def _auswahl(b, d) -> list[int]:
    if d.get("abfrage"):
        x = abfrage.lies(d["abfrage"])
        if not x:
            raise MailFehler("Bitte zuerst eine Suche mit mindestens einer Bedingung eingeben.")
        return suche.mitglieder(suche._werte(b, x)[1])
    return [int(i) for i in d.get("mails", [])]


@ruf
def entfernen(app, d):
    """Entfernt aus dem Bestand von MailTrace, nie aus Thunderbird. Die erwartete Zahl muss stimmen, sonst passiert nichts."""
    b = app.bestand()
    quelle = int(d["quelle"]) if d.get("quelle") else None
    mails = _auswahl(b, d)
    if len(einlesen.betroffen(b, quelle, mails)["mails"]) != int(d["anzahl"]):
        raise MailFehler("Der Bestand hat sich inzwischen verändert. Bitte die Auswahl noch einmal prüfen.")
    app.starte_lauf({"tun": "entfernen", "quelle": quelle, "mails": mails if not quelle else None})
    return app.laufstand()


@ruf
def wieder_zulassen(app, d):
    """Einzeln entfernte Mails dürfen beim nächsten Einlesen wiederkommen."""
    with app.bestand().vorgang() as db:
        db.execute("DELETE FROM gesperrt")
        db.execute("UPDATE datei SET fertig=0, stelle=0, groesse=-1")


@ruf
def neu_auswerten(app, d):
    app.starte_lauf({"tun": "neuaufbau"})
    return app.laufstand()


@ruf
def scans_lesen(app, d):
    if not all(auslesen.texterkennung()):
        raise MailFehler("Auf diesem Rechner ist keine Texterkennung (Tesseract) installiert.")
    app.starte_lauf({"tun": "scans"})
    return app.laufstand()


@ruf
def sicherung_pruefen(app, d):
    p = Path(os.path.expanduser(d["pfad"]))
    info, schluessel = speicher.oeffne_schluessel(p, d.get("passwort"))
    return {**speicher.pruefe_dateien(p, schluessel), "name": info["name"], "pfad": str(p)}


@ruf
def wiederherstellen(app, d):
    ziel = Path(os.path.expanduser(d["ziel"])).absolute()
    r = speicher.wiederherstellen(Path(os.path.expanduser(d["pfad"])), ziel, d.get("passwort"))
    app.oeffne(ziel, d.get("passwort"))
    return r


# ---------------------------------------------------------------- Praxistest
@ruf
def praxistest(app, d):
    """Fragen, erwartete und gefundene Mails liegen nur im Bestand. Ausgegeben werden allein Zahlen."""
    b = app.bestand()
    if "setze" in d:
        if len(str(d["setze"])) > 500_000 or not isinstance(d["setze"], dict):
            raise ValueError
        b.setze_einstellung("praxistest", d["setze"])
    return b.einstellung("praxistest", {})


# ---------------------------------------------------------------- Ausgeben
def _heraus(name, daten, typ, d) -> Datei:
    """Einziger Weg nach draußen: auf Wunsch mit Passwort."""
    if d.get("passwort"):
        name, daten, typ = bericht.schuetze(name, daten, typ, str(d["passwort"]), d.get("sprache", "de"))
    return Datei(name, daten, typ)


@ruf
def ausgabe_bericht(app, d):
    return _heraus(*bericht.erstelle(app.bestand(), d), d)


@ruf
def ausgabe_text(app, d):
    """Eine im Fenster erzeugte Zahlentabelle (Praxistest), ohne Mailinhalte."""
    return _heraus(re.sub(r"[^\w .-]", "", d["name"])[:80], str(d["text"])[:500_000].encode("utf-8"), "text/markdown; charset=utf-8", d)


@ruf
def ausgabe_eml(app, d):
    m = app.bestand().eins("SELECT sha, betreff, gesendet FROM mail WHERE id=?", int(d["id"]))
    if not m:
        raise MailFehler("Diese Nachricht gibt es nicht.")
    name = re.sub(r"[^\w .-]", "", m["betreff"])[:80].strip() or "Nachricht"
    return _heraus(f"{m['gesendet'][:10]} {name}.eml".strip(), app.bestand().original(m["sha"]), "message/rfc822", d)


@ruf
def ausgabe_csv(app, d):
    """Trefferliste als Tabelle (UTF-8 mit Kennung, Semikolon: öffnet sich in Excel richtig)."""
    b = app.bestand()
    x = _baum(d)
    a, t, u = suche._werte(b, x)
    ids = suche._geordnet(b, u if d.get("ungewisse") else t, "datum", a)
    aus = io.StringIO()
    w = csv.writer(aus, delimiter=";")
    w.writerow(["Datum (UTC)", "Von", "Adresse", "An", "Betreff", "Anhänge", "Ordner", "Message-ID", "SHA-256 des Originals"])

    for i in range(0, len(ids), 500):
        block = ids[i:i + 500]
        p = ",".join("?" * len(block))
        an, ordner = {}, {}
        for m, s in b.zeilen(f"SELECT mail, group_concat(adresse, ', ') FROM adresse WHERE rolle='an' AND mail IN ({p}) GROUP BY mail", *block):
            an[m] = s
        for m, s in b.zeilen(f"SELECT f.mail, group_concat(DISTINCT o.pfad) FROM fundort f JOIN ordner o ON o.id=f.ordner WHERE f.mail IN ({p}) GROUP BY f.mail", *block):
            ordner[m] = s
        z = {m["id"]: m for m in b.alle(f"SELECT id, gesendet, von_name, von, betreff, anhaenge, mid, sha FROM mail WHERE id IN ({p})", *block)}
        for k in block:
            m = z[k]
            w.writerow([bericht.zelle(s) for s in (m["gesendet"], m["von_name"], m["von"], an.get(k, ""), m["betreff"], m["anhaenge"], ordner.get(k, ""), m["mid"], m["sha"])])
    return _heraus("Trefferliste.csv", ("\ufeff" + aus.getvalue()).encode("utf-8"), "text/csv; charset=utf-8", d)

