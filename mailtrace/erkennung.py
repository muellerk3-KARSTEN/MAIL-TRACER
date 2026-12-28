"""Findet Nummern, Beträge, Daten und Fristen im Text, jeweils mit genauer Stelle. Nur Regeln, keine KI.

Prüfziffer der IBAN aus familienarchiv-tool über MEIN-AKTENSCHRANK, motoren/archivwerkzeug/pruefziffern.py, Commit 0fbd678.
"""
from __future__ import annotations

import datetime as dt
import re

# Erhöhen, wenn sich Regeln ändern: Bestände werten ihre Texte dann einmal neu aus.
REGELN = 2
IBAN_LAENGE = {"DE": 22, "AT": 20, "CH": 21, "LI": 21, "LU": 20, "NL": 18, "FR": 27, "IT": 27, "ES": 24, "BE": 16, "DK": 18, "PL": 28}


def iban_gueltig(iban: str) -> bool:
    iban = re.sub(r"\s", "", iban).upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", iban) or (iban[:2] in IBAN_LAENGE and len(iban) != IBAN_LAENGE[iban[:2]]):
        return False
    return int("".join(str(int(c, 36)) if c.isalpha() else c for c in iban[4:] + iban[:4])) % 97 == 1


# Schlüsselwort → Art der Nummer. Die Art ist Teil des Fundes, damit Kunden- und Rechnungsnummer nicht verschmelzen.
_ARTEN = [
    ("rechnung", r"rechnungs?|invoice|factura"), ("vertrag", r"vertrags?|contract|contrato"), ("kunde", r"kunden|customer|client|cliente"),
    ("auftrag", r"auftrags?|bestell(?:ungs?)?|order|pedido"), ("ticket", r"ticket|incident|case|fall|st(?:ö|oe)rungs?"),
    ("vorgang", r"vorgangs?|gesch(?:ä|ae)fts?|aktenzeichen|az\.?|(?:unser|ihr) zeichen|reference|referenz|ref\.?|referencia|expediente"),
    ("versicherung", r"versicherungs?(?:schein)?|policen?|schaden|policy|p(?:ó|o)liza"), ("angebot", r"angebots?|quote|quotation|oferta"), ("mitglied", r"mitglieds?|member(?:ship)?"),
]
_NR = r"(?:[\s-]?(?:nummern?|nr\.?|no\.?|number|n(?:ú|u)mero|n[º°]|id|#))"
_WERT = r"(?P<wert>(?=[\w./-]*\d)[A-Za-z0-9](?:[\w]|[./-](?=[A-Za-z0-9])){2,34})"
REFERENZ = [(a, re.compile(rf"\b(?:{w})(?P<nr>{_NR})?\s*[:#]?\s*(?:lautet\s+|ist\s+|is\s+|vom\s+)?{_WERT}", re.I)) for a, w in _ARTEN]
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,3})?\b")
_ZAHL = r"(?P<{0}>\d{{1,3}}(?:[.,' ]\d{{3}})+(?:[.,]\d{{2}})?|\d{{1,9}}(?:[.,]\d{{2}})?)(?!\d)(?:,-+)?"
_W = r"€|EUR(?:O)?\b|euros?\b|\$|USD\b|US\$|£|GBP\b|CHF\b|Fr\.(?=\s?\d)"
BETRAG = re.compile(rf"(?:(?P<w1>{_W})\s?{_ZAHL.format('a')}|(?<![\d.,]){_ZAHL.format('b')}\s?(?P<w2>{_W}))", re.I)
WAEHRUNG = {"€": "EUR", "eur": "EUR", "euro": "EUR", "euros": "EUR", "$": "USD", "usd": "USD", "us$": "USD", "£": "GBP", "gbp": "GBP", "chf": "CHF", "fr.": "CHF"}
MONATE = {m: i for i, ms in enumerate(["januar jan jänner january enero", "februar feb february febrero", "märz mär maerz march mar marzo", "april apr abril", "mai may mayo", "juni jun june junio",
                                       "juli jul july julio", "august aug agosto", "september sep sept septiembre", "oktober okt october oct octubre", "november nov noviembre", "dezember dez december dec diciembre"], 1) for m in ms.split()}
_M = "|".join(sorted(MONATE, key=len, reverse=True))
DATUM = re.compile(rf"\b(?:(?P<iso>\d{{4}}-\d{{2}}-\d{{2}})|(?P<t>\d{{1,2}})\.\s?(?P<m>\d{{1,2}})\.(?:\s?(?P<j>\d{{4}}|\d{{2}})(?!\d))?|(?P<t2>\d{{1,2}})(?:\.|st|nd|rd|th)?\s?(?:de\s)?(?P<mn>{_M})\b\.?,?(?:\s(?:de(?:l)?\s)?(?P<j2>\d{{4}}))?"
                   rf"|(?P<mn3>{_M})\s(?P<t3>\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s(?P<j3>\d{{4}}))?)", re.I)
FRIST_DAVOR = re.compile(r"(?:\bbis(?:\s+(?:zum|sp(?:ä|ae)testens|einschlie(?:ß|ss)lich))*(?:\s+(?:montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag),?)?(?:,?\s+den)?|\bsp(?:ä|ae)testens(?:\s+(?:am|bis|zum))*|\bfrist\w*(?:\s+(?:bis|zum|am|ist|endet|l(?:ä|ae)uft|ab)|:)*"
                         r"|\bf(?:ä|ae)llig(?:\s+(?:am|zum|bis))*:?|\bdeadline(?:\s+(?:is|on|of)|:)*|\bdue(?:\s+(?:on|by|date))*:?|\bno later than|\bby|\bhasta(?:\s+el)?|\bantes del|\ba m(?:á|a)s tardar(?:\s+el)?)\s*(?:the\s+)?$", re.I)


def cent(zahl: str) -> int | None:
    z = re.sub(r"[' ]", "", zahl)
    m = re.fullmatch(r"(.*?)[.,](\d{2})", z)
    ganz, rest = (m.group(1), m.group(2)) if m else (z, "00")
    ganz = re.sub(r"[.,]", "", ganz)
    return int(ganz) * 100 + int(rest) if ganz.isdigit() else None


def kompakt(nummer: str) -> str:
    return re.sub(r"[^0-9A-Z]", "", nummer.upper())


# Bezeichnungen, die wie eine Nummer aussehen, auch ohne „Nr.“ davor: SC-440917, WV-88/2031, MP3307, 55120778.
_KENN = re.compile(r"(?<![\w@./+=&#%-])(?=[\w./-]*\d)[A-Za-zÄÖÜ]{0,8}[0-9][\w]*(?:[-/.][A-Za-z0-9]+)*(?![\w@])|(?<![\w@./+=&#%-])[A-Za-zÄÖÜ]{1,8}(?:[-/][A-Za-z0-9]+)+(?![\w@])")
_KEINE = re.compile(r"(?:iso|din|en|utf|rfc|covid|img|dsc|http|sha|md|ipv|usb|a|b|h|q|win|mp|co|vol|top|kw|str|nr|page|seite|s|p|x)[-/. ]?\d{1,5}(?:-\d{1,5})?|\d+(?:[.,]\d+)?(?:x\d+|kg|g|mm|cm|km|m|m2|qm|kwh|kw|w|v|a|gb|mb|kb|tb|px|dpi|uhr|h|min|am|pm|st|nd|rd|th|er|eur|usd|°c|c|%)|\d{1,2}[./-]\d{1,2}[./-](?:\d{2}|\d{4})|\d{4}-\d{2}-\d{2}(?:t.*)?|\d{4}[-/]\d{2,4}|\d{1,2}[-:.]\d{2}|[0-9a-f]{16,}|[a-z]+-[a-z]+|(?:img|dsc|scan|screenshot)[-_ ]?\d.*", re.I)
_ADRESSEN = re.compile(r"\b(?:https?://|www\.)\S+|\S+@\S+|\b(?:tel|fon|phone|fax|mobil|telefon|móvil)\w*\W{0,4}[+\d][\d /().-]{5,}|(?<!\w)(?:\+|00)\d[\d /().-]{6,}|\b0\d{2,5}[ /-]\d[\d -]{3,}", re.I)


def kennzeichen(text: str, belegt: list[tuple[int, int]]) -> list[dict]:
    """Mögliche Kennzeichen ohne Schlüsselwort. Ob eines etwas verbindet, entscheidet erst der Vergleich im Bestand."""
    klar = _ADRESSEN.sub(lambda m: " " * len(m[0]), text)
    aus, gesehen = [], set()
    for m in _KENN.finditer(klar):
        w = m[0].rstrip(".-/")
        n = kompakt(w)
        ziffern = sum(c.isdigit() for c in n)
        if n in gesehen or not 5 <= len(n) <= 30 or ziffern < 3 or (ziffern == len(n) and ziffern < 6) or _KEINE.fullmatch(w) or any(v < m.start() + len(w) and m.start() < b for v, b in belegt):
            continue
        gesehen.add(n)
        aus.append({"art": "kennzeichen", "wert": w, "norm": n, "zahl": None, "waehrung": "", "von": m.start(), "bis": m.start() + len(w), "methode": "Aufbau", "sicher": 0})
        if len(aus) >= 200:
            break
    return aus


def _tag(m: re.Match, bezug: dt.date | None) -> tuple[dt.date, bool] | None:
    g = m.groupdict()
    try:
        if g["iso"]:
            return dt.date.fromisoformat(g["iso"]), True
        t = int(g["t"] or g["t2"] or g["t3"])
        mo = int(g["m"]) if g["m"] else MONATE[(g["mn"] or g["mn3"]).lower()]
        j = g["j"] or g["j2"] or g["j3"]
        if j:
            j = int(j)
            return dt.date(j + (2000 if j < 70 else 1900) if j < 100 else j, mo, t), True
        if not bezug:
            return None
        d = dt.date(bezug.year, mo, t)       # ohne Jahr: das nächste solche Datum nach dem Versand, als unsicher vermerkt
        return (dt.date(bezug.year + 1, mo, t) if (bezug - d).days > 60 else d), False
    except (ValueError, KeyError):
        return None


def finde(text: str, bezug: str = "") -> list[dict]:
    """bezug: Versanddatum (ISO) für Daten ohne Jahr. Ergebnis mit art, wert, norm, zahl, waehrung, von, bis, methode, sicher."""
    aus, belegt = [], []
    if not text or not re.search(r"\d", text):
        return aus
    text = text[:1_500_000]

    def dazu(art, von, bis, norm, methode, sicher=1, zahl=None, waehrung=""):
        aus.append({"art": art, "wert": text[von:bis], "norm": norm, "zahl": zahl, "waehrung": waehrung, "von": von, "bis": bis, "methode": methode, "sicher": int(sicher)})
        belegt.append((von, bis))

    def frei(von, bis):
        return not any(v < bis and von < b for v, b in belegt)

    for m in IBAN.finditer(text):
        roh = re.sub(r"\s", "", m.group())
        n = IBAN_LAENGE.get(roh[:2])
        if n and len(roh) >= n and iban_gueltig(roh[:n]):
            ende = m.start()
            zaehl = 0
            while zaehl < n:
                zaehl += not text[ende].isspace()
                ende += 1
            dazu("iban", m.start(), ende, roh[:n], "Prüfziffer")
    for art, muster in REFERENZ:
        for m in muster.finditer(text):
            v, b = m.span("wert")
            w = m.group("wert")
            ziffern = sum(c.isdigit() for c in w)
            # Ohne „Nr.“ muss der Wert selbst nach Nummer aussehen; ein Datum oder eine Jahreszahl ist keine.
            if not frei(v, b) or ziffern < 3 or DATUM.fullmatch(w) or re.fullmatch(r"\d{1,2}\.\d{1,2}\.?(\d{2,4})?|\d{1,3}(?:[.,]\d{3})*[.,]\d{2}|\d{4}-\d{2}-\d{2}", w):
                continue
            if not m.group("nr") and (ziffern < 4 or re.fullmatch(r"(19|20)\d\d", w)):
                continue
            dazu("referenz:" + art, v, b, kompakt(w), "Schlüsselwort", bool(m.group("nr")))
    for m in BETRAG.finditer(text):
        z = m.group("a") or m.group("b")
        c = cent(z)
        w = (m.group("w1") or m.group("w2")).lower()
        if c is not None and frei(*m.span()):
            w = WAEHRUNG.get(w, w.upper())
            dazu("betrag", m.start(), m.end(), f"{c / 100:.2f} {w}", "Währung", 1, c, w)
    b0 = None
    if bezug:
        try:
            b0 = dt.date.fromisoformat(bezug[:10])
        except ValueError:
            pass
    for m in DATUM.finditer(text):
        if not frei(*m.span()):
            continue
        d = _tag(m, b0)
        if not d or not 1950 <= d[0].year <= 2100:
            continue
        frist = FRIST_DAVOR.search(text[max(0, m.start() - 70):m.start()])
        # „von 1.3. bis 5.3.“ ist ein Zeitraum, keine Frist.
        if frist and frist.group().lower().startswith("bis") and re.search(r"\d{1,2}\.\d{0,4}\.?\s*$", text[max(0, m.start() - 70):m.start()][:frist.start()]):
            frist = None
        dazu("frist" if frist else "datum", m.start(), m.end(), d[0].isoformat(), "Fristwort" if frist else "Schreibweise", d[1], int(d[0].strftime("%Y%m%d")))
    aus = aus[:3000]
    return aus + kennzeichen(text, [(f["von"], f["bis"]) for f in aus])
