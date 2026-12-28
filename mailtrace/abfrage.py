"""Die Abfragesprache: Text ⇄ Baum ⇄ Text, verlustfrei. Der Baum ist zugleich das Format der grafischen Suche.

  vertrag                 Wortformen und Schreibweisen (Vertrag, Verträge, Vertrages)
  =vertrag                genau dieses Wort            vertrag~   verzeiht Tippfehler
  vertrag*                Wortanfang                   *vertrag*  Wortteil (Mietvertragsentwurf)
  "zum 1. juli"           genaue Wortfolge             a NAHE/5 b höchstens 5 Wörter dazwischen
  a b   a UND b           beides                       a ODER b   eines von beiden
  NICHT a   -a            Ausschluss                   ( … )      Gruppe
  feld:wert   feld:(a ODER b)   datum:2024-01..2024-06   betrag:>=1000

Englische und spanische Feldnamen sowie AND, OR, NOT, NEAR werden verstanden.
"""
from __future__ import annotations

import datetime as dt
import re

from . import MailFehler

# Name: (Sorte, andere Namen)
FELDER = {
    "betreff": ("text", "subject asunto"), "text": ("text", "body cuerpo inhalt"), "zitat": ("text", "quote cita"), "signatur": ("text", "signature firma"),
    "anhang": ("text", "attachment adjunto"), "datei": ("text", "filename file archivo dateiname"),
    "von": ("person", "from de absender"), "an": ("person", "to para empfaenger empfänger"), "cc": ("person", ""), "bcc": ("person", ""), "beteiligt": ("person", "person participant participante"),
    "domain": ("domain", "dominio unternehmen company empresa"), "konto": ("name", "quelle account source cuenta"), "ordner": ("name", "folder carpeta"), "label": ("name", "etiqueta kategorie"),
    "datum": ("zeit", "date fecha gesendet sent"), "empfangen": ("zeit", "received recibido"), "ereignis": ("zeit", "event evento"), "frist": ("zeit", "deadline due plazo"),
    "betrag": ("geld", "amount importe"), "nummer": ("nummer", "number numero número referenz reference"), "groesse": ("groesse", "größe size tamaño tamano"),
    "typ": ("typ", "type tipo"), "hat": ("hat", "has tiene"), "ist": ("ist", "is es"), "gespraech": ("id", "gespräch thread conversacion conversación"),
    "vorgang": ("id", "matter expediente akte"), "thema": ("name", "topic tema"), "bezug": ("bezug", "related relacion relación"), "beleg": ("beleg", "evidence prueba"),
}
ALIAS = {n: k for k, (_, a) in FELDER.items() for n in (k, *a.split())}
HAT = {"anhang": "attachment adjunto", "frage": "question pregunta", "frist": "deadline plazo", "betrag": "amount importe", "nummer": "number numero número", "cc": "", "bcc": "", "label": "etiqueta",
       "zusage": "commitment compromiso", "bitte": "ask petición peticion", "entscheidung": "decision decisión", "widerruf": "withdrawal retirada", "erledigt": "completion cumplimiento", "offenes": "open pendiente", "widerspruch": "contradiction contradicción contradiccion", "vorgang": "matter expediente"}
IST = {"gelesen": "read leido leído", "ungelesen": "unread noleido", "markiert": "starred flagged destacado", "gesendet": "sent enviado", "empfangen": "received recibido", "rundmail": "newsletter list boletin boletín",
       "beantwortet": "answered respondido", "unbeantwortet": "unanswered sinrespuesta", "mehrfach": "duplicate duplicado", "verschwunden": "vanished desaparecido", "unlesbar": "unreadable ilegible", "mangelhaft": "defective defectuoso"}
TYPEN = {"pdf": "pdf", "word": "docx docm doc odt rtf dotx", "excel": "xlsx xlsm xls ods csv xltx", "powerpoint": "pptx pptm ppt odp ppsx", "bild": "png jpg jpeg gif tif tiff bmp webp heic heif svg", "archiv": "zip 7z rar gz tar",
         "nachricht": "eml msg", "kalender": "ics", "text": "txt md log html htm xml json"}
BELEG = {"belegt": "documented probado", "hinweis": "hint indicio", "bestaetigt": "bestätigt confirmed confirmado"}
BEZUG = {"alle": "all todos", "nummer": "number numero número", "datei": "file archivo", "fassung": "version versión", "antwort": "reply respuesta", "vorgang": "matter expediente", "hinweis": "hint indicio"}
_wahl = {"hat": HAT, "ist": IST, "beleg": BELEG}


class AbfrageFehler(MailFehler):
    def __init__(self, text: str, stelle: int = 0, laenge: int = 1, werte=()):
        super().__init__(text, *werte)
        self.stelle, self.laenge = stelle, laenge


# ---------------------------------------------------------------- Zerlegen
_ZEICHEN = re.compile(r"""(?P<leer>\s+)|(?P<auf>\()|(?P<zu>\))|(?P<feld>-?[A-Za-zÄÖÜäöüßñáéíóú]+:)|(?P<nahe>(?:NAHE|NEAR|CERCA)(?:/\d+)?(?=\s|$))|(?P<und>(?:UND|AND)(?=[\s(]|$))|(?P<oder>(?:ODER|OR)(?=[\s(]|$))"""
                      r"""|(?P<nicht>(?:NICHT|NOT)(?=[\s(]|$))|(?P<folge>-?"[^"]*"?)|(?P<wort>[^\s()"]+)""", re.X)


def _zerlege(t: str) -> list[tuple[str, str, int]]:
    aus, i = [], 0
    while i < len(t):
        m = _ZEICHEN.match(t, i)
        art = m.lastgroup
        if art == "feld" and m.group().lstrip("-").rstrip(":").lower() not in ALIAS:
            w = m.group().lstrip("-").rstrip(":")
            if w.lower() in ("http", "https", "mailto", "ftp") or t[m.end():m.end() + 1].strip() == "":
                m = re.compile(r"\S+").match(t, i)
                art = "wort"
            else:
                raise AbfrageFehler("Das Feld „{0}“ gibt es nicht. Möglich sind: {1}. Ist ein Doppelpunkt im Text gemeint, bitte in Anführungszeichen setzen.", i, len(w), (w, ", ".join(FELDER)))
        if art != "leer":
            aus.append((art, m.group(), i))
        i = m.end()
    return aus


# ---------------------------------------------------------------- Lesen
class _Leser:
    def __init__(self, text: str):
        self.text, self.z, self.i, self.tiefe = text, _zerlege(text), 0, 0

    def art(self):
        return self.z[self.i][0] if self.i < len(self.z) else ""

    def nimm(self):
        self.i += 1
        return self.z[self.i - 1]

    def stelle(self):
        return self.z[self.i][2] if self.i < len(self.z) else len(self.text)

    def oder(self, feld):
        teile = [self.und(feld)]
        while self.art() == "oder":
            self.nimm()
            teile.append(self.und(feld))
        return _fasse("oder", teile)

    def und(self, feld):
        teile = [self.nahe(feld)]
        while self.art() not in ("", "zu", "oder"):
            if self.art() == "und":
                self.nimm()
            teile.append(self.nahe(feld))
        return _fasse("und", teile)

    def nahe(self, feld):
        a = self.eins(feld)
        while self.art() == "nahe":
            _, w, p = self.nimm()
            b = self.eins(feld)
            for x in (a, b):
                if x["art"] not in ("wort", "folge"):
                    raise AbfrageFehler("NAHE verbindet nur einzelne Wörter oder Wortfolgen, zum Beispiel: kündigung NAHE/5 frist", p, len(w))
            if a.get("feld") != b.get("feld"):
                raise AbfrageFehler("NAHE geht nur innerhalb desselben Felds.", p, len(w))
            n = int(w.split("/")[1]) if "/" in w else 10
            if n > 200:
                raise AbfrageFehler("Der Wortabstand darf höchstens 200 sein.", p, len(w))
            a = {"art": "nahe", "n": n, "a": a, "b": b}
            if self.art() == "nahe":
                raise AbfrageFehler("NAHE lässt sich nicht aneinanderhängen. Bitte zwei Bedingungen mit UND verbinden.", self.stelle(), 4)
        return a

    def eins(self, feld):
        art = self.art()
        if art == "nicht":
            _, w, p = self.nimm()
            if not self.art() or self.art() in ("und", "oder", "zu"):
                raise AbfrageFehler("Nach NICHT fehlt, was ausgeschlossen werden soll.", p, len(w))
            return {"art": "nicht", "teil": self.eins(feld)}
        if art == "auf":
            p = self.nimm()[2]
            self.tiefe += 1
            if self.tiefe > 40:
                raise AbfrageFehler("Zu viele verschachtelte Klammern.", p)
            if self.art() == "zu":
                raise AbfrageFehler("Die Klammer ist leer.", p, 2)
            x = self.oder(feld)
            if self.art() != "zu":
                raise AbfrageFehler("Hier wird eine Klammer geöffnet, aber nicht geschlossen.", p)
            self.nimm()
            self.tiefe -= 1
            return x
        if art == "feld":
            _, w, p = self.nimm()
            name = ALIAS[w.lstrip("-").rstrip(":").lower()]
            if self.art() not in ("auf", "folge", "wort", "feld", "nahe", "und", "oder", "nicht"):
                raise AbfrageFehler("Nach „{0}:“ fehlt der Wert.", p, len(w), (name,))
            if self.art() == "feld":
                self.z[self.i] = ("wort", re.compile(r"[^\s()\"]+").match(self.text, self.stelle()).group(), self.stelle())
                ende = self.z[self.i][2] + len(self.z[self.i][1])
                while self.i + 1 < len(self.z) and self.z[self.i + 1][2] < ende:
                    del self.z[self.i + 1]
            x = self.eins(name) if self.art() == "auf" else self.blatt(name)
            return {"art": "nicht", "teil": x} if w[0] == "-" else x
        if art in ("folge", "wort"):
            return self.blatt(feld)
        if art == "zu":
            raise AbfrageFehler("Hier wird eine Klammer geschlossen, die nie geöffnet wurde.", self.stelle())
        if art in ("und", "oder", "nahe"):
            _, w, p = self.nimm()
            raise AbfrageFehler("Vor oder nach {0} fehlt ein Suchwort. Ist das Wort selbst gemeint, bitte in Anführungszeichen setzen.", p, len(w), (w,))
        raise AbfrageFehler("Hier fehlt ein Suchwort.", self.stelle())

    def blatt(self, feld):
        art, w, p = self.nimm()
        if w[0] == "-" and len(w) > 1 and not (feld and FELDER[feld][0] in ("zeit", "geld")):
            self.i -= 1
            self.z[self.i] = (art, w[1:], p + 1)
            return {"art": "nicht", "teil": self.blatt(feld)}
        if art == "folge" and (len(w) < 2 or w[-1] != '"'):
            raise AbfrageFehler("Das schließende Anführungszeichen fehlt.", p, len(w))
        return blatt(feld, w[1:-1] if art == "folge" else w, art == "folge", p)


def _fasse(art, teile):
    if len(teile) == 1:
        return teile[0]
    flach = []
    for t in teile:
        flach += t["teile"] if t["art"] == art else [t]
    return {"art": art, "teile": flach}


def blatt(feld: str | None, w: str, folge: bool = False, p: int = 0) -> dict:
    sorte = FELDER[feld][0] if feld else "text"
    if sorte in ("text", "person"):
        x = _textblatt(w, folge, p)
        return {**x, "feld": feld} if feld else x
    if not w.strip():
        raise AbfrageFehler("Nach „{0}:“ fehlt der Wert.", p, 1, (feld,))
    if sorte in ("hat", "ist", "beleg"):
        z = next((k for k, a in _wahl[sorte].items() if w.lower() == k or w.lower() in a.split()), None)
        if not z:
            raise AbfrageFehler("„{0}“ gibt es nicht. Möglich sind: {1}.", p, len(w), (f"{feld}:{w}", ", ".join(_wahl[sorte])))
        return {"art": "feld", "feld": feld, "wert": z}
    if sorte in ("zeit", "geld", "groesse"):
        v, a, b = "=", w, ""
        if m := re.fullmatch(r"(>=|<=|>|<)(.+)", w):
            v, a = m[1], m[2]
        elif ".." in w:
            v = ".."
            a, b = w.split("..", 1)
        pruefe = {"zeit": zeitraum, "geld": geld, "groesse": groesse}[sorte]
        for t in (a, b):
            if t and pruefe(t) is None:
                bsp = {"zeit": "datum:2024, datum:2024-06, datum:15.06.2024, datum:2024-01..2024-06, datum:heute", "geld": "betrag:1250, betrag:1.250,00, betrag:1000..2000, betrag:>=500usd", "groesse": "groesse:>5mb"}[sorte]
                raise AbfrageFehler("„{0}“ ist hier nicht lesbar. Beispiele: {1}.", p, len(w), (t, bsp))
        if v == ".." and not (a or b):
            raise AbfrageFehler("Der Bereich braucht mindestens einen Anfang oder ein Ende.", p, 2)
        if v == ".." and a and b and (pruefe(a)[0] > pruefe(b)[0]):
            raise AbfrageFehler("Der Anfang des Bereichs liegt nach dem Ende.", p, len(w))
        return {"art": "feld", "feld": feld, "vergleich": v, "wert": a, **({"bis": b} if v == ".." else {})}
    if sorte == "nummer" and not re.search(r"[0-9A-Za-z]", w):
        raise AbfrageFehler("Diese Nummer enthält keine Ziffern oder Buchstaben.", p, len(w))
    if sorte == "id" and not w.isdigit():
        raise AbfrageFehler("Gespräche und Vorgänge werden mit ihrer Nummer angegeben.", p, len(w))
    if sorte == "bezug":
        m = re.fullmatch(r"(?:(\w+)/)?(\d+)", w)
        art = next((k for k, a in BEZUG.items() if m and (m[1] or "alle").lower() in (k, *a.split())), None)
        if not art:
            raise AbfrageFehler("„{0}“ ist hier nicht lesbar. Beispiele: {1}.", p, len(w), (w, "bezug:nummer/12, bezug:datei/12, bezug:antwort/12"))
        w = f"{art}/{m[2]}"
    return {"art": "feld", "feld": feld, "wert": w}


def _textblatt(w, folge, p):
    from .woerter import zerlege
    if folge:
        if not zerlege(w):
            raise AbfrageFehler("In den Anführungszeichen steht kein Wort.", p, len(w) + 2)
        return {"art": "folge", "text": re.sub(r"\s+", " ", w).strip()}
    modus, kern = "normal", w
    if w[0] == "=":
        modus, kern = "genau", w[1:]
    elif w[-1] == "~":
        modus, kern = "tolerant", w[:-1]
    elif w[0] == "*":
        modus, kern = "teil", w.strip("*")
    elif w[-1] == "*":
        modus, kern = "anfang", w[:-1]
    if "*" in kern:
        raise AbfrageFehler("Der Stern geht nur am Anfang oder Ende eines Worts.", p, len(w))
    if not zerlege(kern):
        raise AbfrageFehler("„{0}“ enthält kein Wort und keine Zahl.", p, len(w), (w,))
    if modus == "teil" and len(kern) < 3:
        raise AbfrageFehler("Ein Wortteil braucht mindestens drei Zeichen.", p, len(w))
    if modus == "anfang" and len(kern) < 2:
        raise AbfrageFehler("Ein Wortanfang braucht mindestens zwei Zeichen.", p, len(w))
    return {"art": "wort", "modus": modus, "text": kern}


def lies(text: str) -> dict | None:
    """Text → Baum. Leere Abfrage: None (alles)."""
    text = (text or "").replace("„", '"').replace("“", '"').replace("”", '"').strip()
    if not text:
        return None
    if len(text) > 8000:
        raise AbfrageFehler("Die Abfrage ist zu lang.")
    leser = _Leser(text)
    x = leser.oder(None)
    if leser.art():
        raise AbfrageFehler("Hier wird eine Klammer geschlossen, die nie geöffnet wurde.", leser.stelle())
    return x


# ---------------------------------------------------------------- Schreiben
def schreibe(x: dict | None, _in: str = "") -> str:
    if x is None:
        return ""
    a = x["art"]
    if a in ("und", "oder"):
        t = (" " if a == "und" else " ODER ").join(schreibe(k, a) for k in x["teile"])
        return f"({t})" if _in and (_in == "nicht" or (_in == "und" and a == "oder")) else t
    if a == "nicht":
        return "NICHT " + schreibe(x["teil"], "nicht")
    if a == "nahe":
        return f"{schreibe(x['a'])} NAHE/{x['n']} {schreibe(x['b'])}"
    f = f"{x['feld']}:" if x.get("feld") else ""
    if a == "folge":
        return f'{f}"{x["text"]}"'
    if a == "wort":
        t = x["text"]
        return f + {"normal": t, "genau": "=" + t, "tolerant": t + "~", "anfang": t + "*", "teil": f"*{t}*"}[x["modus"]]
    v = x.get("vergleich", "=")
    if v == "..":
        return f"{f}{x['wert']}..{x['bis']}"
    w = ("" if v == "=" else v) + x["wert"]
    return f + (f'"{w}"' if re.search(r"[\s()]", w) else w)


def pruefe(x) -> dict | None:
    """Ein Baum aus dem Fenster (grafische Suche): nur Bekanntes, gleiche Regeln wie beim Text."""
    if x is None:
        return None
    if not isinstance(x, dict):
        raise AbfrageFehler("Die Abfrage ist unvollständig.")
    a = x.get("art")
    if a in ("und", "oder"):
        t = [pruefe(k) for k in x.get("teile", []) if k]
        return _fasse(a, t) if t else None
    if a == "nicht":
        t = pruefe(x.get("teil"))
        return {"art": "nicht", "teil": t} if t else None
    text = schreibe(x)
    y = lies(text)
    if y is None or y["art"] in ("und", "oder", "nicht") and a not in ("und", "oder", "nicht"):
        raise AbfrageFehler("„{0}“ ist als einzelne Bedingung nicht möglich. Mehrere Wörter bitte als Wortfolge oder einzeln eingeben.", werte=(text,))
    return y


# ---------------------------------------------------------------- Werte
def zeitraum(w: str) -> tuple[str, str] | None:
    """Erster und letzter Tag (ISO)."""
    w = w.strip().lower()
    h = dt.date.today()
    if w in ("heute", "today", "hoy"):
        return h.isoformat(), h.isoformat()
    if w in ("gestern", "yesterday", "ayer"):
        g = (h - dt.timedelta(1)).isoformat()
        return g, g
    if m := re.fullmatch(r"(?:letzte|last|ultimos|últimos)-?(\d{1,4})", w):
        return (h - dt.timedelta(int(m[1]))).isoformat(), h.isoformat()
    try:
        if re.fullmatch(r"\d{4}", w) and 1900 <= int(w) <= 2199:
            return f"{w}-01-01", f"{w}-12-31"
        if m := re.fullmatch(r"(\d{4})-(\d{1,2})|(\d{1,2})\.(\d{4})", w):
            j, mo = (int(m[1]), int(m[2])) if m[1] else (int(m[4]), int(m[3]))
            a = dt.date(j, mo, 1)
            return a.isoformat(), ((a + dt.timedelta(32)).replace(day=1) - dt.timedelta(1)).isoformat()
        if m := re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", w):
            d = dt.date(int(m[1]), int(m[2]), int(m[3])).isoformat()
            return d, d
        if m := re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", w):
            d = dt.date(int(m[3]), int(m[2]), int(m[1])).isoformat()
            return d, d
    except ValueError:
        pass
    return None


def geld(w: str) -> tuple[int, str] | None:
    from .erkennung import WAEHRUNG, cent
    m = re.fullmatch(r"(\d[\d.,']*)\s*(€|eur|euro|usd|\$|gbp|£|chf)?", w.strip().lower())
    c = cent(m[1]) if m else None
    return None if c is None else (c, WAEHRUNG.get(m[2] or "", ""))


def groesse(w: str) -> tuple[int] | None:
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*(b|kb|mb|gb)?", w.strip().lower())
    return (int(float(m[1].replace(",", ".")) * {"b": 1, "kb": 1024, "mb": 2**20, "gb": 2**30}[m[2] or "b"]),) if m else None
