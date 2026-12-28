"""Auswertung der Abfragen. Jede Bedingung liefert zwei Mengen: trifft sicher zu, lässt sich nicht sagen.

Mengen sind große Ganzzahlen, ein Bit je Nachricht. UND, ODER, NICHT kosten damit auch bei 100.000 Mails
nur Mikrosekunden. Gerechnet wird dreiwertig: „NICHT anhang:kündigung“ behauptet nichts über eine Mail,
deren Anhang nicht lesbar ist, sondern meldet sie als ungewiss.
"""
from __future__ import annotations

import json
import re
from collections import Counter

from . import abfrage
from .erkennung import kompakt
from .speicher import Bestand
from .woerter import abstand_hoechstens, erlaubte_fehler, grundform, norm, stamm, zerlege

SPALTE = {"betreff": "betreff", "text": "eigen", "zitat": "zitat", "signatur": "signatur", "anhang": "anhang", "datei": "dateiname"}
MAX_WOERTER = 800
_BITS = [[i for i in range(8) if b >> i & 1] for b in range(256)]


# ---------------------------------------------------------------- Mengen
def menge(ids) -> int:
    ids = list(ids)
    if not ids:
        return 0
    b = bytearray(max(ids) // 8 + 1)
    for i in ids:
        b[i >> 3] |= 1 << (i & 7)
    return int.from_bytes(b, "little")


def mitglieder(m: int) -> list[int]:
    aus = []
    for n, b in enumerate(m.to_bytes((m.bit_length() + 7) // 8, "little")):
        if b:
            aus += [n * 8 + i for i in _BITS[b]]
    return aus


class Auswertung:
    """Eine Abfrage an einem Bestand. Nach der Auswertung stehen hier auch Erklärung und Fundwörter."""

    def __init__(self, b: Bestand):
        self.b = b
        self.alle = b.gemerkt("alle", lambda: menge(z[0] for z in b.zeilen("SELECT id FROM mail")))
        self.mitgesucht: list[dict] = []
        self.hinweise: list[str] = []
        self.begriffe: list[dict] = []        # was in den Treffern hervorzuheben ist
        self.verneint = 0
        self.anhang_gefragt = False

    def ids(self, frage: str, *werte) -> int:
        return menge(z[0] for z in self.b.zeilen(frage, *werte))

    def feste(self, name: str, frage: str) -> int:
        return self.b.gemerkt("menge:" + name, lambda: self.ids(frage))

    # ------------------------------------------------ Baum
    def werte(self, x: dict | None) -> tuple[int, int]:
        if x is None:
            return self.alle, 0
        a = x["art"]
        if a == "und":
            t, moeglich = self.alle, self.alle
            for k in x["teile"]:
                kt, ku = self.werte(k)
                t &= kt
                moeglich &= kt | ku
            return t, moeglich & ~t
        if a == "oder":
            t = u = 0
            for k in x["teile"]:
                kt, ku = self.werte(k)
                t |= kt
                u |= ku
            return t, u & ~t
        if a == "nicht":
            self.verneint += 1
            t, u = self.werte(x["teil"])
            self.verneint -= 1
            return self.alle & ~t & ~u, u
        if a == "feld":
            t, u = self._feld(x)
        elif x.get("feld") and abfrage.FELDER[x["feld"]][0] == "person":
            t, u = self._person(x)
        else:
            t, u = self._text(x)
        return t & self.alle, u & self.alle & ~t

    # ------------------------------------------------ Wörter
    def _text(self, x) -> tuple[int, int]:
        feld = x.get("feld") or (x["a"].get("feld") if x["art"] == "nahe" else None)
        if feld and abfrage.FELDER[feld][0] == "person":
            raise abfrage.AbfrageFehler("NAHE geht nicht bei Personen.")
        spalte = f"{{{SPALTE[feld]}}} : " if feld else ""
        if x["art"] == "nahe":
            a, b = self._formen(x["a"]), self._formen(x["b"])
            paare = [f'NEAR({p} {q}, {x["n"]})' for p in a[:40] for q in b[:40]]
            if len(a) > 40 or len(b) > 40:
                self.hinweise.append("nahe_begrenzt")
            t = self._fts(spalte, paare)
        else:
            t = self._fts(spalte, self._formen(x))
            k = kompakt(x["text"])
            # Nummern unabhängig von Trennzeichen: VN20241187 findet VN-2024/1187.
            if x["art"] == "wort" and sum(c.isdigit() for c in k) >= 4 and feld in (None, "anhang", "betreff", "text", "zitat", "signatur"):
                ort = "" if not feld else " AND feld='%s'" % ("eigen" if feld == "text" else feld)
                t |= self.ids(f"SELECT DISTINCT mail FROM fund WHERE (art LIKE 'referenz:%' OR art='iban') AND norm=?{ort}", k)
        if feld in (None, "anhang"):
            self.anhang_gefragt = True
        return t, self._unlesbar() if feld == "anhang" else 0

    def _unlesbar(self) -> int:
        return self.feste("unlesbar", "SELECT id FROM mail WHERE offen>0")

    def _fts(self, spalte: str, formen: list[str]) -> int:
        if not formen:
            return 0
        return self.ids("SELECT rowid FROM volltext WHERE volltext MATCH ?", f"{spalte}({' OR '.join(formen)})")

    def _formen(self, x) -> list[str]:
        """FTS5-Ausdrücke für ein Wort oder eine Folge; merkt sich, welche Wörter mitgesucht wurden."""
        teile = zerlege(x["text"])
        feld = x.get("feld")
        if x["art"] == "folge" or len(teile) > 1:
            self._merke(feld, [teile])
            return ['"' + " ".join(teile) + '"' + ("*" if x.get("modus") == "anfang" else "")]
        w = teile[0]
        formen = self.formen(w, x["modus"])
        if len(formen) > MAX_WOERTER:
            self.hinweise.append("zu_viele_formen")
            formen = formen[:MAX_WOERTER]
        self._merke(feld, [[f] for f in formen])
        if not self.verneint or len(formen) != 1:
            self.mitgesucht.append({"wort": abfrage.schreibe({k: v for k, v in x.items() if k != "feld"}), "auch": [f for f in formen if f != w][:60], "anzahl": len(formen), "selbst": w in formen,
                                    "verwandt": self._zusammengesetzt(w, formen) if x["modus"] == "normal" else 0, "feld": feld, "text": x["text"]})
        return [f'"{f}"' for f in formen]

    def _zusammengesetzt(self, w: str, formen: list[str]) -> int:
        """Wie viele längere Wörter enthalten dieses Wort (Mietvertrag bei Vertrag)? Für den Vorschlag im Fenster."""
        n = norm(w)
        if len(n) < 4 or any(c.isdigit() for c in n):
            return 0
        return len({z[0] for z in self.b.zeilen("SELECT wort FROM wort WHERE norm LIKE ? OR stamm LIKE ? LIMIT 500", f"%{n}%", f"%{grundform(w)}%")} - set(formen))

    def _merke(self, feld, folgen):
        if not self.verneint:
            self.begriffe.append({"feld": SPALTE.get(feld, feld) if feld else None, "folgen": folgen})

    def formen(self, w: str, modus: str) -> list[str]:
        b, n = self.b, norm(w)
        if modus == "genau":
            return [z[0] for z in b.zeilen("SELECT wort FROM wort WHERE wort=?", w)]
        if modus in ("anfang", "teil"):
            muster = "{}%" if modus == "anfang" else "%{}%"
            return [z[0] for z in b.zeilen("SELECT wort FROM wort WHERE norm LIKE ? ESCAPE '\\' OR stamm LIKE ? ESCAPE '\\' ORDER BY length(wort), wort LIMIT ?",
                                           muster.format(_woertlich(n)), muster.format(_woertlich(grundform(w))), MAX_WOERTER + 1)]
        aus = dict.fromkeys(z[0] for z in b.zeilen("SELECT wort FROM wort WHERE norm=?", n))
        if len(w) >= 4 and not any(c.isdigit() for c in w):
            aus.update(dict.fromkeys(z[0] for z in b.zeilen("SELECT wort FROM wort WHERE stamm=?", stamm(w))))
        if modus == "tolerant" and (k := erlaubte_fehler(n)):
            maske = _maske(n)
            for wort, nn, m in b.gemerkt("wortmasken", lambda: [(z[0], z[1], _maske(z[1])) for z in b.zeilen("SELECT wort, norm FROM wort")]):
                if (m ^ maske).bit_count() <= 2 * k and abs(len(nn) - len(n)) <= k and wort not in aus and abstand_hoechstens(n, nn, k):
                    aus[wort] = None
        return sorted(aus, key=lambda f: (f != w, f))

    # ------------------------------------------------ Personen
    def leuteliste(self) -> list[tuple]:
        return [(n, a, f"{norm(n)} {norm(a)}") for n, a in self.b.zeilen("SELECT DISTINCT name, adresse FROM adresse")]

    def _person(self, x) -> tuple[int, int]:
        feld = x["feld"]
        rollen = {"beteiligt": ("von", "an", "cc", "bcc")}.get(feld, (feld,))
        leute = self.b.gemerkt("leute", self.leuteliste)
        t = norm(x["text"])
        teile = zerlege(t)
        treffer = []
        for n, a, k in leute:
            if x["art"] == "folge" or x["modus"] == "genau":
                ok = a == x["text"].lower() or re.search(rf"(?<![^\W_]){re.escape(' '.join(teile))}(?![^\W_])", " ".join(zerlege(k)))
            elif x["modus"] == "tolerant":
                worte = zerlege(k)
                ok = all(any(abstand_hoechstens(p, w, erlaubte_fehler(p)) for w in worte) for p in teile)
            elif x["modus"] == "teil":
                ok = t in k
            else:
                ok = t in k if "@" in t else all(re.search(rf"(?<![^\W_]){re.escape(p)}", k) for p in teile)
            if ok:
                treffer.append((n, a))
        self.begriffe += [] if self.verneint else [{"feld": "personen", "folgen": [teile]}]
        m = 0
        for i in range(0, len(treffer), 200):
            block = treffer[i:i + 200]
            m |= self.ids(f"SELECT DISTINCT mail FROM adresse WHERE rolle IN ({','.join('?' * len(rollen))}) AND (name, adresse) IN (VALUES {','.join(['(?,?)'] * len(block))})", *rollen, *[w for p in block for w in p])
        # BCC steht nur in selbst gesendeten Mails. Fehlt die Angabe, heißt das nicht, dass es keinen gab.
        u = self.alle & ~self.feste("bcc", "SELECT DISTINCT mail FROM adresse WHERE rolle='bcc'") if feld == "bcc" else 0
        return m, u

    # ------------------------------------------------ Felder
    def _feld(self, x) -> tuple[int, int]:
        f, w = x["feld"], x["wert"]
        sorte = abfrage.FELDER[f][0]
        if sorte == "zeit":
            von, bis = self._grenzen(x)
            if f in ("datum", "empfangen"):
                sp = "gesendet" if f == "datum" else "empfangen"
                # Ganze Tage nach der Uhr dieses Rechners, so wie die Liste sie anzeigt.
                t = self.ids(f"SELECT id FROM mail WHERE {sp}<>'' AND date({sp},'localtime') BETWEEN ? AND ?", von, bis)
                return t, self.feste("ohne_" + sp, f"SELECT id FROM mail WHERE {sp}=''")
            arten = "('frist')" if f == "frist" else "('frist','datum')"
            return self.ids(f"SELECT DISTINCT mail FROM fund WHERE art IN {arten} AND zahl BETWEEN ? AND ?", int(von.replace("-", "")), int(bis.replace("-", ""))), 0
        if sorte == "geld":
            c, wae = abfrage.geld(w or x.get("bis"))
            v = x["vergleich"]
            if v == "..":
                lo, hi = abfrage.geld(w)[0] if w else 0, abfrage.geld(x["bis"])[0] if x["bis"] else 2**62
                wae = wae or (abfrage.geld(x["bis"])[1] if x["bis"] else "")
            else:
                lo, hi = {"=": (c, c), ">=": (c, 2**62), "<=": (0, c), ">": (c + 1, 2**62), "<": (0, c - 1)}[v]
            self.anhang_gefragt = True
            return self.ids("SELECT DISTINCT mail FROM fund WHERE art='betrag' AND zahl BETWEEN ? AND ? AND (?='' OR waehrung=?)", lo, hi, wae, wae), 0
        if sorte == "groesse":
            v, n = x["vergleich"], abfrage.groesse(w or "0b")[0]
            if v == "..":
                return self.ids("SELECT id FROM mail WHERE groesse BETWEEN ? AND ?", n, abfrage.groesse(x["bis"])[0] if x["bis"] else 2**62), 0
            return self.ids(f"SELECT id FROM mail WHERE groesse {v} ?", n), 0
        if sorte == "nummer":
            k = kompakt(w)
            self.anhang_gefragt = True
            if not self.verneint:
                self.begriffe.append({"feld": None, "folgen": [zerlege(z[0]) for z in self.b.zeilen("SELECT DISTINCT wert FROM fund WHERE (art LIKE 'referenz:%' OR art='iban') AND norm LIKE ? LIMIT 50", f"%{k}%")]})
            t = self.ids("SELECT DISTINCT mail FROM fund WHERE (art LIKE 'referenz:%' OR art='iban') AND norm LIKE ?", f"%{k}%")
            if teile := zerlege(w):              # auch ohne „Nr.“ davor, wenn sie genau so im Text steht
                t |= self._fts("", ['"' + " ".join(teile) + '"'])
                if not self.verneint:
                    self.begriffe.append({"feld": None, "folgen": [teile]})
            return t, 0
        if sorte == "domain":
            d = w.lower().lstrip("@.")
            return self.ids("SELECT DISTINCT mail FROM adresse WHERE rolle<>'antwort' AND (domain=? OR domain LIKE ? ESCAPE '\\')", d, "%." + _woertlich(d)), 0
        if sorte == "typ":
            e = abfrage.TYPEN.get(w.lower(), w.lower().lstrip(".")).split()
            return self.ids(f"SELECT DISTINCT mail FROM anhang WHERE eingebettet=0 AND endung IN ({','.join('?' * len(e))})", *e), 0
        if sorte == "id":
            return self.ids("SELECT mail FROM vorgang_mail WHERE vorgang=?" if f == "vorgang" else "SELECT id FROM mail WHERE gespraech=?", int(w)), 0
        if sorte == "beleg":
            return self.feste("beleg_" + w, f"SELECT mail FROM vorgang_mail WHERE status='{w}'" if w != "bestaetigt" else "SELECT a FROM beziehung WHERE status='bestaetigt' UNION SELECT b FROM beziehung WHERE status='bestaetigt'"), 0
        if sorte == "bezug":
            return self._bezug(*w.split("/")), 0
        if sorte == "name":
            n = norm(w)
            if f == "thema":
                s = stamm(w)
                return self.ids("SELECT id FROM mail WHERE gespraech IN (SELECT gespraech FROM schlagwort WHERE stamm=?)", s), 0
            if f == "label":
                return self._mehrfach("labels", lambda k: norm(k) == n), 0
            if f == "konto":
                return self._mehrfach("quellen", lambda k: n in norm(k)), 0
            return self._mehrfach("ordner", lambda k: norm(k.split("\x1f")[1]) == n or norm(k.split("\x1f")[1]).endswith("/" + n)), 0
        if f == "hat":
            if w == "anhang":
                return self.feste("mit_anhang", "SELECT id FROM mail WHERE anhaenge>0"), 0
            if w == "frage":
                return self.feste("frage", "SELECT id FROM mail WHERE frage=1"), 0
            if w in ("frist", "betrag"):
                return self.feste("hat_" + w, f"SELECT DISTINCT mail FROM fund WHERE art='{w}'"), 0
            if w == "nummer":
                return self.feste("hat_nr", "SELECT DISTINCT mail FROM fund WHERE art LIKE 'referenz:%' OR art='iban'"), 0
            if w == "label":
                return self._mehrfach("labels", lambda k: True), 0
            if w in ("zusage", "bitte", "entscheidung", "widerruf", "erledigt"):
                return self.feste("hat_" + w, f"SELECT DISTINCT mail FROM aussage WHERE art='{w}' AND status<>'verworfen'"), 0
            if w == "offenes":
                self.hinweise.append("offenes")
                return self.feste("hat_offenes", "SELECT DISTINCT mail FROM aussage WHERE stand IN ('offen','verschoben') AND status<>'verworfen'"), 0
            if w == "widerspruch":
                return self.feste("hat_widerspruch", "SELECT a FROM widerspruch WHERE status<>'verworfen' UNION SELECT b FROM widerspruch WHERE status<>'verworfen'"), 0
            if w == "vorgang":
                return self.feste("hat_vorgang", "SELECT DISTINCT mail FROM vorgang_mail"), 0
            t = self.feste("hat_" + w, f"SELECT DISTINCT mail FROM adresse WHERE rolle='{w}'")
            return t, self.alle & ~t if w == "bcc" else 0
        # ist:
        fest = {"gelesen": ("gelesen=1", "gelesen IS NULL"), "ungelesen": ("gelesen=0", "gelesen IS NULL"), "markiert": ("markiert=1", "markiert IS NULL"), "gesendet": ("richtung='gesendet'", "richtung=''"),
                "empfangen": ("richtung='empfangen'", "richtung=''"), "rundmail": ("liste=1", ""), "beantwortet": ("beantwortet=1", ""), "unbeantwortet": ("beantwortet=0", ""),
                "mehrfach": ("id IN (SELECT mail FROM fundort GROUP BY mail HAVING count(*)>1)", ""), "verschwunden": ("id NOT IN (SELECT mail FROM fundort)", ""), "unlesbar": ("offen>0", ""), "mangelhaft": ("maengel<>'[]'", "")}[w]
        if w == "unbeantwortet":
            self.hinweise.append("unbeantwortet")
        return self.feste("ist_" + w, "SELECT id FROM mail WHERE " + fest[0]), self.feste("offen_" + w, "SELECT id FROM mail WHERE " + fest[1]) if fest[1] else 0

    def _bezug(self, art: str, mail: str) -> int:
        """Mails, die mit einer bestimmten Mail verbunden sind, über alle Stufen derselben Art hinweg."""
        i = int(mail)
        if art == "vorgang":
            m = self.ids("SELECT mail FROM vorgang_mail WHERE vorgang IN (SELECT vorgang FROM vorgang_mail WHERE mail=?)", i)
        elif art == "antwort":
            m = self.ids("SELECT y.id FROM mail x JOIN mail y ON y.antwort_auf=x.mid WHERE x.id=? AND x.mid<>''", i)
        else:
            wo = {"alle": "status<>'verworfen'", "hinweis": "status='hinweis'"}.get(art, f"art='{art}' AND status<>'verworfen'")
            m = self.ids(f"WITH RECURSIVE n(x) AS (VALUES(?) UNION SELECT CASE WHEN a=n.x THEN b ELSE a END FROM n JOIN beziehung ON (a=n.x OR b=n.x) AND {wo} LIMIT 5000) SELECT x FROM n", i)
        return m & ~menge([i])

    @staticmethod
    def _grenzen(x) -> tuple[str, str]:
        v, a = x["vergleich"], abfrage.zeitraum(x["wert"]) if x["wert"] else ("0000-01-01", "")
        if v == "..":
            return a[0], abfrage.zeitraum(x["bis"])[1] if x["bis"] else "9999-12-31"
        import datetime as dt
        tag = dt.timedelta(1)
        return {"=": a, ">=": (a[0], "9999-12-31"), "<=": ("0000-01-01", a[1]), ">": ((dt.date.fromisoformat(a[1]) + tag).isoformat(), "9999-12-31"),
                "<": ("0000-01-01", (dt.date.fromisoformat(a[0]) - tag).isoformat())}[v]

    def _mehrfach(self, name: str, passt) -> int:
        m = 0
        for k, bits in mehrfach(self.b, name).items():
            if passt(k):
                m |= bits
        return m


def _woertlich(t: str) -> str:
    """Für LIKE: Platzhalter im Suchwort sind gewöhnliche Zeichen."""
    return re.sub(r"([\\%_])", r"\\\1", t)


def _maske(w: str) -> int:
    m = 0
    for c in w:
        m |= 1 << (ord(c) % 61)
    return m


# ---------------------------------------------------------------- Facetten
def mehrfach(b: Bestand, name: str) -> dict[str, int]:
    """Merkmale, von denen eine Mail mehrere haben kann: Ordner, Quellen, Labels, Anhangstypen."""
    def hole():
        s: dict[str, list] = {}
        if name == "ordner":
            for m, q, p in b.zeilen("SELECT DISTINCT f.mail, q.name, o.pfad FROM fundort f JOIN ordner o ON o.id=f.ordner JOIN quelle q ON q.id=o.quelle"):
                s.setdefault(f"{q}\x1f{p}", []).append(m)
        elif name == "quellen":
            for m, q in b.zeilen("SELECT DISTINCT f.mail, q.name FROM fundort f JOIN ordner o ON o.id=f.ordner JOIN quelle q ON q.id=o.quelle"):
                s.setdefault(q, []).append(m)
        elif name == "labels":
            for m, l in b.zeilen("SELECT mail, labels FROM fundort WHERE labels<>'[]'"):
                for x in json.loads(l):
                    s.setdefault(x, []).append(m)
        else:
            gruppe = {e: t for t, es in abfrage.TYPEN.items() for e in es.split()}
            for m, e in b.zeilen("SELECT DISTINCT mail, endung FROM anhang WHERE eingebettet=0"):
                s.setdefault(gruppe.get(e, e or "?"), []).append(m)
        return {k: menge(v) for k, v in s.items()}
    return b.gemerkt("mehrfach:" + name, hole)


def _spalten(b: Bestand) -> dict[int, tuple]:
    return b.gemerkt("spalten", lambda: {z[0]: z[1:] for z in b.zeilen("SELECT id, von, domain, substr(gesendet,1,4), richtung, gelesen, liste, anhaenge>0 FROM mail")})


def _zitiert(w: str) -> str:
    return f'"{w}"' if re.search(r'[\s()"]', w) else w


def facetten(b: Bestand, treffer: int, ids: list[int]) -> list[dict]:
    sp = _spalten(b)
    zeilen = [sp[i] for i in ids if i in sp]
    name = {a: n for a, n in b.gemerkt("namen", lambda: b.zeilen("SELECT von, von_name FROM mail WHERE von_name<>'' GROUP BY von"))}

    def einfach(i, feld, zahl=8, text=None):
        z = Counter(x[i] for x in zeilen if x[i])
        return {"feld": feld, "gesamt": len(z), "werte": [{"text": (text or {}).get(k) or k, "abfrage": f"{feld}:{_zitiert(k)}", "anzahl": n} for k, n in z.most_common(zahl)]}

    def viele(nm, feld, zahl=8):
        z = [(k, n) for k, m in mehrfach(b, nm).items() if (n := (m & treffer).bit_count())]
        z.sort(key=lambda p: (-p[1], p[0]))
        return {"feld": feld, "gesamt": len(z), "werte": [{"text": k.split("\x1f")[-1], "abfrage": f"{feld}:{_zitiert(k.split(chr(31))[-1])}", "anzahl": n} for k, n in z[:zahl]]}
    jahre = einfach(2, "datum", 40)
    jahre["werte"].sort(key=lambda w: w["text"], reverse=True)
    status = [("ist:ungelesen", sum(x[4] == 0 for x in zeilen)), ("ist:gesendet", sum(x[3] == "gesendet" for x in zeilen)), ("ist:empfangen", sum(x[3] == "empfangen" for x in zeilen)),
              ("hat:anhang", sum(bool(x[6]) for x in zeilen)), ("ist:rundmail", sum(bool(x[5]) for x in zeilen))]
    aus = [viele("quellen", "konto"), jahre, einfach(0, "von", 10, name), einfach(1, "domain"), viele("ordner", "ordner", 10), viele("labels", "label", 10), viele("typen", "typ", 10),
           {"feld": "status", "gesamt": 0, "werte": [{"text": a, "abfrage": a, "anzahl": n} for a, n in status if n]}]
    return [f for f in aus if f["werte"] and not (f["feld"] in ("konto",) and f["gesamt"] < 2)]


# ---------------------------------------------------------------- Ergebnisliste
SORTIERUNG = {"datum": "gesendet DESC, id DESC", "datum_auf": "gesendet='' , gesendet, id", "absender": "lower(CASE WHEN von_name='' THEN von ELSE von_name END), gesendet DESC",
              "betreff": "thema, gesendet DESC", "groesse": "groesse DESC, id"}


def _reihe(b: Bestand, sortierung: str) -> list[int]:
    return b.gemerkt("reihe:" + sortierung, lambda: [z[0] for z in b.zeilen(f"SELECT id FROM mail ORDER BY {SORTIERUNG[sortierung]}")])


def _geordnet(b: Bestand, m: int, sortierung: str, a: Auswertung) -> list[int]:
    if sortierung == "treffer":
        formen = ['"' + " ".join(f) + '"' for g in a.begriffe if g["feld"] != "personen" for f in g["folgen"]][:300]
        if formen:
            # Betreff zählt am meisten, Zitat und Signatur am wenigsten.
            rang = [z[0] for z in b.zeilen("SELECT rowid FROM volltext WHERE volltext MATCH ? ORDER BY bm25(volltext, 8, 4, 0.6, 0.4, 3, 5, 2)", " OR ".join(formen))]
            drin = set(mitglieder(m))
            aus = [i for i in rang if i in drin]
            fehlt = drin.difference(aus)
            return aus + [i for i in _reihe(b, "datum") if i in fehlt]
        sortierung = "datum"
    flagge = m.to_bytes((max(m.bit_length(), 1) + 7) // 8 + 1, "little")
    grenze = len(flagge) * 8
    return [i for i in _reihe(b, sortierung) if i < grenze and flagge[i >> 3] >> (i & 7) & 1]


def suche(b: Bestand, baum: dict | None, einheit: str = "mails", sortierung: str = "datum", ab: int = 0, anzahl: int = 60, nur_ungewisse: bool = False, mit_facetten: bool = True) -> dict:
    if sortierung not in (*SORTIERUNG, "treffer"):
        sortierung = "datum"
    schluessel = f"suche:{abfrage.schreibe(baum)}"
    a, t, u = b.gemerkt(schluessel, lambda: _werte(b, baum))
    m = u if nur_ungewisse else t
    ids = b.gemerkt(f"{schluessel}|{sortierung}|{nur_ungewisse}", lambda: _geordnet(b, m, sortierung, a))
    aus = {"abfrage": abfrage.schreibe(baum), "baum": baum, "mails": len(ids), "ungewiss": u.bit_count(), "mitgesucht": a.mitgesucht, "hinweise": list(dict.fromkeys(a.hinweise)),
           "nicht_gelesen": (t & a._unlesbar()).bit_count() if a.anhang_gefragt and not nur_ungewisse else 0, "ohne_anhangtext": (a.alle & a._unlesbar() & ~t).bit_count() if a.anhang_gefragt else 0}
    if einheit == "gespraeche":
        gruppen = b.gemerkt(f"{schluessel}|{sortierung}|{nur_ungewisse}|g", lambda: _gruppen(b, ids))
        aus["anzahl"] = len(gruppen)
        aus["zeilen"] = zeilen(b, [g[0] for g in gruppen[ab:ab + anzahl]], a)
        gesamt = dict(b.gemerkt("gespraechsgroesse", lambda: b.zeilen("SELECT gespraech, count(*) FROM mail GROUP BY gespraech")))
        for z, g in zip(aus["zeilen"], gruppen[ab:ab + anzahl]):
            z["im_gespraech"], z["davon_treffer"] = gesamt.get(z["gespraech"], 1), g[1]
    elif einheit == "dokumente":
        dok = b.gemerkt(f"{schluessel}|{sortierung}|{nur_ungewisse}|d", lambda: _dokumente(b, ids, a))
        aus["anzahl"], aus["zeilen"] = len(dok), _dokumentzeilen(b, dok[ab:ab + anzahl], a)
    else:
        aus["anzahl"], aus["zeilen"] = len(ids), zeilen(b, ids[ab:ab + anzahl], a)
    if mit_facetten:
        aus["facetten"] = b.gemerkt(f"{schluessel}|{nur_ungewisse}|f", lambda: facetten(b, m, ids))
    return aus


def _werte(b, baum):
    a = Auswertung(b)
    t, u = a.werte(baum)
    return a, t, u


def _gruppen(b, ids) -> list[tuple[int, int]]:
    g = dict(b.gemerkt("gespraeche", lambda: b.zeilen("SELECT id, gespraech FROM mail")))
    ids = [i for i in ids if i in g]
    zahl = Counter(g[i] for i in ids)
    gesehen, aus = set(), []
    for i in ids:
        if g[i] not in gesehen:
            gesehen.add(g[i])
            aus.append((i, zahl[g[i]]))
    return aus


def _dokumente(b, ids, a) -> list[tuple]:
    """Je Datei eine Zeile, auch wenn sie an mehreren Mails hängt. Wird nach Anhangtext gesucht, nur passende Dateien."""
    je_mail: dict[int, list] = {}
    for z in b.gemerkt("anhangliste", lambda: b.zeilen("SELECT mail, id, sha, name FROM anhang WHERE eingebettet=0 ORDER BY nr")):
        je_mail.setdefault(z[0], []).append(z)
    aus: dict[str, list] = {}
    for i in ids:
        for _, aid, sha, _n in je_mail.get(i, ()):
            aus.setdefault(sha, []).append(aid)
    return list(aus.values())


def _dokumentzeilen(b, gruppen, a) -> list[dict]:
    aus = []
    for g in gruppen:
        d = b.eins("SELECT a.id, a.mail, a.nr, a.name, a.typ, a.endung, a.groesse, a.zustand, a.hinweis, f_text(a.text) text, m.gesendet, m.von, m.von_name, m.betreff FROM anhang a JOIN mail m ON m.id=a.mail WHERE a.id=?", g[0])
        text = d.pop("text")
        d["mal"] = len(g)
        d["stelle"] = ausschnitt(text, a.begriffe, "anhang") or (ausschnitt(d["name"], a.begriffe, "dateiname") and {"vor": "", "teile": [[d["name"], 1]], "feld": "dateiname"}) or None
        aus.append(d)
    return aus


def zeilen(b: Bestand, ids: list[int], a: Auswertung | None = None) -> list[dict]:
    if not ids:
        return []
    p = ",".join("?" * len(ids))
    z = {m["id"]: m for m in b.alle(f"SELECT id, betreff, von, von_name, gesendet, zone, empfangen, richtung, gelesen, markiert, anhaenge, offen, liste, gespraech, vorschau, groesse, frage, beantwortet FROM mail WHERE id IN ({p})", *ids)}
    an: dict[int, str] = {}
    for m, n, ad in b.zeilen(f"SELECT mail, name, adresse FROM adresse WHERE rolle='an' AND mail IN ({p})", *ids):
        an.setdefault(m, n or ad)
    ids = [i for i in ids if i in z]      # gerade entfernte Mails
    for i in ids:
        z[i]["an"] = an.get(i, "")
        if a and a.begriffe:
            z[i]["fundstellen"] = fundstellen(b, i, z[i]["betreff"], a.begriffe)
    return [z[i] for i in ids]


# ---------------------------------------------------------------- Warum gefunden
def _finde(text: str, klein: str, folge: list[str], ab: int = 0) -> tuple[int, int] | None:
    """Erste Stelle einer Wortfolge als ganze Wörter."""
    if len(folge) == 1:
        w, i = folge[0], ab
        while (i := klein.find(w, i)) >= 0:
            e = i + len(w)
            if (i == 0 or not (klein[i - 1].isalnum())) and (e == len(klein) or not klein[e].isalnum()):
                return i, e
            i = e
        return None
    m = re.compile(r"(?<![^\W_])" + r"[\W_]+".join(map(re.escape, folge))).search(klein, ab)
    return m.span() if m else None


def ausschnitt(text: str, begriffe: list[dict], feld: str) -> dict | None:
    """Kurzer Ausschnitt um den ersten Fund, mit Kennzeichnung der Fundwörter."""
    if not text:
        return None
    klein = text.lower()
    if len(klein) != len(text):           # seltene Zeichen ändern beim Kleinschreiben die Länge
        klein = "".join(c.lower() if len(c.lower()) == 1 else c for c in text)
    folgen = [f for g in begriffe if g["feld"] in (None, feld) for f in g["folgen"][:200] if f]
    erste = min((s for f in folgen if (s := _finde(text, klein, f))), default=None)
    if not erste:
        return None
    a = max(0, erste[0] - 26)      # wenig Vorlauf, damit das Fundwort in der Liste sichtbar bleibt
    if a:
        a = next((i + 1 for i in range(a, erste[0]) if text[i].isspace()), a)
    b = min(len(text), erste[1] + 130)
    stellen = []
    for f in folgen:
        i = a
        while (s := _finde(text[:b], klein[:b], f, i)):
            stellen.append(s)
            i = s[1]
    teile, i = [], a
    for v, e in sorted(stellen):
        if v < i:
            continue
        teile += [[text[i:v], 0], [text[v:e], 1]]
        i = e
    teile.append([text[i:b], 0])
    return {"feld": feld, "vor": "…" if a else "", "nach": "…" if b < len(text) else "", "teile": [[re.sub(r"\s+", " ", t), k] for t, k in teile if t]}


def fundstellen(b: Bestand, mail: int, betreff: str, begriffe: list[dict]) -> list[dict]:
    aus = []
    i = b.inhalt(mail)
    for feld, text in (("betreff", betreff), ("eigen", i.get("eigen")), ("zitat", i.get("zitat")), ("signatur", i.get("signatur"))):
        if s := ausschnitt(text, begriffe, feld):
            aus.append(s)
    if any(g["feld"] in (None, "personen") for g in begriffe) and (s := ausschnitt("\n".join(f"{n} <{a}>" for n, a in b.zeilen("SELECT name, adresse FROM adresse WHERE mail=? AND rolle<>'antwort'", mail)), begriffe, "personen")):
        aus.append(s)
    if any(g["feld"] in (None, "anhang", "dateiname") for g in begriffe):
        for n, t, aid in b.zeilen("SELECT name, f_text(text), id FROM anhang WHERE mail=?", mail):
            if s := ausschnitt(t, begriffe, "anhang"):
                aus.append({**s, "datei": n, "anhang": aid})
            elif s := ausschnitt(n, begriffe, "dateiname"):
                aus.append(s)
    return aus


def vorwaermen(b: Bestand) -> None:
    """Alles, was fast jede Suche braucht, einmal ausrechnen."""
    suche(b, None)
    for n in ("ordner", "quellen", "labels", "typen"):
        mehrfach(b, n)
    a = Auswertung(b)
    a._unlesbar()
    b.gemerkt("leute", lambda: a.leuteliste())
