"""Aus den Bytes einer E-Mail die Angaben, die der Bestand braucht. Kein Netz, keine Datenbank.

Jede Nachricht ist fremder Inhalt: Nichts darin wird ausgeführt, Fehlerhaftes wird vermerkt statt verworfen.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import re
import unicodedata
from email import message_from_bytes, policy
from email.header import decode_header
from email.message import Message
from email.utils import getaddresses, parsedate_to_datetime
from html.parser import HTMLParser

MAX_TEXT = 2_000_000          # Zeichen je Nachricht im Verzeichnis; das Original bleibt vollständig
MAX_TEILE = 500
# Verwaltungszeilen von Thunderbird. Sie ändern sich beim Lesen und gehören nicht zur Nachricht.
VERWALTUNG = re.compile(rb"^(X-Mozilla-Status2?|X-Mozilla-Keys|X-Account-Key|X-UIDL|X-Gmail-Labels|X-GM-THRID):[^\r\n]*(?:\r?\n[ \t][^\r\n]*)*\r?\n", re.I | re.M)
BETREFF_VORSATZ = re.compile(r"^\s*(?:(?:re|aw|antw|antwort|fwd?|wg|wtr|rv|res|tr|sv|vs)(?:\s*\[\d+\]|\s*\(\d+\))?\s*:\s*|\[[^\]]{1,40}\]\s*)+", re.I)


# ---------------------------------------------------------------- Kopfzeilen
def _dekodiere(roh, zeichensatz: str | None) -> str:
    if isinstance(roh, str):
        roh = roh.encode("utf-8", "surrogateescape")
    if (zeichensatz or "").lower() in ("iso-8859-1", "latin-1", "us-ascii", "latin1"):
        zeichensatz = "cp1252" if not _ist_utf8(roh) or zeichensatz.lower() != "us-ascii" else "utf-8"
    for z in (zeichensatz, "utf-8", "cp1252"):
        if z:
            try:
                return roh.decode(z)
            except (LookupError, UnicodeDecodeError, ValueError):
                continue
    return roh.decode("latin-1")


def _ist_utf8(roh: bytes) -> bool:
    try:
        roh.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def _roh(m: Message, name: str) -> list[str]:
    """Kopfzeilen, wie sie dastehen. m.get() ersetzt unkodierte Umlaute durch Fragezeichen."""
    return [w for k, w in m.raw_items() if k.lower() == name.lower()]


def kopf(m: Message, name: str) -> str:
    wert = _roh(m, name)
    return kopftext(wert[0]) if wert else ""


def kopftext(wert) -> str:
    wert = str(wert) if not isinstance(wert, str) else wert
    wert = re.sub(r"[\r\n]+[ \t]*", " ", wert)
    if "=?" in wert:
        try:
            # Direkt benachbarte kodierte Stücke gehören zusammen, auch wenn ein Umlaut dazwischen zerschnitten wurde.
            teile: list[tuple[bytes, str | None]] = []
            for t, z in decode_header(wert):
                b = t if isinstance(t, bytes) else t.encode("utf-8", "surrogateescape")
                if teile and z and teile[-1][1] == z:
                    teile[-1] = (teile[-1][0] + b, z)
                else:
                    teile.append((b, z))
            wert = "".join(_dekodiere(b, z) for b, z in teile)
        except Exception:
            pass
    elif any(0xDC80 <= ord(c) <= 0xDCFF for c in wert):
        wert = _dekodiere(wert, None)
    return sauber(wert).strip()


def sauber(t: str) -> str:
    """Einheitliche Umlaute, keine Steuerzeichen, keine unsichtbaren Zeichen, mit denen sich Text tarnen lässt."""
    t = unicodedata.normalize("NFC", t.replace("\r\n", "\n").replace("\r", "\n"))
    t = re.sub(r"[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff\ufffe]", "", t).replace("\xa0", " ")
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f\ud800-\udfff]", " ", t)


def adressen(m: Message, name: str) -> list[tuple[str, str]]:
    aus = []
    roh = [re.sub(r"[\r\n]+[ \t]*", " ", w if "=?" in w or w.isascii() else _dekodiere(w, None)) for w in _roh(m, name)]
    try:
        paare = getaddresses(roh, strict=False)
    except TypeError:
        paare = getaddresses(roh)
    for n, a in paare:
        a = kopftext(a).strip().strip("<>'\"").lower()
        n = kopftext(n).strip().strip("'\"").strip()
        if a or n:
            aus.append((n if n.lower() != a else "", a if "@" in a else ""))
    return aus[:2000]


def _zeit(wert: str) -> tuple[str, str]:
    """(UTC im ISO-Format, ursprüngliche Zone). Ohne Zone bleibt die Zone leer: Die Uhrzeit ist dann ungenau."""
    if not wert:
        return "", ""
    try:
        d = parsedate_to_datetime(re.sub(r"\s+", " ", str(wert)).strip())
        if not 1970 <= d.year <= 2100:
            return "", ""
        zone = "" if d.tzinfo is None else d.strftime("%z")
        d = d.replace(tzinfo=dt.timezone.utc) if d.tzinfo is None else d.astimezone(dt.timezone.utc)
        return d.strftime("%Y-%m-%dT%H:%M:%SZ"), zone
    except (ValueError, TypeError, OverflowError, IndexError):
        return "", ""


def kennungen(wert: str) -> list[str]:
    return list(dict.fromkeys(k.strip().lower() for k in re.findall(r"<([^<>\s]{1,900})>", wert or "")))[:200]


def thema(betreff: str) -> str:
    return re.sub(r"\s+", " ", BETREFF_VORSATZ.sub("", betreff)).strip().lower()


# ---------------------------------------------------------------- HTML zu Text
class _Text(HTMLParser):
    BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "ul", "ol", "pre", "hr", "section", "article", "header", "footer", "dt", "dd"}
    STUMM = {"script", "style", "head", "title", "template", "noscript", "object", "svg"}
    LEER = {"br", "hr", "img", "meta", "link", "input", "area", "base", "col", "embed", "source", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.aus: list[str] = []
        self.stumm = 0
        self.stapel: list[tuple[str, bool, bool]] = []
        self.zitat = 0
        self.links: list[tuple[str, str]] = []
        self.link = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        stil = re.sub(r"\s", "", (a.get("style") or "").lower())
        verborgen = "display:none" in stil or "visibility:hidden" in stil or "font-size:0" in stil.split(";") or "hidden" in a
        stumm = tag in self.STUMM or verborgen
        zitat = tag == "blockquote" or "gmail_quote" in (a.get("class") or "")
        if tag in self.BLOCK:
            self.aus.append("\n")
        if tag in ("td", "th"):
            self.aus.append(" \t")
        if tag == "li" and not self.stumm:
            self.aus.append("- ")
        if tag in self.LEER:
            return
        if zitat and not self.stumm:
            self.aus.append("\x01")
            self.zitat += 1
        self.stumm += stumm
        self.stapel.append((tag, stumm, zitat))
        if tag == "a" and a.get("href") and not self.stumm:
            self.link = [a["href"], len(self.aus)]
        if len(self.stapel) > 5000:
            raise ValueError("zu tief verschachtelt")

    def handle_startendtag(self, tag, attrs):
        if tag in self.BLOCK:
            self.aus.append("\n")

    def handle_endtag(self, tag):
        if tag == "a" and self.link:
            self.links.append((self.link[0], re.sub(r"\s+", " ", "".join(self.aus[self.link[1]:])).strip()[:200]))
            self.link = None
        if not any(t == tag for t, _, _ in self.stapel[-60:]):
            return
        while self.stapel:
            t, stumm, zitat = self.stapel.pop()
            self.stumm -= stumm
            if zitat and not self.stumm:
                self.aus.append("\x02")
            if t in self.BLOCK:
                self.aus.append("\n")
            if t == tag:
                break

    def handle_data(self, d):
        if not self.stumm:
            self.aus.append(re.sub(r"[\x01\x02]", "", re.sub(r"\s+", " ", d)))


def html_zu_text(quelle: str) -> tuple[str, list[tuple[str, str]]]:
    """Lesbarer Text; Zitatblöcke werden wie in Textmails mit „> “ gekennzeichnet. Unsichtbares bleibt draußen."""
    p = _Text()
    try:
        p.feed(quelle[:6_000_000])
        p.close()
    except Exception:
        if not p.aus:
            return sauber(html.unescape(re.sub(r"<[^>]*>", " ", quelle[:MAX_TEXT]))), []
    tiefe, zeilen = 0, []
    for zeile in "".join(p.aus).split("\n"):
        for stueck in re.split(r"([\x01\x02])", zeile):
            if stueck == "\x01":
                tiefe += 1
            elif stueck == "\x02":
                tiefe = max(0, tiefe - 1)
            else:
                t = re.sub(r"[ \t]+", " ", stueck).strip()
                zeilen.append(("> " * min(tiefe, 5) + t) if t else "")
    return re.sub(r"\n{3,}", "\n\n", sauber("\n".join(zeilen))).strip(), p.links


# ---------------------------------------------------------------- eigener Text, Zitat, Signatur
_ZITATKOPF = re.compile(
    r"^(?:-{2,}\s*(?:urspr(?:ü|ue)ngliche (?:nachricht|mail|e-mail)|original[- ]?(?:message|nachricht)|mensaje original|weitergeleitete nachricht|forwarded message|mensaje reenviado)\s*-{2,}"
    r"|_{20,}|anfang der weitergeleiteten nachricht:|begin forwarded message:)\s*$", re.I)
_SCHRIEB = re.compile(r"(?:\bschrieb\b|\bwrote\b|\bescribió\b|\bhat .{0,80}geschrieben\b)[^\n]{0,120}:?\s*$", re.I)
_SCHRIEB_ANFANG = re.compile(r"^(?:am|on|el|le|von|\d{1,2}[./]|\d{4}-|<?[\w.+-]+@|\"?[A-ZÄÖÜ][\w.-]+)", re.I)
_BLOCK_VON = re.compile(r"^\*?(?:von|from|de|absender)\s*:\*?\s*\S", re.I)
_BLOCK_REST = re.compile(r"^\*?(?:gesendet|sent|datum|date|enviado|fecha|an|to|para|betreff|subject|asunto|cc)\s*:", re.I)
_GRUSS = re.compile(r"^\s*(?:mit (?:den )?(?:freundlichen|besten|herzlichen) gr(?:ü|ue)(?:ß|ss)en|(?:viele|beste|liebe|herzliche|freundliche|sch(?:ö|oe)ne) gr(?:ü|ue)(?:ß|ss)e|mfg|vg|lg|(?:best|kind|warm) regards|regards|sincerely|yours (?:sincerely|faithfully)|saludos(?: cordiales)?|un saludo|atentamente)\b[^\n]{0,40}$", re.I)


def zerlege(text: str) -> list[tuple[str, str]]:
    """Teilt in Abschnitte („eigen“, „zitat“, „signatur“) in der Reihenfolge des Textes. Zusammengesetzt ergibt sich genau der Text."""
    zeilen = text.split("\n")
    art = ["eigen"] * len(zeilen)
    i, rest_zitat, sig = 0, False, False
    while i < len(zeilen):
        z = zeilen[i].strip()
        if rest_zitat:
            art[i] = "zitat"
        elif zeilen[i].lstrip().startswith(">"):
            art[i] = "zitat"
            sig = False
        elif _ZITATKOPF.match(z) or (_BLOCK_VON.match(z) and sum(bool(_BLOCK_REST.match(x.strip())) for x in zeilen[i + 1:i + 7]) >= 2):
            rest_zitat = True        # Outlook setzt keine Zitatzeichen: ab hier ist alles alt
            art[i] = "zitat"
        elif z and len(z) < 300 and (_SCHRIEB.search(z) or (i + 1 < len(zeilen) and _SCHRIEB.search(zeilen[i + 1].strip()) and len(z) + len(zeilen[i + 1]) < 300)) and _SCHRIEB_ANFANG.match(z):
            # „Am … schrieb …:“ gilt nur, wenn danach wirklich ein Zitat kommt.
            ende = i if _SCHRIEB.search(z) else i + 1
            folgt = next((x for x in zeilen[ende + 1:ende + 5] if x.strip()), "")
            if folgt.lstrip().startswith(">"):
                for k in range(i, ende + 1):
                    art[k] = "zitat"
                i, sig = ende, False
            elif sig:
                art[i] = "signatur"
        elif zeilen[i].rstrip() == "--" or zeilen[i] == "-- ":
            sig = True
            art[i] = "signatur"
        elif sig:
            art[i] = "signatur"
        i += 1
    # Ohne „-- “: Grußformel mit höchstens 14 kurzen Zeilen bis zum Zitat oder Ende.
    if "signatur" not in art:
        grenze = next((k for k, a in enumerate(art) if a == "zitat"), len(zeilen))
        for k in range(grenze - 1, max(-1, grenze - 18), -1):
            if art[k] == "eigen" and _GRUSS.match(zeilen[k]):
                folge = [x for x in zeilen[k + 1:grenze] if x.strip()]
                if len(folge) <= 14 and all(len(x) < 110 and not x.rstrip().endswith("?") for x in folge):
                    for n in range(k, grenze):
                        art[n] = "signatur"
                break
    aus: list[list] = []
    for a, z in zip(art, zeilen):
        if aus and (aus[-1][0] == a or (not z.strip())):
            aus[-1][1].append(z)
        else:
            aus.append([a, [z]])
    return [(a, "\n".join(zz)) for a, zz in aus]


# ---------------------------------------------------------------- Nachricht
def verwaltung_trennen(roh: bytes) -> tuple[bytes, bytes]:
    """(Nachricht ohne Verwaltungszeilen, Verwaltungszeilen). Nur im Kopf, der Rumpf bleibt unberührt."""
    m = re.search(rb"\r?\n\r?\n", roh)
    ende = m.end() if m else len(roh)
    k = roh[:ende]
    if not VERWALTUNG.search(k):
        return roh, b""
    return VERWALTUNG.sub(b"", k) + roh[ende:], b"".join(x.group(0) for x in VERWALTUNG.finditer(k))


def zustand(zusatz: bytes) -> dict:
    """Lesestatus, Markierung, gelöscht und Labels aus den Verwaltungszeilen. None heißt: steht nirgends."""
    aus = {"gelesen": None, "markiert": None, "geloescht": False, "labels": []}
    m = message_from_bytes(zusatz + b"\n") if zusatz else None
    if m is None:
        return aus
    if (s := str(m.get("X-Mozilla-Status") or "").strip()) and re.fullmatch(r"[0-9a-fA-F]{1,8}", s):
        n = int(s, 16)
        aus.update(gelesen=bool(n & 1), markiert=bool(n & 4), geloescht=bool(n & 8))
    if g := kopf(m, "X-Gmail-Labels"):
        aus["labels"] += [x.strip().strip('"') for x in re.findall(r'"[^"]*"|[^,]+', g) if x.strip()]
        klein = {x.lower() for x in aus["labels"]}
        if aus["gelesen"] is None:
            aus["gelesen"] = not klein & {"ungelesen", "unread", "no leído", "no leídos"}
        if aus["markiert"] is None:
            aus["markiert"] = bool(klein & {"markiert", "starred", "destacado", "destacados"})
    if g := kopf(m, "X-Mozilla-Keys"):
        aus["labels"] += [{"$label1": "Wichtig", "$label2": "Dienstlich", "$label3": "Persönlich", "$label4": "Zu erledigen", "$label5": "Später"}.get(x, x)
                          for x in g.split() if x.lower() not in ("nonjunk", "junk", "$forwarded", "$mdnsent")]
    return aus


def _rumpf(teil: Message) -> str:
    try:
        roh = teil.get_payload(decode=True) or b""
    except Exception:
        roh = str(teil.get_payload()).encode("utf-8", "replace")
    try:
        z = teil.get_content_charset()
    except Exception:
        z = None
    return _dekodiere(roh, z)


def teile(m: Message):
    """Alle Blätter des Nachrichtenbaums; angehängte Nachrichten (message/rfc822) bleiben ein Anhang."""
    offen, n = [m], 0
    while offen:
        t = offen.pop(0)
        n += 1
        if n > MAX_TEILE:
            return
        if t.get_content_type() == "message/rfc822" and t is not m:
            yield t
        elif t.is_multipart():
            offen = [x for x in t.get_payload() if isinstance(x, Message)] + offen
        else:
            yield t


def anhangbytes(teil: Message) -> bytes:
    if teil.get_content_type() == "message/rfc822":
        p = teil.get_payload()
        return p[0].as_bytes(policy=policy.compat32) if isinstance(p, list) and p else b""
    try:
        return teil.get_payload(decode=True) or b""
    except Exception:
        return b""


def _dateiname(teil: Message, nr: int) -> str:
    try:
        n = teil.get_filename() or ""
    except Exception:
        n = ""
    n = kopftext(n).replace("\\", "/").split("/")[-1].strip(". ")
    if not n and teil.get_content_type() == "message/rfc822":
        p = teil.get_payload()
        n = (kopf(p[0], "Subject") if isinstance(p, list) and p else "")[:80].replace("/", "-") or "Nachricht"
        n += ".eml"
    return re.sub(r'[<>:"|?*\n\t]', "_", n)[:200] or f"Anhang {nr}"


def lies(roh: bytes) -> dict:
    """Liest eine Nachricht. Wirft nur, wenn überhaupt kein Kopf zu erkennen ist."""
    m = message_from_bytes(roh)
    if not any(m.get(k) for k in ("From", "Date", "Subject", "Message-ID", "To", "Received", "Sender")):
        raise ValueError("keine Kopfzeilen einer E-Mail gefunden")
    maengel = []
    betreff = kopf(m, "Subject")
    von = (adressen(m, "From") or adressen(m, "Sender") or [("", "")])[0]
    gesendet, zone = _zeit(m.get("Date"))
    empfangen = next((z for r in m.get_all("Received", [])[:1] if (z := _zeit(str(r).rsplit(";", 1)[-1])[0])), "")
    if not gesendet:
        maengel.append("datum")
    elif not zone:
        maengel.append("zone")
    if not von[1]:
        maengel.append("absender")
    mid = (kennungen(str(m.get("Message-ID") or "")) or [str(m.get("Message-ID") or "").strip().lower()[:900]])[0]
    if not mid:
        maengel.append("kennung")

    klar, htm, anhaenge = [], [], []
    ersatz = 0
    for nr, t in enumerate(teile(m)):
        typ = t.get_content_type()
        lage = str(t.get("Content-Disposition") or "").strip().lower()
        if typ in ("text/plain", "text/html") and not lage.startswith("attachment") and not t.get_filename():
            r = _rumpf(t)
            ersatz += r.count("\ufffd")
            (klar if typ == "text/plain" else htm).append(r)
            continue
        if typ == "application/pgp-encrypted" or (typ in ("application/pkcs7-mime", "application/x-pkcs7-mime") and "signed" not in str(t.get("Content-Type")).lower()):
            maengel.append("verschluesselt")
        daten = anhangbytes(t)
        name = _dateiname(t, len(anhaenge) + 1)
        endung = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if not daten and typ == "text/plain":
            continue
        anhaenge.append({"nr": nr, "name": name, "typ": typ, "endung": endung[:12], "groesse": len(daten), "sha": hashlib.sha256(daten).hexdigest(),
                         "eingebettet": int(bool(t.get("Content-ID")) and not lage.startswith("attachment") and typ.startswith("image/"))})
    if m.get("X-MailTrace-Umgewandelt"):
        maengel.append("umgewandelt")
    if ersatz:
        maengel.append("zeichen")
    if m.defects or any(t.defects for t in m.walk()):
        maengel.append("aufbau")
    text = "\n\n".join(sauber(k).strip("\n") for k in klar).strip()
    links = []
    if htm:
        aus_html, links = html_zu_text("\n".join(htm))
        # Manche Absender schreiben in den Textteil nur „Bitte HTML anzeigen“.
        if len(text) < 40 or len(text) * 5 < len(aus_html):
            text = aus_html if not text else aus_html if len(aus_html) > len(text) else text
    if len(text) > MAX_TEXT:
        text = text[:MAX_TEXT]
        maengel.append("gekuerzt")
    abschnitte = zerlege(text) if text else []

    def nur(a):
        return "\n".join(t for x, t in abschnitte if x == a)
    eigen = nur("eigen")
    empf = [(rolle, n, a) for rolle, k in (("an", "To"), ("cc", "Cc"), ("bcc", "Bcc"), ("antwort", "Reply-To")) for n, a in adressen(m, k)]
    finger = hashlib.sha256("\x1f".join([mid, gesendet, von[1], betreff, re.sub(r"\s+", " ", text).strip(), *sorted(a["sha"] for a in anhaenge)]).encode("utf-8", "replace")).hexdigest()
    return {
        "abdruck": finger, "mid": mid, "antwort_auf": (kennungen(str(m.get("In-Reply-To") or "")) or [""])[0], "bezuege": kennungen(str(m.get("References") or "")),
        "betreff": betreff, "thema": thema(betreff), "von_name": von[0], "von": von[1], "domain": von[1].rsplit("@", 1)[-1] if von[1] else "", "gesendet": gesendet, "zone": zone,
        "empfangen": empfangen, "groesse": len(roh), "empfaenger": empf, "eigen": eigen, "zitat": nur("zitat"), "signatur": nur("signatur"), "abschnitte": abschnitte,
        "anhaenge": anhaenge, "links": links, "maengel": list(dict.fromkeys(maengel)), "liste": int(bool(m.get("List-Unsubscribe") or m.get("List-Id") or str(m.get("Precedence") or "").lower() in ("bulk", "list"))),
        "frage": int(hat_frage(eigen)), "vorschau": re.sub(r"\s+", " ", eigen or text).strip()[:220],
    }


def hat_frage(text: str) -> bool:
    """Ein Satz mit Fragezeichen, der keine Internetadresse ist."""
    return bool(re.search(r"[\w)\"“”']\s?\?(?=\s|$|[\"“”)])", re.sub(r"https?://\S+", " ", text or "")))
