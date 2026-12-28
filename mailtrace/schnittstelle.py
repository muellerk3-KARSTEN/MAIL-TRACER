"""Alles, was das Fenster aufrufen kann. Eine Funktion je Aufruf; der Server prüft Zugang und Größe."""
from __future__ import annotations

import csv
import io
import os
import re
import string
import uuid
from pathlib import Path

from . import MailFehler, __version__, abfrage, anzeige, einlesen, quellen, speicher, suche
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
                   anhaenge_offen=b.wert("SELECT count(*) FROM anhang WHERE zustand='offen'"))
    return aus


@ruf
def anlegen(app, d):
    app.uebernimm(speicher.anlegen(Path(os.path.expanduser(d["pfad"])).absolute(), d.get("name", ""), d.get("passwort", "")))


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
        raise MailFehler("Es wird gerade schon eingelesen.")
    auftraege = d["quellen"]
    if d.get("adressen"):
        alt = b.einstellung("eigene_adressen", [])
        b.setze_einstellung("eigene_adressen", list(dict.fromkeys([*alt, *(a.lower() for a in d["adressen"] if "@" in a)])))
        b.setze_einstellung("adressen_gefragt", True)

    def arbeit(lauf):
        return [lauf.quelle(q["pfad"], q.get("name", "")) for q in auftraege if not lauf.halt][-1]
    app.starte_lauf(arbeit)
    return app.laufstand()


@ruf
def auffrischen(app, d):
    """Alle bekannten Quellen erneut ansehen. Unverändertes wird übersprungen."""
    b = app.bestand()
    q = b.alle("SELECT pfad, name FROM quelle WHERE art='ordner'")
    if not q and not b.wert("SELECT count(*) FROM anhang WHERE zustand='offen'"):
        raise MailFehler("Es gibt noch keine Quelle.")
    if app.lauf_aktiv():
        raise MailFehler("Es wird gerade schon eingelesen.")

    def arbeit(lauf):
        fehlt = []
        for x in q:
            if not Path(x["pfad"]).exists():
                fehlt.append(x["name"])
            elif not lauf.halt:
                lauf.quelle(x["pfad"], x["name"])
        return {**lauf.abschluss(), "nicht_erreichbar": fehlt}
    app.starte_lauf(arbeit)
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
        einlesen.nachfuehren(b)
    return {"eigene": b.einstellung("eigene_adressen", []), "vorschlag": einlesen.adressvorschlag(b)}


@ruf
def probleme(app, d):
    b = app.bestand()
    return {"probleme": b.alle("SELECT * FROM problem ORDER BY id DESC LIMIT 300"), "anhaenge": b.alle("SELECT zustand, count(*) anzahl FROM anhang WHERE eingebettet=0 GROUP BY zustand ORDER BY 2 DESC"),
            "quellen": b.alle("SELECT q.name, q.pfad, q.zuletzt, (SELECT count(DISTINCT f.mail) FROM fundort f JOIN ordner o ON o.id=f.ordner WHERE o.quelle=q.id) mails, (SELECT count(*) FROM datei WHERE quelle=q.id AND fertig=0) offen FROM quelle q ORDER BY q.name")}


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
        b.tue("DELETE FROM suche WHERE art='verlauf' AND abfrage=?", r["abfrage"], still=True)
        b.tue("INSERT INTO suche VALUES(?,?,?,'verlauf',?,?)", uuid.uuid4().hex, "", r["abfrage"], jetzt(), r["mails"], still=True)
        b.tue("DELETE FROM suche WHERE art='verlauf' AND id NOT IN (SELECT id FROM suche WHERE art='verlauf' ORDER BY zeit DESC, rowid DESC LIMIT 40)", still=True)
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
    return m


@ruf
def anhangtext(app, d):
    a = app.bestand().eins("SELECT name, text, zustand, hinweis FROM anhang WHERE id=?", int(d["id"]))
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


# ---------------------------------------------------------------- Ausgeben
@ruf
def ausgabe_eml(app, d):
    m = app.bestand().eins("SELECT sha, betreff, gesendet FROM mail WHERE id=?", int(d["id"]))
    if not m:
        raise MailFehler("Diese Nachricht gibt es nicht.")
    name = re.sub(r"[^\w .-]", "", m["betreff"])[:80].strip() or "Nachricht"
    return Datei(f"{m['gesendet'][:10]} {name}.eml".strip(), app.bestand().original(m["sha"]), "message/rfc822")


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

    def zelle(t):          # Excel darf fremden Text nicht als Formel ausführen
        return "'" + t if t[:1] in "=+-@\t\r" and t else t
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
            w.writerow([zelle("" if s is None else str(s)) for s in (m["gesendet"], m["von_name"], m["von"], an.get(k, ""), m["betreff"], m["anhaenge"], ordner.get(k, ""), m["mid"], m["sha"])])
    return Datei("Trefferliste.csv", ("\ufeff" + aus.getvalue()).encode("utf-8"), "text/csv; charset=utf-8")

