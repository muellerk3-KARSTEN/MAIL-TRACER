"""Outlook-Dateien: MSG (eine Nachricht) und PST/OST (ganzes Postfach). In Erprobung.

Gelesen wird in einem eigenen Prozess mit Zeitgrenze, denn libpff bezeichnet sich selbst als Alpha-Fassung.
Outlook speichert keine Mail im üblichen Format, sondern ihre Bestandteile. MailTrace setzt daraus eine
gewöhnliche Mail zusammen und vermerkt das. Das Original bleibt allein die Outlook-Datei.

Bausteine: libpff (LGPL) für PST/OST, olefile (BSD) für den Behälter der MSG-Datei. Die Bedeutung der Felder
folgt den veröffentlichten Beschreibungen MS-OXPROPS, MS-OXMSG und MS-OXRTFCP von Microsoft.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import threading
from email import message_from_bytes
from email.header import Header
from email.utils import format_datetime, formataddr
from pathlib import Path

ENDUNGEN = ("pst", "ost", "msg")
ZEIT = 120
MAILKLASSEN = re.compile(r"ipm\.note|report\.|ipm\.schedule\.meeting|ipm\.post|ipm\.outlook\.recall", re.I)
_BEHALTEN = re.compile(r"(?!content-|mime-version)[!-9;-~]+", re.I)


def _wert(typ: int, d: bytes | None, cp: str = "cp1252"):
    if d is None:
        return None
    if typ == 0x1F:
        return d.decode("utf-16-le", "replace").rstrip("\0")
    if typ == 0x1E:
        return d.decode(cp, "replace").rstrip("\0")
    if typ == 0x40 and len(d) >= 8:
        n = struct.unpack("<Q", d[:8])[0]
        try:
            return dt.datetime(1601, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(microseconds=n // 10) if n else None
        except OverflowError:
            return None
    if typ in (3, 0xB) and d:
        return int.from_bytes(d[:4], "little")
    return d


def _rtf_entpacken(d: bytes) -> bytes:
    """Gepacktes RTF nach MS-OXRTFCP."""
    if len(d) < 16:
        return b""
    roh, art = struct.unpack("<I", d[4:8])[0], d[8:12]
    if art == b"MELA":
        return d[16:16 + roh]
    if art != b"LZFu" or roh > 60 * 2**20:
        return b""
    buch = bytearray(b"{\\rtf1\\ansi\\mac\\deff0\\deftab720{\\fonttbl;}{\\f0\\fnil \\froman \\fswiss \\fmodern \\fscript \\fdecor MS Sans SerifSymbolArialTimes New RomanCourier{\\colortbl\\red0\\green0\\blue0\r\n\\par \\pard\\plain\\f0\\fs20\\b\\i\\u\\tab\\tx")
    ort = len(buch)
    buch += bytes(4096 - ort)
    aus, i = bytearray(), 16
    while i < len(d):
        zeichen = d[i]
        i += 1
        for bit in range(8):
            if i >= len(d):
                return bytes(aus)
            if zeichen >> bit & 1:
                if i + 1 >= len(d):
                    return bytes(aus)
                v = d[i] << 8 | d[i + 1]
                i += 2
                ab, n = v >> 4, (v & 15) + 2
                if ab == ort:
                    return bytes(aus)
                for _ in range(n):
                    c = buch[ab]
                    ab = (ab + 1) % 4096
                    aus.append(c)
                    buch[ort] = c
                    ort = (ort + 1) % 4096
            else:
                aus.append(d[i])
                buch[ort] = d[i]
                ort = (ort + 1) % 4096
                i += 1
    return bytes(aus)


def _adresse(e: dict, namen: tuple, adressen: tuple) -> tuple[str, str]:
    a = next((x for k in adressen if (x := e.get(k)) and isinstance(x, str) and "@" in x), "")
    return next((x for k in namen if (x := e.get(k)) and isinstance(x, str)), ""), a.strip().lower()


def zu_mail(e: dict, empfaenger: list[tuple[int, str, str]], anhaenge: list[dict], art: str) -> bytes:
    """Setzt aus den Feldern eine Mail zusammen. Gleiche Eingabe ergibt immer dieselben Bytes."""
    kopf = []

    def feld(name, wert):
        wert = re.sub(r"[\r\n]+", " ", str(wert or "")).strip()
        if wert:
            kopf.append(f"{name}: {wert if wert.isascii() else Header(wert, 'utf-8', maxlinelen=900).encode()}")

    def leute(l):
        return ", ".join(formataddr((n, a)) if a else f'"{Header(n, "utf-8").encode() if not n.isascii() else n}" <>' for n, a in l if n or a)
    transport = e.get(0x7D)
    if isinstance(transport, str) and re.search(r"^(from|date|received):", transport, re.I | re.M):
        block, nimm = [], False
        for z in re.split(r"\r?\n", transport.split("\r\n\r\n")[0]):
            if z[:1] in (" ", "\t"):
                if nimm:
                    block.append(z)
            elif ":" in z:
                nimm = bool(_BEHALTEN.fullmatch(z.split(":", 1)[0]))
                if nimm:
                    block.append(z)
            else:
                nimm = False
        kopf += block
    da = {z.split(":", 1)[0].lower() for z in kopf if z[:1] not in (" ", "\t")}
    if "from" not in da:
        n, a = _adresse(e, (0x42, 0xC1A), (0x5D02, 0x5D01, 0x65, 0xC1F))
        kopf.append("From: " + leute([(n, a)]))
    for nr, name in ((1, "To"), (2, "Cc"), (3, "Bcc")):
        if name.lower() not in da and (l := [(n, a) for r, n, a in empfaenger if r == nr]):
            kopf.append(f"{name}: {leute(l)}")
        elif name.lower() not in da and not empfaenger and (t := e.get({1: 0xE04, 2: 0xE03, 3: 0xE02}[nr])):
            kopf.append(f"{name}: " + leute([(x.strip(), x.strip() if "@" in x else "") for x in t.split(";")]))
    if "subject" not in da:
        s = e.get(0x37) or ""
        feld("Subject", s[2:] if s[:1] == "\x01" else s)         # Outlook setzt die Länge des Vorsatzes davor
    if "date" not in da and (z := e.get(0x39) or e.get(0xE06) or e.get(0x3007)):
        feld("Date", format_datetime(z.replace(microsecond=0)))
    if "received" not in da and e.get(0xE06):
        kopf.append("Received: Outlook; " + format_datetime(e[0xE06].replace(microsecond=0)))
    for name, tag in (("Message-ID", 0x1035), ("In-Reply-To", 0x1042), ("References", 0x1039)):
        if name.lower() not in da:
            feld(name, e.get(tag))
    kopf.append("X-MailTrace-Umgewandelt: " + art)
    text, html = e.get(0x1000), e.get(0x1013)
    if isinstance(html, bytes) and (html[:2] == b"\xff\xfe" or html[1:2] == b"\0"):
        html = html.decode("utf-16-le", "replace").lstrip("\ufeff")
    if isinstance(html, str):
        html = re.sub(r"charset=[\"']?[\w-]+", "charset=utf-8", html, count=1, flags=re.I).encode("utf-8", "replace")
    if not text and not html and e.get(0x1009):
        from .auslesen import rtf_text
        rtf = e[0x1009]
        text = rtf_text(rtf if rtf[:5] == b"{\\rtf" else _rtf_entpacken(rtf))
    teile = []

    def teil(kopfzeilen, daten):
        import base64
        teile.append("\r\n".join([*kopfzeilen, "Content-Transfer-Encoding: base64", "", ""]).encode("ascii", "replace") + base64.encodebytes(daten).replace(b"\n", b"\r\n"))
    if text or not html:
        teil(["Content-Type: text/plain; charset=utf-8"], (text or "").encode("utf-8", "replace"))
    if html:
        m = re.search(rb"charset=[\"']?([\w-]+)", html[:3000], re.I)
        teil([f"Content-Type: text/html; charset={m[1].decode() if m else 'utf-8'}"], html)
    for a in anhaenge:
        from email.message import EmailMessage
        x = EmailMessage()
        x.add_header("Content-Type", a["typ"] if re.fullmatch(r"(?!message/|multipart/)[\w.+-]+/[\w.+-]+", a["typ"] or "", re.I) else "application/octet-stream")
        x.add_header("Content-Disposition", "inline" if a.get("cid") and a.get("versteckt") else "attachment", filename=re.sub(r"[\r\n\0]", "", a["name"]))
        if a.get("cid"):
            x.add_header("Content-ID", "<" + re.sub(r"[<>\s]", "", a["cid"]) + ">")
        teil([z for z in x.as_string().replace("\n\n", "\n").strip().split("\n")], a["daten"])
    grenze = "=_mt_" + hashlib.sha256(b"".join(teile)).hexdigest()[:32]
    kopf += ["MIME-Version: 1.0", f'Content-Type: multipart/mixed; boundary="{grenze}"', "", ""]
    g = grenze.encode()
    return "\r\n".join(kopf).encode("utf-8", "replace") + b"".join(b"--" + g + b"\r\n" + t + b"\r\n" for t in teile) + b"--" + g + b"--\r\n"


# ---------------------------------------------------------------- MSG
def msg(pfad: str):
    import olefile
    with olefile.OleFileIO(pfad) as o:
        klasse = _msg_felder(o, []).get(0x1A)
        yield "", 0, _msg_teil(o, []) if MAILKLASSEN.match(str(klasse or "IPM.Note")) else b""


def _msg_felder(o, ort: list[str]) -> dict:
    e = {}
    kopf = {0: 32, 1: 24}.get(sum(t.startswith("__substg1.0_3701000D") for t in ort) and 1 or 0) if not (ort and ort[-1].startswith(("__attach", "__recip"))) else 8
    try:
        d = o.openstream([*ort, "__properties_version1.0"]).read()
        for i in range(kopf, len(d) - 15, 16):
            typ, tag = struct.unpack("<HH", d[i:i + 4])
            if typ in (3, 0xB, 0x40):
                e[tag] = _wert(typ, d[i + 8:i + 16])
    except OSError:
        pass
    # Zeichensatz alter Nachrichten ohne Unicode
    cp = f"cp{e[0x3FFD]}" if isinstance(e.get(0x3FFD), int) and 0 < e[0x3FFD] < 65000 else "cp1252"
    try:
        "".encode(cp)
    except LookupError:
        cp = "cp1252"
    for t in o.listdir(streams=True, storages=False):
        if len(t) == len(ort) + 1 and t[:-1] == ort and (m := re.fullmatch(r"__substg1\.0_([0-9A-F]{4})([0-9A-F]{4})", t[-1])):
            typ = int(m[2], 16)
            if typ in (0x1E, 0x1F, 0x102):
                e[int(m[1], 16)] = _wert(typ, o.openstream(t).read(), cp)
    return e


def _msg_teil(o, ort: list[str], tiefe: int = 0) -> bytes:
    e = _msg_felder(o, ort)
    unter = sorted({tuple(t[:len(ort) + 1]) for t in o.listdir(streams=True, storages=True) if len(t) > len(ort) and t[:len(ort)] == ort})
    empf, anh = [], []
    for u in unter:
        if u[-1].startswith("__recip"):
            r = _msg_felder(o, list(u))
            n, a = _adresse(r, (0x3001, 0x5FF6), (0x39FE, 0x3003))
            empf.append(((r.get(0xC15) or 1) & 15, n, a))
        elif u[-1].startswith("__attach"):
            a = _msg_felder(o, list(u))
            if tiefe < 4 and any(t[:len(u) + 1] == [*u, "__substg1.0_3701000D"] for t in o.listdir()):
                d, name, typ = _msg_teil(o, [*u, "__substg1.0_3701000D"], tiefe + 1), (a.get(0x3001) or "Nachricht") + ".eml", "application/octet-stream"
            else:
                d, name, typ = a.get(0x3701) or b"", a.get(0x3707) or a.get(0x3704) or a.get(0x3001) or "Anhang", a.get(0x370E) or ""
            anh.append({"name": name, "typ": typ, "daten": d if isinstance(d, bytes) else b"", "cid": a.get(0x3712) or "", "versteckt": a.get(0x7FFE) or a.get(0x3714) == 4})
    return zu_mail(e, empf, anh, "msg")


# ---------------------------------------------------------------- PST und OST
def _saetze(o, cp) -> list[dict]:
    aus = []
    for i in range(o.number_of_record_sets):
        rs, e = o.get_record_set(i), {}
        for k in range(rs.number_of_entries):
            x = rs.get_entry(k)
            if x.entry_type is not None and x.entry_type not in e and x.value_type in (3, 0xB, 0x1E, 0x1F, 0x40, 0x102):
                try:
                    e[x.entry_type] = _wert(x.value_type, x.data, cp)
                except OSError:
                    pass
        aus.append(e)
    return aus


def _satz(o, cp) -> dict:
    return (_saetze(o, cp) or [{}])[0]


def pst(pfad: str):
    """(Ordner, Zustand, Mail). Zustand: 1 gelesen, 0 ungelesen. Unlesbare Nachrichten kommen als None."""
    import pypff
    f = pypff.file()
    f.open(pfad)
    cp = f.ascii_codepage or "cp1252"

    def geh(ordner, weg):
        try:
            anzahl, unter = ordner.number_of_sub_messages, ordner.number_of_sub_folders
        except OSError:                 # beschädigter Ordner: der Rest der Datei bleibt lesbar
            yield "/".join(weg), 0, None
            return
        for i in range(anzahl):
            try:
                m = ordner.get_sub_message(i)
                e = _satz(m, cp)
                if not MAILKLASSEN.match(str(e.get(0x1A) or "IPM.Note")):
                    yield "/".join(weg), 0, b""
                    continue
                for tag, name in ((0x7D, "transport_headers"), (0x1000, "plain_text_body"), (0x1013, "html_body")):
                    if not e.get(tag):
                        try:
                            w = getattr(m, name)
                            e[tag] = w.decode("utf-8", "replace") if isinstance(w, bytes) and tag == 0x1000 else w
                        except OSError:
                            pass
                if not e.get(0x1000) and not e.get(0x1013):
                    try:
                        e[0x1009] = m.rtf_body
                    except OSError:
                        pass
                empf = []
                try:
                    leute = _saetze(m.recipients, cp) if m.recipients else []
                except OSError:
                    leute = []
                for s in leute:
                    n, a = _adresse(s, (0x3001, 0x5FF6), (0x39FE, 0x3003))
                    empf.append(((s.get(0xC15) or 1) & 15, n, a))
                anh = []
                for k in range(m.number_of_attachments):
                    try:
                        a = m.get_attachment(k)
                        s = _satz(a, cp)
                        a.seek_offset(0, 0)
                        d = a.read_buffer(min(a.get_size(), 250 * 2**20)) if a.get_size() else b""
                    except OSError:
                        s, d = {}, b""
                    anh.append({"name": s.get(0x3707) or s.get(0x3704) or s.get(0x3001) or "Anhang", "typ": s.get(0x370E) or "", "daten": d or b"", "cid": s.get(0x3712) or "", "versteckt": s.get(0x7FFE)})
                yield "/".join(weg), int(bool((e.get(0xE07) or 0) & 1)), zu_mail(e, empf, anh, "pst")
            except (OSError, MemoryError, ValueError, struct.error):
                yield "/".join(weg), 0, None
        for i in range(unter):
            try:
                u = ordner.get_sub_folder(i)
            except OSError:
                continue
            yield from geh(u, [*weg, re.sub(r"[/\0]", "-", u.name or "Ordner")] if weg or not re.match(r"top of|oberste ebene|principio|root - |ipm_subtree|stamm - ", u.name or "", re.I) else [])
    yield from geh(f.root_folder, [])


# ---------------------------------------------------------------- Prozessgrenze
def hilfsprozess() -> int:
    if os.name == "posix":
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (3 * 2**30,) * 2)
    a = json.loads(sys.stdin.readline())
    aus = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)

    def sende(d, roh=b""):
        k = json.dumps({**d, "laenge": len(roh)}).encode()
        aus.write(struct.pack(">I", len(k)) + k + roh)
        aus.flush()
    try:
        for ordner, gelesen, roh in (msg if a["art"] == "msg" else pst)(a["pfad"]):
            sende({"ordner": ordner, "gelesen": gelesen, "lesbar": roh is not None, "keine_mail": roh == b""}, roh or b"")
        sende({"ende": True})
    except Exception as f:
        sende({"ende": True, "fehler": type(f).__name__})
    return 0


def lies_datei(pfad: Path, art: str):
    """Liefert {ordner, gelesen, lesbar, keine_mail, roh}. Wirft ValueError, wenn die Datei als Ganzes nicht lesbar ist."""
    p = subprocess.Popen([sys.executable, "-m", "mailtrace", "outlook"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=str(Path(__file__).resolve().parent.parent),
                         **({"creationflags": 0x08000000} if os.name == "nt" else {}))
    try:
        p.stdin.write(json.dumps({"pfad": str(pfad), "art": art}).encode() + b"\n")
        p.stdin.flush()
        while True:
            uhr = threading.Timer(ZEIT, p.kill)
            uhr.start()
            try:
                k = p.stdout.read(4)
                if len(k) < 4:
                    raise ValueError("Abbruch")
                d = json.loads(p.stdout.read(struct.unpack(">I", k)[0]))
                roh = p.stdout.read(d["laenge"]) if d["laenge"] else b""
            finally:
                uhr.cancel()
            if d.get("ende"):
                if d.get("fehler"):
                    raise ValueError(d["fehler"])
                return
            yield {**d, "roh": roh}
    finally:
        p.kill()
        p.wait()
        p.stdin.close()
        p.stdout.close()


def ist_umgewandelt(roh: bytes) -> bool:
    return bool(message_from_bytes(roh[:20000]).get("X-MailTrace-Umgewandelt"))
