"""Die Wissensengine: verbindet Gespräche zu Vorgängen und hält fest, warum.

Reihenfolge: Aussagen je Mail → Dokumente vergleichen → Beziehungen mit Grund und Gewicht → Vorgänge → Stand der
Zusagen und Bitten → Widersprüche → Schlagwörter. Alles mit Regeln und Zählen, ohne Sprachmodell.

Grundsätze
  Belegt ist nur, was sich an einer Textstelle zeigen lässt: gleiche Nummer, dieselbe Datei weitergereicht.
  Ähnlichkeit, gleicher Betreff und zeitliche Folge sind Hinweise. Sie verbinden nichts von allein.
  Kunden- und Mitgliedsnummern, Nummern in Signaturen und Dateien, die jemand jeder Mail beilegt, verbinden nicht.
  Was der Mensch trennt oder verbindet, geht jeder Regel vor (Tabelle korrektur, gebunden an den Abdruck der Mail).

Muster: Verknüpfung mit Grund und abgelehnte Verbindungen aus MEIN-AKTENSCHRANK (aktenkern/wissen.py),
Fingerabdrücke ähnlicher Texte aus archivwerkzeug/zustand.py, beides Commit 0fbd678; hier neu geschrieben.
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from collections import Counter, defaultdict

from . import aussagen, erkennung
from .speicher import Bestand
from .woerter import norm, stamm, zerlege

GRENZE = 100                 # ab diesem Gewicht verbindet eine Beziehung zwei Gespräche
MAX_GESPRAECHE = 40          # was in mehr Gesprächen steht, kennzeichnet keinen Vorgang mehr
FREIE = set("gmail.com googlemail.com gmx.de gmx.net gmx.at web.de t-online.de freenet.de outlook.com outlook.de hotmail.com hotmail.de live.com live.de msn.com yahoo.com yahoo.de yahoo.es icloud.com me.com mac.com aol.com proton.me protonmail.com posteo.de mailbox.org arcor.de online.de 1und1.de tutanota.com mail.de email.de telefonica.net".split())
SALZE = [hashlib.blake2b(bytes([i]), digest_size=8).digest() for i in range(64)]
VEREINBART = re.compile(r"\b(?:vereinbart\w*|ausgemacht|abgesprochen|zugesagt|abgemacht|agreed|acordad\w|acordamos|convenid\w|pactad\w)\b", re.I)
_ARTIKEL = r"(?:in höhe von|i\. ?h\. ?v\.|von|beträgt|betragen|betrug|beläuft sich auf|belaufen sich auf|liegt bei|lautet auf|ist|sind|waren|war|jetzt|nun|of|is|are|was|now|totals?|amounts to|es|son|de|asciende a|ahora|um|auf|über|:|=|-)"
_ETIKETT = re.compile(rf"([A-Za-zÄÖÜäöüßáéíóúñ]{{4,}})(?:\s*\([^)]{{0,30}}\))?\s*(?:{_ARTIKEL}\s*){{0,3}}$", re.I)
GLEICH = {w: g for g, ws in {"entgelt": "pauschale jahrespauschale monatspauschale gebühr gebühren fee fees cuota tarifa", "preis": "preis kaufpreis price precio gesamtpreis", "miete": "miete rent alquiler", "kaution": "kaution deposit fianza",
                              "gesamt": "gesamtbetrag gesamtsumme endbetrag rechnungsbetrag total importe summe", "honorar": "honorar honorarios", "anzahlung": "anzahlung downpayment señal", "erstattung": "erstattung refund reembolso"}.items() for w in ws.split()}
_TERMIN = re.compile(r"\b(termin|liefertermin|lieferung|besichtigung|übergabe|abnahme|besprechung|umzug|meeting|appointment|delivery|inspection|cita|reunión|entrega|visita)\b(?:\W+\w+){0,4}?\W*$", re.I)


# ---------------------------------------------------------------- Grundbegriffe
def partei(adresse: str, eigene: set[str]) -> str:
    """Wer spricht: ich, eine Firma (Domain) oder bei freien Anbietern die einzelne Adresse."""
    if adresse in eigene:
        return "ich"
    d = adresse.rsplit("@", 1)[-1]
    return adresse if d in FREIE else ".".join(d.split(".")[-2:]) if d else ""


def signatur(text: str) -> tuple[int, bytes] | None:
    """Fingerabdruck eines Dokuments aus Folgen von drei Wörtern (MinHash, 64 Werte)."""
    w = zerlege(text[:400_000])
    if len(w) < 12:
        return None
    folgen = {" ".join(w[i:i + 3]).encode() for i in range(len(w) - 2)}
    grund = [int.from_bytes(hashlib.blake2b(f, digest_size=8).digest(), "little") for f in folgen]
    maske = 2**64 - 1
    werte = []
    for s in SALZE:
        a, b = int.from_bytes(s, "little") | 1, int.from_bytes(s[::-1], "little")
        werte.append(min(((g * a + b) & maske) >> 32 for g in grund))
    return len(w), struct.pack("<64I", *werte)


def aehnlich(a: bytes, b: bytes) -> float:
    return sum(x == y for x, y in zip(struct.unpack("<64I", a), struct.unpack("<64I", b))) / 64


def _genau(a: str, b: str) -> float:
    def f(t):
        w = zerlege(t[:200_000])
        return {tuple(w[i:i + 3]) for i in range(len(w) - 2)}
    x, y = f(a), f(b)
    return len(x & y) / len(x | y) if x and y else 0.0


def aussage_schluessel(art: str, text: str) -> str:
    return f"{art}:{hashlib.sha256(norm(text).encode()).hexdigest()[:20]}"


# ---------------------------------------------------------------- Ablauf
def veraltet(b: Bestand) -> bool:
    """Bestände aus älteren Fassungen kennen die neuen Regeln noch nicht."""
    return b.einstellung("regeln", 0) < erkennung.REGELN and bool(b.wert("SELECT 1 FROM mail LIMIT 1"))


def verknuepfe(b: Bestand, lauf=None) -> None:
    """Nur Beziehungen und Vorgänge, nach einer Entscheidung des Menschen."""
    lage = _Lage(b, {a.lower() for a in b.einstellung("eigene_adressen", [])})
    _schreibe(b, lage, [*_nummern(b, lage), *_dateien(b, lage), *_fassungen(b, lage), *_folgen(b, lage)])
    _worte_je_vorgang(b)


def _worte_je_vorgang(b: Bestand) -> None:
    with b.vorgang() as db:
        db.execute("UPDATE vorgang SET worte=coalesce((SELECT json_group_array(w) FROM (SELECT max(s.wort) w, sum(s.gewicht) g FROM schlagwort s WHERE s.gespraech IN (SELECT m.gespraech FROM mail m JOIN vorgang_mail x ON x.mail=m.id WHERE x.vorgang=vorgang.id) GROUP BY s.stamm ORDER BY g DESC LIMIT 5)),'[]')")


def faellig(b: Bestand) -> bool:
    """Gibt es seit der letzten Auswertung Neues?"""
    return veraltet(b) or b.einstellung("schlagwort_bis", 0) != (b.wert("SELECT max(id) FROM mail") or 0) or bool(b.wert("SELECT 1 FROM anhang WHERE eingebettet=0 AND zustand IN ('gelesen','teilweise') AND sha NOT IN (SELECT sha FROM dokument) LIMIT 1"))


def berechne(b: Bestand, lauf=None) -> None:
    def schritt(name, von=0):
        if lauf:
            lauf.jetzt, lauf.menge, lauf.von = name, 0, von
        return bool(lauf and lauf.halt)
    eigene = {a.lower() for a in b.einstellung("eigene_adressen", [])}
    if schritt("aussagen") or not _aussagen(b, lauf):
        return
    if schritt("dokumente") or not _dokumente(b, lauf):
        return
    schritt("beziehungen")
    lage = _Lage(b, eigene)
    kanten = [*_nummern(b, lage), *_dateien(b, lage), *_fassungen(b, lage), *_folgen(b, lage)]
    schritt("vorgaenge")
    _schreibe(b, lage, kanten)
    schritt("schlagwoerter")
    _schlagwoerter(b, lauf)


def _aussagen(b: Bestand, lauf) -> bool:
    bis = b.einstellung("aussagen_bis", 0)
    ids = [z[0] for z in b.zeilen("SELECT id FROM mail WHERE id>? ORDER BY id", bis)]
    if lauf:
        lauf.von = len(ids)
    for i in range(0, len(ids), 500):
        if lauf and lauf.halt:
            return False
        block = ids[i:i + 500]
        neu = []
        for m, text, gesendet, anh, von, liste in b.zeilen(f"SELECT m.id, f_text(i.eigen), m.gesendet, m.anhaenge, m.von, m.liste FROM mail m JOIN inhalt i ON i.mail=m.id WHERE m.id IN ({','.join('?' * len(block))})", *block):
            if not liste:
                neu += [(m, f["art"], f["text"], f["von"], f["bis"], f["regel"], f["frist"], von) for f in aussagen.finde(text or "", gesendet, bool(anh))]
        with b.vorgang(still=True) as db:
            db.executemany("INSERT INTO aussage(mail, art, text, von, bis, regel, frist, wer) VALUES(?,?,?,?,?,?,?,?)", neu)
            db.execute("INSERT INTO einstellung VALUES('aussagen_bis',?) ON CONFLICT(id) DO UPDATE SET wert=excluded.wert", (json.dumps(block[-1]),))
        if lauf:
            lauf.menge = i + len(block)
    return True


def _dokumente(b: Bestand, lauf) -> bool:
    offen = b.zeilen("SELECT min(id) FROM anhang WHERE eingebettet=0 AND zustand IN ('gelesen','teilweise') AND sha NOT IN (SELECT sha FROM dokument) GROUP BY sha")
    if lauf:
        lauf.von = len(offen)
    for i in range(0, len(offen), 200):
        if lauf and lauf.halt:
            return False
        neu = []
        for (aid,) in offen[i:i + 200]:
            sha, text = b.zeilen("SELECT sha, f_text(text) FROM anhang WHERE id=?", aid)[0]
            s = signatur(text or "")
            neu.append((sha, *(s or (0, None))))
        with b.vorgang(still=True) as db:
            db.executemany("INSERT OR IGNORE INTO dokument VALUES(?,?,?)", neu)
        if lauf:
            lauf.menge = min(len(offen), i + 200)
    return True


class _Lage:
    """Was mehrere Schritte brauchen: Mails, Gespräche, Beteiligte."""

    def __init__(self, b: Bestand, eigene: set[str], nur: list[int] | None = None):
        self.eigene = eigene
        self.mail = {z[0]: z[1:] for z in b.zeilen("SELECT id, gespraech, von, gesendet, liste, thema, abdruck, betreff, antwort_auf, anhaenge FROM mail" + (f" WHERE id IN ({','.join('?' * len(nur))})" if nur else ""), *(nur or ()))}
        self.gespraech: dict[int, list[int]] = defaultdict(list)
        for i, m in self.mail.items():
            self.gespraech[m[0]].append(i)
        for g in self.gespraech.values():
            g.sort(key=lambda i: (self.mail[i][2] or "9", i))
        self.partner: dict[int, set[str]] = defaultdict(set)
        merk: dict[str, str] = {}
        for m, a in b.zeilen("SELECT DISTINCT mail, adresse FROM adresse WHERE adresse<>'' AND rolle<>'antwort'" + (f" AND mail IN ({','.join('?' * len(nur))})" if nur else ""), *(nur or ())):
            p = merk.get(a) or merk.setdefault(a, partei(a, eigene))
            if p != "ich" and m in self.mail:
                self.partner[self.mail[m][0]].add(p)

    def g(self, mail: int) -> int:
        return self.mail[mail][0]

    def erste(self, mails) -> int:
        return min(mails, key=lambda i: (self.mail[i][2] or "9", i))


def _kante(a, b, art, wert, gewicht, status, **mehr):
    return {"a": a, "b": b, "art": art, "wert": wert, "gewicht": gewicht, "status": status, "mehr": mehr}


def _nummern(b: Bestand, lage: _Lage) -> list[dict]:
    je: dict[str, list] = defaultdict(list)
    for n, art, mail, sicher, feld, wert in b.zeilen("SELECT norm, art, mail, sicher, feld, wert FROM fund WHERE (art LIKE 'referenz:%' OR art='kennzeichen') AND feld<>'signatur' AND length(norm)>=5 AND norm IN "
                                                     "(SELECT norm FROM fund WHERE (art LIKE 'referenz:%' OR art='kennzeichen') AND feld<>'signatur' GROUP BY norm HAVING count(DISTINCT mail)>1)"):
        if mail in lage.mail:
            je[n].append((mail, art, sicher, feld, wert))
    aus = []
    for n, stellen in je.items():
        arten = {a for _, a, s, _, _ in stellen if a != "kennzeichen" and s}
        if arten & {"referenz:kunde", "referenz:mitglied"}:
            continue
        buchstaben = sum(c.isalpha() for c in n)
        if not arten and (not buchstaben or len(n) < 5):
            continue                      # bloße Ziffern zählen nur, wenn sie irgendwo ausdrücklich Nummer heißen
        mails = {s[0] for s in stellen if arten or not lage.mail[s[0]][3]}
        gespraeche = defaultdict(set)
        for m in mails:
            gespraeche[lage.g(m)].add(m)
        if not 2 <= len(gespraeche) <= MAX_GESPRAECHE:
            continue
        # Kurze oder fortlaufende Nummern (2024-001) vergeben viele Firmen. Sie zählen nur unter denselben Beteiligten.
        eigen = len(n) >= 6 and buchstaben and not re.fullmatch(r"[A-Z]{0,3}(19|20)\d\d\d{1,4}", n) or len(n) >= 9
        gruppen = [set(gespraeche)] if eigen else _nach_partner(gespraeche, lage)
        wert = Counter(s[4] for s in stellen).most_common(1)[0][0]
        genannt = {s[0] for s in stellen if s[2] or s[1] == "kennzeichen" and buchstaben}
        orte = {s[0]: s[3] for s in reversed(stellen)}
        for gr in gruppen:
            anker = lage.erste([m for g in gr for m in gespraeche[g]])
            for g in gr:
                if g != lage.g(anker):
                    m = lage.erste(gespraeche[g])
                    status = "belegt" if arten or (anker in genannt and m in genannt) else "hinweis"
                    aus.append(_kante(anker, m, "nummer", wert, 200 if arten else 150, status, orte=[orte.get(anker, ""), orte.get(m, "")], arten=sorted(a[9:] for a in arten)))
    return aus


def _nach_partner(gespraeche: dict, lage: _Lage) -> list[set]:
    je = defaultdict(set)
    for g in gespraeche:
        for p in lage.partner.get(g, ()):
            je[p].add(g)
    aus = []
    for gr in sorted((s for s in je.values() if len(s) > 1), key=len, reverse=True):
        if not any(gr <= x for x in aus):
            aus.append(gr)
    return aus


def _dateien(b: Bestand, lage: _Lage) -> list[dict]:
    je = defaultdict(list)
    for sha, mail, name in b.zeilen("SELECT sha, mail, name FROM anhang WHERE eingebettet=0 AND (length(f_text(text))>=60 OR groesse>40000) AND sha IN (SELECT sha FROM anhang WHERE eingebettet=0 GROUP BY sha HAVING count(DISTINCT mail)>1)"):
        if mail in lage.mail:
            je[sha].append((mail, name))
    aus = []
    for stellen in je.values():
        mails = sorted({m for m, _ in stellen}, key=lambda i: (lage.mail[i][2] or "9", i))
        absender = {partei(lage.mail[m][1], lage.eigene) for m in mails}
        gespraeche = {lage.g(m) for m in mails}
        weitergereicht = len(absender) > 1 and len(gespraeche) <= 10
        for m in mails[1:60]:
            aus.append(_kante(mails[0], m, "datei", stellen[0][1], 180 if weitergereicht else 0, "belegt", weitergereicht=weitergereicht))
    return aus


def _fassungen(b: Bestand, lage: _Lage) -> list[dict]:
    """Sehr ähnliche Dokumente. Reihen wie monatliche Rechnungen sind Vordrucke, keine Fassungen."""
    sig = {s: (w, x) for s, w, x in b.zeilen("SELECT sha, worte, signatur FROM dokument WHERE signatur IS NOT NULL")}
    faecher = defaultdict(list)
    for s, (_, x) in sig.items():
        for i in range(0, 64, 2):
            faecher[(i, x[i * 4:i * 4 + 8])].append(s)
    paare = Counter()
    for f in faecher.values():
        if 2 <= len(f) <= 60:
            f = sorted(f)
            paare.update((f[i], f[j]) for i in range(len(f)) for j in range(i + 1, len(f)))
    kandidaten = [p for p, _ in paare.most_common(50_000) if aehnlich(sig[p[0]][1], sig[p[1]][1]) >= 0.25 and max(sig[p[0]][0], sig[p[1]][0]) <= 3 * min(sig[p[0]][0], sig[p[1]][0])]
    aus, zahl = [], Counter(s for p in kandidaten for s in p)
    text, nummern = {}, {}

    def hole(s):
        if s not in text:
            text[s] = b.wert("SELECT f_text(text) FROM anhang WHERE sha=? AND text<>'' LIMIT 1", s) or ""
            nummern[s] = {(f["art"], f["norm"]) for f in erkennung.finde(text[s][:50_000]) if f["art"] in ("referenz:rechnung", "referenz:auftrag", "referenz:ticket", "referenz:angebot") and f["sicher"]}
        return text[s]
    for x, y in kandidaten:
        if max(zahl[x], zahl[y]) > 12:          # Vordruck, der in vielen Abwandlungen umläuft
            continue
        g = _genau(hole(x), hole(y))
        # Kurze Dokumente: Schon wenige geänderte Wörter drücken den Wert. Ein gleicher Dateiname wiegt das auf.
        if g < 0.45 and not (g >= 0.3 and b.wert("SELECT 1 FROM anhang x JOIN anhang y ON lower(x.name)=lower(y.name) WHERE x.sha=? AND y.sha=? LIMIT 1", x, y)):
            continue
        arten = {a for a, _ in nummern[x]} & {a for a, _ in nummern[y]}
        if any({n for a, n in nummern[x] if a == k}.isdisjoint({n for a, n in nummern[y] if a == k}) for k in arten):
            continue
        mx, my = (lage.erste([z[0] for z in b.zeilen("SELECT mail FROM anhang WHERE sha=?", s) if z[0] in lage.mail]) for s in (x, y))
        if mx == my:
            continue
        a, c = sorted((mx, my), key=lambda i: (lage.mail[i][2] or "9", i))
        pa, pc = partei(lage.mail[a][1], lage.eigene), partei(lage.mail[c][1], lage.eigene)
        gemeinsam = lage.partner[lage.g(a)] & lage.partner[lage.g(c)]
        # Schickt eine Firma mir zweimal Ähnliches, kann es auch nur derselbe Vordruck sein: Hinweis, keine Verbindung.
        stark = bool(gemeinsam) and (pa == "ich" or pa != pc)
        na, nc = (b.wert("SELECT name FROM anhang WHERE mail=? AND sha IN (?,?) LIMIT 1", m, x, y) for m in (a, c))
        aus.append(_kante(a, c, "fassung", f"{na} → {nc}" if na != nc else na, 110 if stark else 60 if gemeinsam else 40, "belegt" if g >= 0.9 else "hinweis", gleich=round(g * 100), sha=[x, y] if mx == a else [y, x]))
    return aus


def _folgen(b: Bestand, lage: _Lage) -> list[dict]:
    """Zwei Gespräche mit denselben Beteiligten: gleicher Betreff, oder zeitnah und mit gemeinsamen seltenen Wörtern."""
    je = defaultdict(list)
    for g, ps in lage.partner.items():
        if len(ps) <= 6 and not lage.mail[lage.gespraech[g][0]][3]:
            for p in ps:
                je[p].append(g)
    aus, gesehen, haeufig, text = [], set(), {}, {}
    n = max(1, len(lage.mail))

    def worte(m):
        if m not in text:
            text[m] = {stamm(w): w for w in zerlege(lage.mail[m][6] + " " + (b.wert("SELECT f_text(eigen) FROM inhalt WHERE mail=?", m) or "")[:4000]) if len(w) >= 5 and w not in aussagen.STOPP and not w.isdigit()}
        return text[m]

    def selten(w):
        if w not in haeufig:
            haeufig[w] = b.wert("SELECT doc FROM wortschatz WHERE term=?", w) or 1
        return haeufig[w] <= max(6, n * 0.01)
    from datetime import date
    for p, gs in je.items():
        if len(gs) > 300:
            continue
        gs.sort(key=lambda g: (lage.mail[lage.gespraech[g][0]][2] or "9", g))
        namen = {t for t in zerlege(p)}
        themen: dict[str, int] = {}
        for i, g in enumerate(gs):
            m = lage.gespraech[g][0]
            thema = lage.mail[m][4]
            if len(thema) >= 8 and len(thema.split()) >= 2:
                if (v := themen.get(thema)) and (v, g) not in gesehen:
                    gesehen.add((v, g))
                    aus.append(_kante(lage.gespraech[v][0], m, "betreff", lage.mail[m][6], 50, "hinweis"))
                themen[thema] = g
            for v in gs[max(0, i - 4):i]:
                letzte = lage.gespraech[v][-1]
                z1, z2 = lage.mail[letzte][2][:10], lage.mail[m][2][:10]
                if not z1 or not z2 or (v, g) in gesehen or not 0 <= (date.fromisoformat(z2) - date.fromisoformat(z1)).days <= 30:
                    continue
                antwort = (lage.mail[letzte][1] in lage.eigene) != (lage.mail[m][1] in lage.eigene)
                gem = [w for s, w in worte(m).items() if s in worte(letzte) and selten(w) and w not in namen]
                if len(gem) >= (2 if antwort else 3):
                    gesehen.add((v, g))
                    aus.append(_kante(letzte, m, "folge", ", ".join(sorted(gem, key=len, reverse=True)[:5]), 45 if antwort else 35, "hinweis", tage=(date.fromisoformat(z2) - date.fromisoformat(z1)).days))
    return aus


# ---------------------------------------------------------------- Vorgänge
class _Verband:
    def __init__(self, getrennt: set[frozenset]):
        self.e, self.glieder, self.getrennt = {}, {}, getrennt

    def wurzel(self, x):
        while self.e.setdefault(x, x) != x:
            self.e[x] = self.e[self.e[x]]
            x = self.e[x]
        return x

    def verbinde(self, a, b, erzwungen=False) -> bool:
        a, b = self.wurzel(a), self.wurzel(b)
        if a == b:
            return True
        ga, gb = self.glieder.get(a, {a}), self.glieder.get(b, {b})
        if not erzwungen and self.getrennt:
            klein, gross = sorted((ga, gb), key=len)
            if any(frozenset((x, y)) in self.getrennt for x in klein for y in gross):
                return False
        self.e[b] = a
        self.glieder[a] = ga | gb
        self.glieder.pop(b, None)
        return True


def korrekturen(b: Bestand) -> dict[str, list[tuple]]:
    aus = defaultdict(list)
    for art, x, y, wert in b.zeilen("SELECT art, a, b, wert FROM korrektur ORDER BY id"):
        aus[art].append((x, y, wert))
    return aus


def _schreibe(b: Bestand, lage: _Lage, kanten: list[dict]) -> None:
    k = korrekturen(b)
    nach = {m[5]: i for i, m in lage.mail.items()}

    def paar(x, y):
        return (nach[x], nach[y]) if x in nach and y in nach else None
    getrennt = {frozenset((lage.g(p[0]), lage.g(p[1]))) for x, y, _ in k["getrennt"] if (p := paar(x, y))}
    verworfen = {frozenset((x, y)) for x, y, _ in k["verworfen"]}
    v = _Verband(getrennt)
    kanten = [e for e in kanten if e["a"] != e["b"]]
    for x, y, _ in k["zusammen"]:
        if p := paar(x, y):
            v.verbinde(lage.g(p[0]), lage.g(p[1]), True)
            kanten.append(_kante(*p, "hand", "", 1000, "bestaetigt"))
    for e in kanten:
        if frozenset((lage.mail[e["a"]][5], lage.mail[e["b"]][5])) in verworfen:
            e["status"] = "verworfen"
    for e in sorted(kanten, key=lambda e: (-e["gewicht"], lage.mail[e["b"]][2], e["b"])):
        if e["gewicht"] >= GRENZE and e["status"] != "verworfen":
            e["traegt"] = v.verbinde(lage.g(e["a"]), lage.g(e["b"]))
    gruppen = defaultdict(set)
    for g in list(v.e):
        gruppen[v.wurzel(g)].add(g)
    akten = {lage.g(nach[x]) for x, _, _ in k["akte"] if x in nach}
    vorgaenge = [gs for gs in gruppen.values() if len(gs) > 1]
    drin = {g for gs in vorgaenge for g in gs}
    # Auch ein einzelnes langes Gespräch ist eine Sache, wenn darin etwas zugesagt, entschieden oder zurückgenommen wurde.
    gehalt = {lage.g(z[0]) for z in b.zeilen("SELECT DISTINCT mail FROM aussage WHERE art IN ('zusage','entscheidung','widerruf','erledigt')") if z[0] in lage.mail}
    vorgaenge += [{g} for g in {*akten, *(g for g in gehalt if len(lage.gespraech[g]) >= 3)} if g not in drin]
    titel = {nach[x]: w for x, _, w in k["titel"] if x in nach}

    zeilen, glieder, vorgang_von = [], [], {}
    belegt = {lage.g(m) for e in kanten if e.get("traegt") and e["status"] in ("belegt", "bestaetigt") for m in (e["a"], e["b"])}
    for gs in vorgaenge:
        mails = sorted((m for g in gs for m in lage.gespraech[g]), key=lambda i: (lage.mail[i][2] or "9", i))
        vid = mails[0]
        name = next((titel[m] for m in mails if m in titel), "") or re.sub(r"^(?:\s*(?:re|aw|wg|fwd?|antw|rv|res)\s*:\s*)+", "", lage.mail[vid][6], flags=re.I) or "?"
        for m in mails:
            vorgang_von[m] = vid
            glieder.append((vid, m, "belegt" if lage.g(m) in belegt or len(gs) == 1 else "hinweis"))
        zeiten = [t for m in mails if (t := lage.mail[m][2])]
        zeilen.append([vid, name, zeiten[0] if zeiten else "", zeiten[-1] if zeiten else "", len(mails), 0, 0, int(any(m in titel for m in mails) or bool(gs & akten))])

    urteil = {(x, y): w for x, y, w in k["aussage"]}
    gruppen_a: dict[int, list] = defaultdict(list)
    for (m,) in b.zeilen("SELECT DISTINCT mail FROM aussage"):
        if m in lage.mail:
            gruppen_a[vorgang_von.get(m) or -lage.g(m)].append(m)
    fassungen = defaultdict(list)
    for e in kanten:
        if e["art"] == "fassung" and vorgang_von.get(e["a"]) and vorgang_von.get(e["a"]) == vorgang_von.get(e["b"]):
            fassungen[vorgang_von[e["a"]]].append(e)
    neu_a, wider = [], []
    je_vorgang = defaultdict(list)
    for vid, m, _ in glieder:
        je_vorgang[vid].append(m)
    offen = Counter()
    for gid, liste, adressaten in _portionen(b, lage, gruppen_a, urteil):
        antworten = _antworten(lage, gid, liste)
        spaeter = sorted(je_vorgang.get(gid) or lage.gespraech[-gid], key=lambda i: (lage.mail[i][2] or "9", i)) if gid > 0 or -gid in lage.gespraech else []
        for a in bewerte(liste, adressaten, antworten, _taten(b, lage, liste, spaeter, adressaten)):
            jetzt = (a["art"], a["stand"], a["durch"], a["grund"], {"verworfen": "verworfen", "bestaetigt": "bestaetigt", "erledigt": "bestaetigt"}.get(a["urteil"], "hinweis"))
            if jetzt != a["vorher"]:
                neu_a.append((*jetzt, a["id"]))
            offen[gid] += a["stand"] in ("offen", "verschoben") and a["urteil"] != "verworfen"
        if gid > 0:
            wider += [(gid, w, a["mail"], "widerruf", t, a["text"], "", "hinweis") for a in liste if a["art"] == "widerruf" and a["urteil"] != "verworfen" for w, t in a.get("gegen", ())]
    vorrat = _vorrat(b, glieder)
    for vid, mails in je_vorgang.items():
        wider += _widersprueche(b, lage, vid, mails, fassungen.get(vid, ()), vorrat)
    urteil_w = {frozenset((x, y)): w for x, y, w in k["widerspruch"]}
    wider = [(*w[:7], urteil_w.get(frozenset((lage.mail[w[1]][5], lage.mail[w[2]][5])), "hinweis")) for w in wider if w[1] and w[1] in lage.mail]
    zahl_w = Counter(w[0] for w in wider if w[7] != "verworfen")
    for z in zeilen:
        z[5], z[6] = offen[z[0]], zahl_w[z[0]]

    with b.vorgang() as db:
        for t in ("beziehung", "vorgang", "vorgang_mail", "widerspruch"):
            db.execute(f"DELETE FROM {t}")
        db.executemany("INSERT INTO beziehung(a, b, art, wert, status, gewicht, mehr) VALUES(?,?,?,?,?,?,?)", [(e["a"], e["b"], e["art"], e["wert"], e["status"], e["gewicht"], json.dumps(e["mehr"], ensure_ascii=False)) for e in kanten])
        db.executemany("INSERT INTO vorgang(id, titel, erste, letzte, mails, offen, widersprueche, hand) VALUES(?,?,?,?,?,?,?,?)", zeilen)
        db.executemany("INSERT INTO vorgang_mail VALUES(?,?,?)", glieder)
        db.executemany("INSERT INTO widerspruch(vorgang, a, b, art, text_a, text_b, thema, status) VALUES(?,?,?,?,?,?,?,?)", wider)
        db.executemany("UPDATE aussage SET art=?, stand=?, durch=?, grund=?, status=? WHERE id=?", neu_a)
        db.execute("INSERT INTO einstellung VALUES('regeln',?) ON CONFLICT(id) DO UPDATE SET wert=excluded.wert", (json.dumps(erkennung.REGELN),))


def _portionen(b: Bestand, lage: _Lage, gruppen: dict[int, list[int]], urteil: dict, menge: int = 1500):
    """Die Aussagen je Vorgang oder Gespräch, in Portionen geladen: Alle zugleich brauchten bei 100.000 Mails über 700 MB."""
    folge, teil, n = list(gruppen.items()), [], 0
    for i, (gid, mails) in enumerate(folge):
        teil.append(gid)
        n += len(mails)
        if n < menge and i < len(folge) - 1:
            continue
        ids = [m for g in teil for m in gruppen[g]]
        von, je, adressaten = {m: g for g in teil for m in gruppen[g]}, defaultdict(list), defaultdict(set)
        for j in range(0, len(ids), 5000):
            stueck = ids[j:j + 5000]
            platz = ",".join("?" * len(stueck))
            for a in b.alle(f"SELECT id, mail, art, text, regel, frist, wer, stand, durch, grund, status FROM aussage WHERE mail IN ({platz})", *stueck):
                m = lage.mail[a["mail"]]
                a.update(vorher=(a["art"], *(a.pop(x) for x in ("stand", "durch", "grund", "status"))), gesendet=m[2], partei=partei(a["wer"], lage.eigene), gespraech=m[0], urteil=urteil.get((m[5], aussage_schluessel(a["art"], a["text"])), ""))
                je[von[a["mail"]]].append(a)
            for m, x in b.zeilen(f"SELECT mail, adresse FROM adresse WHERE rolle IN ('an','cc') AND mail IN ({platz})", *stueck):
                adressaten[m].add(partei(x, lage.eigene))
        for g in teil:
            yield g, sorted(je[g], key=lambda a: a["id"]), adressaten
        teil, n = [], 0


def _antworten(lage: _Lage, gid: int, liste: list[dict]) -> dict[int, list]:
    """Mail → spätere Mails im selben Gespräch: (Mail, Partei, Zeit)."""
    aus = {}
    for g in {a["gespraech"] for a in liste}:
        ms = lage.gespraech[g]
        for i, m in enumerate(ms):
            aus[m] = [(x, partei(lage.mail[x][1], lage.eigene), lage.mail[x][2]) for x in ms[i + 1:]]
    return aus


def _taten(b: Bestand, lage: _Lage, liste: list[dict], mails: list[int], adressaten: dict) -> dict[int, list]:
    """Hat jemand das Erbetene getan? „Bitte melden Sie den Schaden“ und später „hiermit melde ich einen Sturmschaden“.

    Gesucht wird das erbetene Tätigkeitswort zusammen mit derselben Sache in späteren Mails des Gebetenen.
    """
    aus, texte = {}, {}
    for z in liste:
        if z["art"] != "bitte" or not (m := re.search(r"\b(\w{4,}) sie\b|\bplease (\w{4,})|\bque (\w{4,})", z["text"], re.I)):
            continue
        verb, sachen = stamm(next(x for x in m.groups() if x).lower()), aussagen.sachwoerter(z["text"])
        wer = adressaten.get(z["mail"], set()) - {z["partei"]}
        for i in mails:
            if lage.mail[i][2] <= z["gesendet"] or partei(lage.mail[i][1], lage.eigene) not in wer or len(texte) > 400:
                continue
            if i not in texte:
                t = b.wert("SELECT f_text(eigen) FROM inhalt WHERE mail=?", i) or ""
                texte[i] = [({stamm(w) for w in zerlege(s)}, aussagen.sachwoerter(s)) for v, e in aussagen.saetze(t[:20_000]) if not (s := t[v:e]).endswith("?")]
            for staemme, worte in texte[i]:
                if verb in staemme and aussagen.gemeinsam(sachen - {verb}, worte - {verb}):
                    aus.setdefault(z["id"], []).append((i, lage.mail[i][2]))
                    break
    return aus


def bewerte(liste: list[dict], adressaten: dict, antworten: dict, taten: dict) -> list[dict]:
    """Stand jeder Zusage und Bitte aus den späteren Aussagen derselben Sache. Ohne Fund im Bestand bleibt sie offen.

    Reine Funktion der Eingabe: Für einen Stichtag genügt es, spätere Aussagen und Antworten wegzulassen.
    """
    liste = sorted(liste, key=lambda a: (a["gesendet"] or "9", a["mail"], a["id"]))
    for a in liste:
        a.update(stand="", durch=0, grund="", gegen=[], sachen=aussagen.sachwoerter(a["text"]))
        if a["art"] == "erledigt" and a["regel"] == "Anlage":
            a["art"] = "beilage"            # Ergebnis eines früheren Laufs: neu beurteilen
    # „Das mache ich gern“ nennt die Sache nicht. Gemeint ist, was dieselbe Mail sonst zusagt.
    for a in liste:
        if a["art"] == "zusage" and not a["sachen"]:
            a["sachen"] = set().union(*(x["sachen"] for x in liste if x["mail"] == a["mail"] and x["art"] == "zusage"))
    daten = {a["id"]: {m[0] for m in re.finditer(r"\d{1,2}\.\d{1,2}\.\d{4}|\d+[.,]\d{2}\b", a["text"])} for a in liste}
    gilt = [a for a in liste if a["urteil"] != "verworfen"]
    for i, z in enumerate(liste):
        if z["art"] not in ("zusage", "bitte", "entscheidung"):
            continue
        if z["urteil"] == "erledigt":
            z.update(stand="erfuellt", grund="hand")
            continue
        wer = {z["partei"]} if z["art"] != "bitte" else adressaten.get(z["mail"], set()) - {z["partei"]}
        spaeter = [a for a in gilt if a["mail"] != z["mail"] and (a["gesendet"], a["id"]) > (z["gesendet"], z["id"]) and a["partei"] in wer]

        def passt(a):
            return aussagen.gemeinsam(z["sachen"], a["sachen"]) or daten[z["id"]] & daten[a["id"]]
        for a in spaeter:
            if a["art"] == "widerruf" and passt(a):
                verschoben = a["regel"] in ("Verschiebung", "postponement", "aplazamiento")
                if z["art"] != "bitte":
                    a["gegen"].append((z["mail"], z["text"]))
                z.update(stand="verschoben" if verschoben else "widerrufen", durch=a["mail"], grund="widerruf")
                if z["art"] == "bitte" or not verschoben:
                    break
            elif z["art"] != "entscheidung" and a["art"] in ("erledigt", "beilage") and (passt(a) or (aussagen.ZAHLEN.search(z["text"]) and aussagen.ZAHLEN.search(a["text"]))):
                z.update(stand="erfuellt", durch=a["mail"], grund="vollzug")
                if a["art"] == "beilage":
                    a.update(art="erledigt")
                break
        if not z["stand"] and z["art"] == "bitte":
            antwort = next((x for x in antworten.get(z["mail"], ()) if x[1] in wer), None)
            zugesagt = next((a for a in spaeter if a["art"] == "zusage" and (a["gespraech"] == z["gespraech"] or passt(a))), None)
            getan = next((a for a in spaeter if a["art"] not in ("zusage", "bitte", "widerruf") and passt(a)), None)
            if zugesagt:
                z.update(stand="zugesagt", durch=zugesagt["mail"], grund="zusage")
            elif antwort and aussagen.AUSKUNFT.search(z["text"]):
                z.update(stand="beantwortet", durch=antwort[0], grund="antwort")
            elif getan or taten.get(z["id"]):
                z.update(stand="erfuellt", durch=getan["mail"] if getan else taten[z["id"]][0][0], grund="vollzug")
            elif antwort and not aussagen.ZAHLEN.search(z["text"]) and not aussagen.SENDEN.search(z["text"]):
                z.update(stand="beantwortet", durch=antwort[0], grund="antwort")
        if not z["stand"] and z["art"] != "entscheidung":
            z["stand"] = "offen"
    return liste


# ---------------------------------------------------------------- Widersprüche
def etikett(text: str, stelle: int) -> str:
    """Wovon ein Betrag spricht: das Hauptwort unmittelbar davor. „Der Kaufpreis beträgt“ → preis."""
    m = _ETIKETT.search(text[max(0, stelle - 70):stelle])
    if not m or m[1].lower() in aussagen.STOPP or re.fullmatch(_ARTIKEL, m[1], re.I):
        return ""
    w = m[1].lower()
    return GLEICH.get(w) or (stamm(w) if m[1][0].isupper() else "")


def _vorrat(b: Bestand, glieder: list[tuple]) -> dict:
    """Beträge und Tage aller Vorgangsmails in zwei Abfragen statt in zweien je Vorgang."""
    drin, aus = {g[1] for g in glieder}, {"betrag": defaultdict(list), "termin": defaultdict(list)}
    if drin:
        for m, *z in b.zeilen("SELECT mail, von, bis, zahl, waehrung FROM fund WHERE art='betrag' AND feld='eigen'"):
            if m in drin:
                aus["betrag"][m].append(z)
        for m, *z in b.zeilen("SELECT mail, von, norm, bis FROM fund WHERE art IN ('datum','frist') AND feld='eigen'"):
            if m in drin:
                aus["termin"][m].append(z)
        aus["vereinbart"] = {z[0] for z in b.zeilen("SELECT rowid FROM volltext WHERE volltext MATCH 'eigen : (vereinbart* OR ausgemacht OR abgesprochen OR zugesagt OR abgemacht OR agreed OR acordad* OR acordamos OR convenid* OR pactad*)'")}
    return aus


def _widersprueche(b: Bestand, lage: _Lage, vid: int, mails: list[int], kanten: list[dict], vorrat: dict) -> list[tuple]:
    aus, drin = [], set(mails)
    betraege = [(m, *z) for m in mails for z in vorrat["betrag"].get(m, ())]
    if len({(z[3], z[4]) for z in betraege}) < 2:          # ein einziger Betrag widerspricht sich nicht
        betraege = []
    termine = [(m, *z) for m in mails for z in vorrat["termin"].get(m, ())]
    if len({z[2] for z in termine}) < 2:
        termine = []
    texte: dict = {}

    def text(m):
        if m not in texte:
            texte[m] = b.wert("SELECT f_text(eigen) FROM inhalt WHERE mail=?", m) or ""
        return texte[m]

    def satz(t, von, bis):
        v = max(t.rfind("\n", 0, von), max((x for x, y in aussagen.saetze(t[:von + 300]) if x <= von), default=0) - 1) + 1
        e = t.find("\n", bis)
        return re.sub(r"\s+", " ", t[v:min(e if e >= 0 else len(t), bis + 90)]).strip()[:260]
    # 1. Dokumentfassungen: Zeilen, die bis auf eine Zahl oder ein Wort gleich sind
    wertepaare = set()
    for e in kanten:
        if e["art"] == "fassung" and e["a"] in drin and e["b"] in drin and e["status"] != "verworfen":
            alt, neu = (b.wert("SELECT f_text(text) FROM anhang WHERE sha=? AND text<>'' LIMIT 1", s) or "" for s in e["mehr"]["sha"])
            for x, y in geaendert(alt, neu)[:3]:
                aus.append((vid, e["a"], e["b"], "fassung", x[:260], y[:260], e["wert"], "hinweis"))
                wertepaare.add(frozenset(re.findall(r"\d[\d.,]*\d", x + " " + y)))
                break
    # 2. gleiche Bezeichnung, anderer Betrag
    zeit = {m: (lage.mail[m][2] or "9", m) for m in mails}
    je = defaultdict(dict)
    stellen = defaultdict(list)
    for m, von, bis, zahl, wae in sorted(betraege, key=lambda z: (zeit[z[0]], z[1])):
        t = text(m)
        stellen[m].append((zahl, wae, von, bis))
        if (e := etikett(t, von)) and not VEREINBART.search(t[max(0, von - 40):von]):
            je[(e, wae)].setdefault(m, (zahl, von, bis))
    gemeldet = set()
    for (e, _), werte in je.items():
        reihe = sorted(werte.items(), key=lambda z: zeit[z[0]])
        for (m1, x), (m2, y) in zip(reihe, reihe[1:]):
            if x[0] != y[0] and not _verschiedene_rechnungen(b, m1, m2):
                aus.append((vid, m1, m2, "betrag", satz(text(m1), *x[1:]), satz(text(m2), *y[1:]), e, "hinweis"))
                gemeldet.add((m2, frozenset((x[0], y[0]))))
    # 3. „vereinbart waren …“ gegen den Betrag, den die andere Seite zuletzt genannt hat
    for m in mails:
        for zahl, wae, von, bis in stellen[m] if m in vorrat["vereinbart"] else ():
            if not VEREINBART.search(text(m)[max(0, von - 60):von + 40]):
                continue
            ich = partei(lage.mail[m][1], lage.eigene)
            for m0 in reversed([x for x in mails if zeit[x] < zeit[m] and partei(lage.mail[x][1], lage.eigene) != ich and any(z[1] == wae for z in stellen[x])]):
                andere = [z for z in stellen[m0] if z[1] == wae]
                if all(z[0] != zahl for z in andere) and (m, frozenset((andere[0][0], zahl))) not in gemeldet:
                    aus.append((vid, m0, m, "vereinbart", satz(text(m0), *andere[0][2:]), satz(text(m), von, bis), "", "hinweis"))
                break
    # 4. gleicher Termin, anderer Tag
    tage = defaultdict(dict)
    for m, von, tag, bis in sorted(termine, key=lambda z: (zeit[z[0]], z[1])):
        t = text(m)
        if x := _TERMIN.search(re.split(r"[.!?]\s", t[max(0, von - 60):von])[-1]):
            tage[stamm(x[1].lower())].setdefault(m, (tag, von, bis))
    for e, werte in tage.items():
        reihe = sorted(werte.items(), key=lambda z: zeit[z[0]])
        aus += [(vid, m1, m2, "termin", satz(text(m1), *x[1:]), satz(text(m2), *y[1:]), e, "hinweis") for (m1, x), (m2, y) in zip(reihe, reihe[1:]) if x[0] != y[0] and x[0] >= lage.mail[m2][2][:10]]
    return aus


def _verschiedene_rechnungen(b: Bestand, m1: int, m2: int) -> bool:
    x, y = ({z[0] for z in b.zeilen("SELECT norm FROM fund WHERE art='referenz:rechnung' AND feld IN ('betreff','eigen') AND mail=?", m)} for m in (m1, m2))
    return bool(x and y and x.isdisjoint(y))


def geaendert(alt: str, neu: str) -> list[tuple[str, str]]:
    """Paare fast gleicher Zeilen mit unterschiedlichen Zahlen zuerst, danach mit anderen Wörtern."""
    import difflib
    a, c = ([z.strip() for z in t.splitlines() if z.strip()] for t in (alt[:200_000], neu[:200_000]))
    a, c = a[:3000], c[:3000]
    paare = []
    for art, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, c, autojunk=False).get_opcodes():
        if art != "replace":
            continue
        rest = list(range(j1, j2))[:40]
        for i in list(range(i1, i2))[:40]:
            best = max(rest, key=lambda j: difflib.SequenceMatcher(None, a[i], c[j]).ratio(), default=None)
            if best is not None and difflib.SequenceMatcher(None, a[i], c[best]).ratio() >= 0.6:
                paare.append((a[i], c[best]))
                rest.remove(best)
    return sorted(paare, key=lambda p: re.findall(r"\d+", p[0]) == re.findall(r"\d+", p[1]))


# ---------------------------------------------------------------- Schlagwörter
def _schlagwoerter(b: Bestand, lauf) -> None:
    """Je Gespräch bis zu sechs kennzeichnende Hauptwörter: hier häufig, im Bestand selten."""
    import math
    n = b.wert("SELECT count(*) FROM mail") or 1
    offen = [z[0] for z in b.zeilen("SELECT gespraech FROM mail WHERE liste=0 GROUP BY gespraech HAVING max(id)>? ORDER BY gespraech", b.einstellung("schlagwort_bis", 0))]
    haeufig: dict[str, int] = {}
    namen = {t for z in b.zeilen("SELECT DISTINCT name FROM adresse WHERE name<>''") for t in zerlege(z[0])}
    if lauf:
        lauf.menge, lauf.von = 0, len(offen)
    for i in range(0, len(offen), 300):
        if lauf and lauf.halt:
            return
        block, neu = offen[i:i + 300], []
        texte = defaultdict(list)
        for g, betreff, t in b.zeilen(f"SELECT m.gespraech, m.betreff, f_text(i.eigen) FROM mail m JOIN inhalt i ON i.mail=m.id WHERE m.gespraech IN ({','.join('?' * len(block))})", *block):
            texte[g] += [betreff, betreff, (t or "")[:6000]]
        for g, ts in texte.items():
            z, form = Counter(), {}
            for t in ts:
                for m in re.finditer(r"[^\W\d_]{4,}", t):
                    w = m[0]
                    k = w.lower()
                    # Im Deutschen tragen Hauptwörter den Inhalt; sie stehen groß, auch mitten im Satz.
                    satzanfang = not t[:m.start()].rstrip() or t[:m.start()].rstrip()[-1:] in ".!?:\n"
                    if k in aussagen.STOPP or k in namen:
                        continue
                    s = stamm(k)
                    z[s] += 2 if w[0].isupper() and not satzanfang else 0.6
                    form.setdefault(s, Counter())[w] += 1
            fehlt = [k for s in z if (k := max(form[s], key=form[s].get).lower()) not in haeufig]
            for j in range(0, len(fehlt), 400):
                teil = fehlt[j:j + 400]
                haeufig.update(dict.fromkeys(teil, 0))
                haeufig.update(b.zeilen(f"SELECT term, doc FROM wortschatz WHERE term IN ({','.join('?' * len(teil))})", *teil))
            wert = {}
            for s, x in z.items():
                f = max(form[s], key=form[s].get)
                d = haeufig.get(f.lower()) or 1
                if x >= 1.2 and d <= max(4, n * 0.08):
                    wert[s] = (x * math.log(1 + n / d), f)
            neu += [(g, s, f, round(w, 2)) for s, (w, f) in sorted(wert.items(), key=lambda p: -p[1][0])[:6]]
        with b.vorgang(still=True) as db:
            db.execute(f"DELETE FROM schlagwort WHERE gespraech IN ({','.join('?' * len(block))})", block)
            db.executemany("INSERT INTO schlagwort VALUES(?,?,?,?)", neu)
        if lauf:
            lauf.menge = i + len(block)
    with b.vorgang() as db:
        db.execute("DELETE FROM schlagwort WHERE gespraech NOT IN (SELECT gespraech FROM mail)")
        db.execute("INSERT INTO einstellung SELECT 'schlagwort_bis', coalesce(max(id),0) FROM mail WHERE true ON CONFLICT(id) DO UPDATE SET wert=excluded.wert")
    _worte_je_vorgang(b)
