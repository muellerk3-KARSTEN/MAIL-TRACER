"""Was das Fenster über Vorgänge, Personen, Themen und Entdeckungen wissen will. Liest nur; Entscheidungen siehe unten."""
from __future__ import annotations

import datetime as dt
import json
import re
import uuid
from collections import Counter, defaultdict

from . import MailFehler, aussagen, wissen
from .speicher import Bestand, jetzt
from .woerter import norm, zerlege

KLEIN = 4000          # bis zu so vielen Mails wird nach einer Korrektur sofort neu gerechnet


def _p(n) -> str:
    return ",".join("?" * len(n))


def eigene(b: Bestand) -> set[str]:
    return {a.lower() for a in b.einstellung("eigene_adressen", [])}


# ---------------------------------------------------------------- Listen
def vorgaenge(b: Bestand, text: str = "", nur: str = "", sortierung: str = "letzte", ab: int = 0, anzahl: int = 100, treffer: int | None = None) -> dict:
    z = b.alle("SELECT * FROM vorgang")
    if treffer is not None:
        drin = {v for v, m in b.zeilen("SELECT vorgang, mail FROM vorgang_mail") if treffer >> m & 1}
        z = [v for v in z if v["id"] in drin]
    if text := norm(text).strip():
        worte = zerlege(text)
        namen = defaultdict(set)
        for v, n, a in b.zeilen("SELECT DISTINCT x.vorgang, a.name, a.adresse FROM vorgang_mail x JOIN adresse a ON a.mail=x.mail"):
            namen[v].add(norm(f"{n} {a}"))
        nummern = defaultdict(str)
        for v, w in b.zeilen("SELECT DISTINCT x.vorgang, f.wert FROM vorgang_mail x JOIN fund f ON f.mail=x.mail WHERE f.art LIKE 'referenz:%' OR f.art='kennzeichen'"):
            nummern[v] += " " + norm(w)
        z = [v for v in z if all(w in f"{norm(v['titel'])} {norm(v['worte'])} {' '.join(namen[v['id']])} {nummern[v['id']]}" for w in worte)]
    if nur in ("offen", "widersprueche"):
        z = [v for v in z if v[nur]]
    z.sort(key=lambda v: (v[sortierung] or "") if sortierung in ("letzte", "erste") else v[sortierung] if sortierung in ("mails", "offen", "widersprueche") else v["letzte"], reverse=True)
    if sortierung == "titel":
        z.sort(key=lambda v: norm(v["titel"]))
    aus = z[ab:ab + anzahl]
    wer = defaultdict(Counter)
    ich = eigene(b)
    if aus:
        for v, n, a in b.zeilen(f"SELECT x.vorgang, m.von_name, m.von FROM vorgang_mail x JOIN mail m ON m.id=x.mail WHERE x.vorgang IN ({_p(aus)})", *[v["id"] for v in aus]):
            if a not in ich:
                wer[v][n or a] += 1
    for v in aus:
        v["worte"] = json.loads(v["worte"])
        v["beteiligte"] = [n for n, _ in wer[v["id"]].most_common(4)]
    return {"anzahl": len(z), "zeilen": aus, "gesamt": b.wert("SELECT count(*) FROM vorgang")}


def _mails(b: Bestand, vid: int, tag: str) -> list[dict]:
    m = b.alle("SELECT m.id, m.betreff, m.von, m.von_name, m.gesendet, m.empfangen, m.zone, m.richtung, m.anhaenge, m.offen, m.gespraech, m.vorschau, m.abdruck, m.antwort_auf, m.maengel, x.status FROM vorgang_mail x JOIN mail m ON m.id=x.mail WHERE x.vorgang=? ORDER BY m.gesendet='', m.gesendet, m.id", vid)
    return [x for x in m if not tag or (x["gesendet"] and x["gesendet"][:10] <= tag)]


def akte(b: Bestand, vid: int, tag: str = "") -> dict:
    """Eine Vorgangsakte. Mit Stichtag nur, was bis dahin geschrieben war; Zusagen gelten dann als offen, wenn der Vollzug erst später kam."""
    v = b.eins("SELECT * FROM vorgang WHERE id=?", vid)
    if not v:
        raise MailFehler("Diesen Vorgang gibt es nicht mehr. Vermutlich wurde er durch neue Mails oder eine Korrektur anders zusammengesetzt.")
    if tag:
        try:
            dt.date.fromisoformat(tag)
        except ValueError:
            raise MailFehler("Bitte ein Datum wählen.") from None
    mails = _mails(b, vid, tag)
    alle_mails = b.wert("SELECT count(*) FROM vorgang_mail WHERE vorgang=?", vid)
    ids = [m["id"] for m in mails]
    ich = eigene(b)
    aus = {**v, "worte": json.loads(v["worte"]), "stichtag": tag, "spaeter": alle_mails - len(mails), "mails_liste": mails}
    if not ids:
        return {**aus, "aussagen": [], "widersprueche": [], "dokumente": [], "nummern": [], "termine": [], "beteiligte": [], "netz": [], "luecken": [], "notizen": [], "vorschlaege": []}
    p = _p(ids)
    aus["aussagen"] = _aussagen(b, ids, ich, bool(tag))
    aus["widersprueche"] = b.alle(f"SELECT * FROM widerspruch WHERE vorgang=? AND a IN ({p}) AND b IN ({p}) ORDER BY id", vid, *ids, *ids)
    aus["dokumente"] = _dokumente(b, ids)
    aus["nummern"] = b.alle(f"SELECT min(wert) wert, norm, group_concat(DISTINCT art) arten, count(DISTINCT mail) mails, min(mail) mail FROM fund WHERE (art LIKE 'referenz:%' OR art='iban' OR (art='kennzeichen' AND norm GLOB '*[A-Z]*' AND length(norm)>=5)) AND feld<>'signatur' AND mail IN ({p}) GROUP BY norm ORDER BY 4 DESC, 1 LIMIT 40", *ids)
    aus["termine"] = _termine(b, ids)
    leute = defaultdict(lambda: {"namen": Counter(), "mails": 0, "geschrieben": 0})
    for m, r, n, a in b.zeilen(f"SELECT mail, rolle, name, adresse FROM adresse WHERE rolle<>'antwort' AND adresse<>'' AND mail IN ({p})", *ids):
        x = leute[a]
        x["namen"][n] += bool(n)
        x["mails"] += 1
        x["geschrieben"] += r == "von"
    aus["beteiligte"] = sorted(({"adresse": a, "name": next((n for n, _ in x["namen"].most_common(1)), ""), "mails": x["mails"], "geschrieben": x["geschrieben"], "ich": a in ich, "firma": "" if a.rsplit("@", 1)[-1] in wissen.FREIE else a.rsplit("@", 1)[-1]} for a, x in leute.items()), key=lambda x: (x["ich"], -x["mails"]))[:60]
    kanten = b.alle(f"SELECT id, a, b, art, wert, status, gewicht, mehr FROM beziehung WHERE a IN ({p}) AND b IN ({p}) AND status<>'verworfen' ORDER BY gewicht DESC", *ids, *ids)
    da = {m["id"] for m in mails}
    nach_mid = dict(b.zeilen(f"SELECT mid, id FROM mail WHERE id IN ({p}) AND mid<>''", *ids))
    aus["netz"] = [{**k, "mehr": json.loads(k["mehr"])} for k in kanten] + [{"a": nach_mid[m["antwort_auf"]], "b": m["id"], "art": "antwort", "wert": "", "status": "belegt", "gewicht": 200, "mehr": {}} for m in mails if m["antwort_auf"] in nach_mid and nach_mid[m["antwort_auf"]] != m["id"]]
    aus["luecken"] = _luecken(b, mails)
    aus["notizen"] = b.alle(f"SELECT n.id, n.text, n.zeit, m.id mail FROM notiz n JOIN mail m ON m.abdruck=n.ziel WHERE m.id IN ({p}) ORDER BY n.zeit", *ids)
    aus["vorschlaege"] = [] if tag else _vorschlaege(b, ids, da)
    return aus


def _aussagen(b: Bestand, ids: list[int], ich: set[str], neu: bool) -> list[dict]:
    p = _p(ids)
    z = b.alle(f"SELECT a.id, a.mail, a.art, a.text, a.regel, a.frist, a.wer, a.status, a.stand, a.durch, a.grund, a.von, a.bis, m.gesendet, m.von_name, m.richtung, m.abdruck, m.gespraech FROM aussage a JOIN mail m ON m.id=a.mail WHERE a.mail IN ({p}) ORDER BY m.gesendet, a.id", *ids)
    if neu:
        # Stand zum Stichtag: dieselbe Rechnung, nur ohne alles Spätere.
        lage = wissen._Lage(b, ich, ids)
        urteil = {(x, y): w for x, y, w in wissen.korrekturen(b)["aussage"]}
        adr = defaultdict(set)
        for m, a in b.zeilen(f"SELECT mail, adresse FROM adresse WHERE rolle IN ('an','cc') AND mail IN ({p})", *ids):
            adr[m].add(wissen.partei(a, ich))
        for a in z:
            u = urteil.get((a["abdruck"], wissen.aussage_schluessel(a["art"], a["text"])), "")
            a.update(partei=wissen.partei(a["wer"], ich), urteil="" if u == "erledigt" else u)
        ant = wissen._antworten(lage, 0, z)
        z = wissen.bewerte(z, adr, ant, wissen._taten(b, lage, z, ids, adr))
        for a in z:
            for k in ("sachen", "gegen", "partei", "urteil"):
                a.pop(k, None)
    return [a for a in z if a["art"] != "beilage"]


def _dokumente(b: Bestand, ids: list[int]) -> list[dict]:
    p, je = _p(ids), {}
    for a in b.alle(f"SELECT a.id, a.mail, a.sha, a.name, a.endung, a.groesse, a.zustand, a.hinweis, m.gesendet, m.von, m.von_name FROM anhang a JOIN mail m ON m.id=a.mail WHERE a.eingebettet=0 AND a.mail IN ({p}) ORDER BY m.gesendet, a.nr", *ids):
        je.setdefault(a["sha"], {**a, "mal": 0, "mails": []})
        je[a["sha"]]["mal"] += 1
        je[a["sha"]]["mails"].append(a["mail"])
    for k in b.alle(f"SELECT id, a, b, wert, mehr FROM beziehung WHERE art='fassung' AND status<>'verworfen' AND a IN ({p}) AND b IN ({p})", *ids, *ids):
        x, y = json.loads(k["mehr"])["sha"]
        if x in je and y in je:
            alt, neu = (b.wert("SELECT f_text(text) FROM anhang WHERE sha=? AND text<>'' LIMIT 1", s) or "" for s in (x, y))
            je[y]["aeltere"] = {"name": je[x]["name"], "mail": je[x]["mail"], "gleich": json.loads(k["mehr"])["gleich"], "geaendert": wissen.geaendert(alt, neu)[:30]}
    return list(je.values())


def _termine(b: Bestand, ids: list[int]) -> list[dict]:
    """Im Text genannte Tage mit ihrem Satz. Ereignisdatum, nicht Versanddatum."""
    aus, texte = [], {}
    for f in b.alle(f"SELECT f.mail, f.art, f.norm, f.wert, f.von, f.sicher, m.gesendet, m.von_name, m.von absender FROM fund f JOIN mail m ON m.id=f.mail WHERE f.art IN ('frist','datum') AND f.feld='eigen' AND f.mail IN ({_p(ids)}) ORDER BY f.norm, f.mail LIMIT 200", *ids):
        t = texte.setdefault(f["mail"], b.inhalt(f["mail"])["eigen"] or "")
        s = next(((v, e) for v, e in aussagen.saetze(t) if v <= f["von"] < e), (max(0, f["von"] - 60), f["von"] + 60))
        aus.append({"tag": f["norm"], "art": f["art"], "mail": f["mail"], "satz": re.sub(r"\s+", " ", t[s[0]:s[1]])[:240], "sicher": f["sicher"], "von": f["von_name"] or f["absender"]})
    return aus


def _luecken(b: Bestand, mails: list[dict]) -> list[dict]:
    aus = []
    for g in {m["gespraech"] for m in mails}:
        if n := b.wert("SELECT count(*) FROM fehlend WHERE gespraech=?", g):
            aus.append({"art": "fehlend", "anzahl": n, "mail": next((m["id"] for m in mails if m["gespraech"] == g and m["antwort_auf"] and b.wert("SELECT 1 FROM fehlend WHERE mid=?", m["antwort_auf"])), g)})
    for m in mails:
        if m["offen"]:
            aus.append({"art": "unlesbar", "anzahl": m["offen"], "mail": m["id"]})
        elif not m["anhaenge"] and b.wert("SELECT 1 FROM aussage WHERE mail=? AND regel='Anlage'", m["id"]) and re.search(r"\banbei|\bim anhang|\bin der anlage|\bbeigefügt|\battached|\benclosed|\badjunt", b.inhalt(m["id"])["eigen"] or "", re.I):
            aus.append({"art": "ohne_anhang", "anzahl": 1, "mail": m["id"]})
        if "datum" in json.loads(m["maengel"]):
            aus.append({"art": "ohne_datum", "anzahl": 1, "mail": m["id"]})
    return aus


def _vorschlaege(b: Bestand, ids: list[int], da: set[int]) -> list[dict]:
    """Was dazugehören könnte, aber nicht belegt ist."""
    p, aus = _p(ids), {}
    for k in b.alle(f"SELECT k.a, k.b, k.art, k.wert, k.mehr, k.gewicht FROM beziehung k WHERE (k.a IN ({p}) OR k.b IN ({p})) AND k.status<>'verworfen' AND k.gewicht>0 ORDER BY k.gewicht DESC LIMIT 400", *ids, *ids):
        innen, aussen = (k["a"], k["b"]) if k["a"] in da else (k["b"], k["a"])
        if aussen in da:
            continue
        aus.setdefault(aussen, {"id": aussen, "innen": innen, "gruende": []})["gruende"].append({"art": k["art"], "wert": k["wert"]})
    if not aus:
        return []
    for z in b.alle(f"SELECT m.id, m.betreff, m.von, m.von_name, m.gesendet, (SELECT vorgang FROM vorgang_mail WHERE mail=m.id LIMIT 1) vorgang FROM mail m WHERE m.id IN ({_p(aus)})", *aus):
        aus[z["id"]].update(z)
    return sorted(aus.values(), key=lambda x: -len(x["gruende"]))[:20]


def fuer_mail(b: Bestand, mail: int) -> dict:
    """Beim Lesen einer Mail: zu welcher Sache sie gehört, was offen ist, was widerspricht."""
    v = b.eins("SELECT v.id, v.titel, v.mails, v.offen, v.widersprueche, v.erste, v.letzte FROM vorgang v JOIN vorgang_mail x ON x.vorgang=v.id WHERE x.mail=?", mail)
    aus = {"vorgang": v, "aussagen": b.alle("SELECT id, art, text, frist, status, stand, durch, regel FROM aussage WHERE mail=? AND art<>'beilage' ORDER BY id", mail),
           "widersprueche": b.alle("SELECT id, a, b, art, text_a, text_b, status FROM widerspruch WHERE (a=? OR b=?) AND status<>'verworfen'", mail, mail)}
    kanten = b.alle("SELECT a, b, art, wert, status, gewicht, mehr FROM beziehung WHERE (a=? OR b=?) AND status<>'verworfen' AND gewicht>0", mail, mail)
    g = {z[0] for z in b.zeilen("SELECT id FROM mail WHERE gespraech=(SELECT gespraech FROM mail WHERE id=?)", mail)}
    verwandt: dict[int, dict] = {}
    for k in kanten:
        x = k["b"] if k["a"] == mail else k["a"]
        if x not in g:
            verwandt.setdefault(x, {"id": x, "gruende": [], "belegt": False})["gruende"].append({"art": k["art"], "wert": k["wert"]})
            verwandt[x]["belegt"] |= k["status"] in ("belegt", "bestaetigt")
    if v:
        # Alles Übrige aus demselben Vorgang, auch wenn es nur über Zwischenstufen zusammenhängt.
        for (x,) in b.zeilen("SELECT mail FROM vorgang_mail WHERE vorgang=? LIMIT 400", v["id"]):
            if x not in g:
                verwandt.setdefault(x, {"id": x, "gruende": [{"art": "vorgang", "wert": v["titel"]}], "belegt": True})
    if verwandt:
        for z in b.alle(f"SELECT id, betreff, von, von_name, gesendet, gespraech FROM mail WHERE id IN ({_p(verwandt)})", *verwandt):
            verwandt[z["id"]].update(z)
    aus["verwandt"] = sorted(verwandt.values(), key=lambda r: (not r["belegt"], r["gesendet"]))[:60]
    aus["notizen"] = b.alle("SELECT n.id, n.text, n.zeit FROM notiz n JOIN mail m ON m.abdruck=n.ziel WHERE m.id=? ORDER BY n.zeit", mail)
    return aus


# ---------------------------------------------------------------- Entdecken
def entdeckungen(b: Bestand, art: str = "", anzahl: int = 40) -> dict:
    """Begründete Vorschläge, die noch niemand bestätigt oder verworfen hat."""
    heute = dt.date.today().isoformat()
    aus = {}
    if art in ("", "verbindung"):
        z = b.alle("SELECT k.id, k.a, k.b, k.art, k.wert, k.mehr, k.gewicht, x.betreff betreff_a, x.von_name name_a, x.von von_a, x.gesendet zeit_a, y.betreff betreff_b, y.von_name name_b, y.von von_b, y.gesendet zeit_b FROM beziehung k JOIN mail x ON x.id=k.a JOIN mail y ON y.id=k.b "
                   "WHERE k.status='hinweis' AND k.gewicht>0 AND k.gewicht<? AND x.gespraech<>y.gespraech ORDER BY k.gewicht DESC, y.gesendet DESC LIMIT 4000", wissen.GRENZE)
        von = dict(b.zeilen("SELECT mail, vorgang FROM vorgang_mail"))
        z = [k for k in z if von.get(k["a"], -k["a"]) != von.get(k["b"], -k["b"])]
        aus["verbindung"] = {"anzahl": len(z), "zeilen": [{**k, "mehr": json.loads(k["mehr"])} for k in z[:anzahl]]}
    if art in ("", "widerspruch"):
        z = b.alle("SELECT w.*, v.titel, x.gesendet zeit_a, x.von_name name_a, x.von von_a, y.gesendet zeit_b, y.von_name name_b, y.von von_b FROM widerspruch w JOIN vorgang v ON v.id=w.vorgang JOIN mail x ON x.id=w.a JOIN mail y ON y.id=w.b WHERE w.status='hinweis' ORDER BY y.gesendet DESC")
        aus["widerspruch"] = {"anzahl": len(z), "zeilen": z[:anzahl]}
    if art in ("", "offen"):
        z = b.alle("SELECT a.id, a.mail, a.art, a.text, a.frist, a.stand, a.regel, m.gesendet, m.von_name, m.von, m.richtung, m.betreff, (SELECT vorgang FROM vorgang_mail WHERE mail=m.id LIMIT 1) vorgang FROM aussage a JOIN mail m ON m.id=a.mail WHERE a.stand IN ('offen','verschoben') AND a.status<>'verworfen' AND a.frist<>'' ORDER BY a.frist DESC")
        for a in z:
            a["ueberfaellig"] = a["frist"] < heute
        aus["offen"] = {"anzahl": len(z), "zeilen": z[:anzahl]}
    if art in ("", "person"):
        z = gleiche_personen(b)
        aus["person"] = {"anzahl": len(z), "zeilen": z[:anzahl]}
    return aus


def gleiche_personen(b: Bestand) -> list[dict]:
    """Derselbe Name, verschiedene Adressen. Ob es dieselbe Person ist, weiß nur der Mensch."""
    entschieden = {frozenset((x, y)) for x, y, _ in wissen.korrekturen(b)["person"]}
    ich, je = eigene(b), defaultdict(dict)
    for n, a, z, l in b.zeilen("SELECT name, adresse, count(DISTINCT mail), max(mail) FROM adresse WHERE name<>'' AND adresse<>'' AND rolle<>'antwort' GROUP BY name, adresse"):
        w = zerlege(norm(n))
        if len(w) >= 2 and "@" not in n and a not in ich:
            x = je[" ".join(sorted(w))].setdefault(a, {"adresse": a, "name": n, "mails": 0, "mail": l})
            x["mails"] += z
    aus = []
    for leute in je.values():
        l = sorted(leute.values(), key=lambda x: -x["mails"])
        for y in l[1:4]:
            if frozenset((l[0]["adresse"], y["adresse"])) not in entschieden:
                aus.append({"a": l[0], "b": y})
    return sorted(aus, key=lambda x: -x["b"]["mails"])


def verbunden(b: Bestand, adresse: str) -> list[str]:
    """Alle bestätigten Adressen derselben Person."""
    netz = defaultdict(set)
    for x, y, w in wissen.korrekturen(b)["person"]:
        if w == "gleich":
            netz[x].add(y)
            netz[y].add(x)
    offen, da = [adresse], {adresse}
    while offen:
        for y in netz[offen.pop()] - da:
            da.add(y)
            offen.append(y)
    return [adresse, *sorted(da - {adresse})]


def personen(b: Bestand, text: str = "", anzahl: int = 100) -> dict:
    z = b.gemerkt("personen", lambda: b.alle("SELECT a.adresse, max(a.name) name, count(DISTINCT a.mail) mails, sum(a.rolle='von') geschrieben, min(CASE WHEN m.gesendet<>'' THEN m.gesendet END) erste, max(m.gesendet) letzte FROM adresse a JOIN mail m ON m.id=a.mail WHERE a.adresse<>'' AND a.rolle<>'antwort' GROUP BY a.adresse ORDER BY 3 DESC"))
    ich, w = eigene(b), zerlege(norm(text))
    z = [x for x in z if x["adresse"] not in ich and all(t in norm(f"{x['name']} {x['adresse']}") for t in w)]
    return {"anzahl": len(z), "zeilen": z[:anzahl]}


def person(b: Bestand, adresse: str) -> dict:
    adr = verbunden(b, adresse.lower())
    p = _p(adr)
    z = b.eins(f"SELECT count(DISTINCT a.mail) mails, count(DISTINCT CASE WHEN a.rolle='von' THEN a.mail END) geschrieben, min(CASE WHEN m.gesendet<>'' THEN m.gesendet END) erste, max(m.gesendet) letzte FROM adresse a JOIN mail m ON m.id=a.mail WHERE a.adresse IN ({p})", *adr)
    if not z["mails"]:
        raise MailFehler("Zu dieser Adresse gibt es keine Mails.")
    d = adresse.rsplit("@", 1)[-1].lower()
    return {**z, "adressen": adr, "namen": [x[0] for x in b.zeilen(f"SELECT name FROM adresse WHERE name<>'' AND adresse IN ({p}) GROUP BY name ORDER BY count(*) DESC LIMIT 5", *adr)], "firma": "" if d in wissen.FREIE else d,
            "kollegen": [] if d in wissen.FREIE else b.alle(f"SELECT adresse, max(name) name, count(DISTINCT mail) mails FROM adresse WHERE domain=? AND adresse NOT IN ({p}) GROUP BY adresse ORDER BY 3 DESC LIMIT 20", d, *adr),
            "jahre": b.zeilen(f"SELECT substr(m.gesendet,1,4) j, count(DISTINCT m.id) FROM adresse a JOIN mail m ON m.id=a.mail WHERE a.adresse IN ({p}) AND m.gesendet<>'' GROUP BY j ORDER BY j", *adr),
            "vorgaenge": b.alle(f"SELECT DISTINCT v.id, v.titel, v.mails, v.offen, v.widersprueche, v.letzte FROM vorgang v JOIN vorgang_mail x ON x.vorgang=v.id JOIN adresse a ON a.mail=x.mail WHERE a.adresse IN ({p}) ORDER BY v.letzte DESC LIMIT 40", *adr),
            "offen": b.alle(f"SELECT a.id, a.mail, a.art, a.text, a.frist, a.stand, m.gesendet FROM aussage a JOIN mail m ON m.id=a.mail WHERE a.wer IN ({p}) AND a.stand IN ('offen','verschoben') AND a.status<>'verworfen' ORDER BY m.gesendet DESC LIMIT 20", *adr)}


def themen(b: Bestand, stammwort: str = "") -> dict:
    """Schlagwörter mit ihrer Entwicklung über die Jahre; ein Gespräch kann mehrere tragen. Verwandte Schlagwörter sind die Unterthemen."""
    if not stammwort:
        n = b.wert("SELECT count(DISTINCT gespraech) FROM schlagwort") or 1
        z = b.alle("SELECT stamm, max(wort) wort, count(*) gespraeche, round(sum(gewicht),1) gewicht FROM schlagwort GROUP BY stamm HAVING count(*)>=? ORDER BY gewicht DESC LIMIT 60", 2 if n < 300 else 3)
        return {"themen": z}
    g = "SELECT gespraech FROM schlagwort WHERE stamm=?"
    return {"stamm": stammwort, "wort": b.wert("SELECT max(wort) FROM schlagwort WHERE stamm=?", stammwort), "jahre": b.zeilen(f"SELECT substr(gesendet,1,4) j, count(*) FROM mail WHERE gesendet<>'' AND gespraech IN ({g}) GROUP BY j ORDER BY j", stammwort),
            "unter": b.alle(f"SELECT stamm, max(wort) wort, count(*) gespraeche FROM schlagwort WHERE gespraech IN ({g}) AND stamm<>? GROUP BY stamm ORDER BY 3 DESC, sum(gewicht) DESC LIMIT 12", stammwort, stammwort),
            "vorgaenge": b.alle(f"SELECT DISTINCT v.id, v.titel, v.mails, v.letzte FROM vorgang v JOIN vorgang_mail x ON x.vorgang=v.id JOIN mail m ON m.id=x.mail WHERE m.gespraech IN ({g}) ORDER BY v.letzte DESC LIMIT 20", stammwort)}


# ---------------------------------------------------------------- Entscheidungen des Menschen
def _abdruck(b: Bestand, mail) -> str:
    a = b.wert("SELECT abdruck FROM mail WHERE id=?", int(mail))
    if not a:
        raise MailFehler("Diese Nachricht gibt es nicht.")
    return a


def _merke(db, art, a, b_="", wert=""):
    db.execute("INSERT INTO korrektur(art, a, b, wert, zeit) VALUES(?,?,?,?,?) ON CONFLICT(art, a, b) DO UPDATE SET wert=excluded.wert, zeit=excluded.zeit", (art, a, b_, wert, jetzt()))


def entscheide(b: Bestand, d: dict) -> bool:
    """Hält eine Entscheidung fest. Ergebnis: Müssen die Vorgänge neu zusammengesetzt werden?"""
    art = d["art"]
    if art in ("zusammen", "verworfen"):
        x, y = _abdruck(b, d["a"]), _abdruck(b, d["b"])
        with b.vorgang() as db:
            for r in ("zusammen", "getrennt", "verworfen"):
                db.execute("DELETE FROM korrektur WHERE art=? AND ((a=? AND b=?) OR (a=? AND b=?))", (r, x, y, y, x))
            _merke(db, art, x, y)
        return True
    if art == "getrennt":
        # Alle Paare zwischen den herausgelösten und den bleibenden Gesprächen, vertreten durch ihre erste Mail.
        raus = {int(m) for m in d["mails"]}
        alle = b.zeilen("SELECT m.id, m.gespraech, m.abdruck FROM vorgang_mail x JOIN mail m ON m.id=x.mail WHERE x.vorgang=? ORDER BY m.gesendet, m.id", int(d["vorgang"]))
        g_raus = {g for i, g, _ in alle if i in raus}
        erste = {}
        for _, g, a in alle:
            erste.setdefault(g, a)
        bleibt = [a for g, a in erste.items() if g not in g_raus]
        if not g_raus or not bleibt:
            raise MailFehler("Bitte einen Teil des Vorgangs wählen. Mails desselben Gesprächs bleiben immer zusammen.")
        with b.vorgang() as db:
            for g in g_raus:
                for a in bleibt:
                    db.execute("DELETE FROM korrektur WHERE art='zusammen' AND ((a=? AND b=?) OR (a=? AND b=?))", (erste[g], a, a, erste[g]))
                    _merke(db, "getrennt", erste[g], a)
            if len(g_raus) > 0 and d.get("eigene_akte", True):
                _merke(db, "akte", erste[min(g_raus)])
        return True
    if art == "akte":
        with b.vorgang() as db:
            _merke(db, "akte", _abdruck(b, d["a"]))
        return True
    if art == "titel":
        t = re.sub(r"\s+", " ", str(d["wert"])).strip()[:200]
        with b.vorgang() as db:
            ids = [z[0] for z in b.zeilen("SELECT m.abdruck FROM vorgang_mail x JOIN mail m ON m.id=x.mail WHERE x.vorgang=?", int(d["vorgang"]))]
            db.executemany("DELETE FROM korrektur WHERE art='titel' AND a=?", [(a,) for a in ids])
            if t:
                _merke(db, "titel", _abdruck(b, d["vorgang"]), "", t)
                db.execute("UPDATE vorgang SET titel=?, hand=1 WHERE id=?", (t, int(d["vorgang"])))
        return not t
    if art == "aussage":
        a = b.eins("SELECT a.*, m.abdruck FROM aussage a JOIN mail m ON m.id=a.mail WHERE a.id=?", int(d["id"]))
        if not a or d["wert"] not in ("bestaetigt", "verworfen", "erledigt", ""):
            raise MailFehler("Diese Aussage gibt es nicht mehr.")
        s = wissen.aussage_schluessel(a["art"], a["text"])
        with b.vorgang() as db:
            if d["wert"]:
                _merke(db, "aussage", a["abdruck"], s, d["wert"])
            else:
                db.execute("DELETE FROM korrektur WHERE art='aussage' AND a=? AND b=?", (a["abdruck"], s))
        return True
    if art == "widerspruch":
        w = b.eins("SELECT * FROM widerspruch WHERE id=?", int(d["id"]))
        if not w or d["wert"] not in ("bestaetigt", "verworfen", "hinweis"):
            raise MailFehler("Dieser Widerspruch ist nicht mehr da.")
        x, y = _abdruck(b, w["a"]), _abdruck(b, w["b"])
        with b.vorgang() as db:
            _merke(db, "widerspruch", x, y, d["wert"])
            db.execute("UPDATE widerspruch SET status=? WHERE id=?", (d["wert"], w["id"]))
            db.execute("UPDATE vorgang SET widersprueche=(SELECT count(*) FROM widerspruch WHERE vorgang=vorgang.id AND status<>'verworfen') WHERE id=?", (w["vorgang"],))
        return False
    if art == "person":
        x, y = sorted((str(d["a"]).lower(), str(d["b"]).lower()))
        if d["wert"] not in ("gleich", "verschieden"):
            raise ValueError
        with b.vorgang() as db:
            _merke(db, "person", x, y, d["wert"])
        return False
    raise ValueError(art)


def entscheidungen(b: Bestand) -> list[dict]:
    z = b.alle("SELECT k.id, k.art, k.a, k.b, k.wert, k.zeit, x.betreff betreff_a, x.id mail_a, y.betreff betreff_b, y.id mail_b FROM korrektur k LEFT JOIN mail x ON x.abdruck=k.a LEFT JOIN mail y ON y.abdruck=k.b ORDER BY k.id DESC LIMIT 300")
    for x in z:
        if x["art"] == "aussage":
            x["text"] = next((t for a, t in b.zeilen("SELECT art, text FROM aussage WHERE mail=?", x["mail_a"] or 0) if wissen.aussage_schluessel(a, t) == x["b"]), "")
    return z


def zuruecknehmen(b: Bestand, id: int) -> None:
    b.tue("DELETE FROM korrektur WHERE id=?", int(id))


def notiz(b: Bestand, d: dict) -> dict:
    if d.get("loeschen"):
        b.tue("DELETE FROM notiz WHERE id=?", str(d["id"]), still=True)
        return {}
    t = str(d["text"]).strip()[:20_000]
    if not t:
        raise MailFehler("Die Notiz ist leer.")
    id = str(d.get("id") or uuid.uuid4().hex)
    b.tue("INSERT INTO notiz VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET text=excluded.text, zeit=excluded.zeit", id, _abdruck(b, d["mail"]), t, jetzt(), still=True)
    return {"id": id}
