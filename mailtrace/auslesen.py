"""Text aus Anhängen, in einem eigenen Prozess mit Zeitgrenze.

Ein manipuliertes Dokument kann so höchstens diesen Hilfsprozess stören, nie den Bestand. Es wird nichts
ausgeführt, nichts nachgeladen und nichts auf die Platte entpackt.
Muster: Lesen im eigenen Prozess aus Dokumenten--und-OCR-Aufbereiter und MEIN-AKTENSCHRANK (leseprozess.py).
"""
from __future__ import annotations

import io
import json
import os
import re
import struct
import subprocess
import sys
import threading
import zipfile
from pathlib import Path

from . import satz

MAX_DATEI, MAX_ENTPACKT, MAX_TEXT, ZEIT = 60 * 2**20, 80 * 2**20, 1_500_000, 40
OFFICE = {"docx", "docm", "dotx", "xlsx", "xlsm", "xltx", "pptx", "pptm", "ppsx", "odt", "ods", "odp"}
KLARTEXT = {"txt", "csv", "tsv", "md", "log", "ics", "vcf", "xml", "json", "ini", "yaml", "yml", "srt", "tex"}
BILD = {"png", "jpg", "jpeg", "gif", "tif", "tiff", "bmp", "webp", "heic", "heif"}


def art(endung: str, typ: str) -> str:
    e, typ = endung.lower(), (typ or "").lower()
    if e == "pdf" or typ == "application/pdf":
        return "pdf"
    if e in OFFICE:
        return "office"
    if e in ("html", "htm") or typ == "text/html":
        return "html"
    if e == "eml" or typ == "message/rfc822":
        return "eml"
    if e == "rtf":
        return "rtf"
    if e == "zip":
        return "zip"
    if e in BILD or typ.startswith("image/"):
        return "bild"
    if e in KLARTEXT or typ.startswith("text/"):
        return "text"
    return ""


# ---------------------------------------------------------------- im Hilfsprozess
def texterkennung() -> tuple[str, str]:
    """(Programm, Sprachen) einer vorhandenen Tesseract-Installation, sonst leer. MailTrace bringt selbst keine mit."""
    import shutil
    p = shutil.which("tesseract") or next((str(q) for v in ("ProgramFiles", "LOCALAPPDATA") if (q := Path(os.environ.get(v, "")) / "Tesseract-OCR" / "tesseract.exe").is_file()), "")
    if not p:
        return "", ""
    try:
        r = subprocess.run([p, "--list-langs"], capture_output=True, text=True, timeout=20, **({"creationflags": 0x08000000} if os.name == "nt" else {}))
    except (OSError, subprocess.SubprocessError):
        return "", ""
    da = set((r.stdout + r.stderr).split())
    return p, "+".join(s for s in ("deu", "eng", "spa") if s in da)


def _ocr(bild: bytes, programm: str, sprachen: str) -> str:
    r = subprocess.run([programm, "stdin", "stdout", "-l", sprachen, "--psm", "3"], input=bild, capture_output=True, timeout=120, env={**os.environ, "OMP_THREAD_LIMIT": "1"}, **({"creationflags": 0x08000000} if os.name == "nt" else {}))
    return r.stdout.decode("utf-8", "replace").strip()


def mit_ocr(d: bytes, endung: str, typ: str) -> tuple[str, str, str]:
    """Bilder und eingescannte PDF-Seiten mit Tesseract lesen. Höchstens 40 Seiten."""
    programm, sprachen = texterkennung()
    if not programm or not sprachen:
        return lies(d, endung, typ)
    try:
        if art(endung, typ) == "bild":
            text = _ocr(d, programm, sprachen)
        else:
            import pypdfium2 as pdfium
            pdf, teile = pdfium.PdfDocument(d), []
            for i in range(min(len(pdf), 40)):
                t = pdf[i].get_textpage().get_text_bounded()
                if len(t.strip()) < 15:
                    bm = pdf[i].render(scale=min(3.0, 3500 / max(pdf[i].get_size())), grayscale=True)
                    zeilen = bytes(bm.buffer)
                    roh = b"".join(zeilen[y * bm.stride:y * bm.stride + bm.width] for y in range(bm.height))
                    t = _ocr(b"P5 %d %d 255\n" % (bm.width, bm.height) + roh, programm, sprachen)
                teile.append(t)
            text = "\n".join(teile)
    except Exception:
        return lies(d, endung, typ)
    from .nachricht import sauber
    text = sauber(text).strip()
    return ("gelesen", "Text aus der Texterkennung. Er kann Lesefehler enthalten.", text[:MAX_TEXT]) if len(text) >= 3 else ("ohne_text", "Auch die Texterkennung hat keinen Text gefunden.", "")


def _pdf(d: bytes) -> tuple[str, str, str]:
    import pypdfium2 as pdfium
    try:
        pdf = pdfium.PdfDocument(d)
    except pdfium.PdfiumError as f:
        return ("verschluesselt", "Das PDF ist mit einem Passwort geschützt.", "") if "password" in str(f).lower() else ("fehler", "Das PDF ist beschädigt.", "")
    aus, menge, leer = [], 0, 0
    n = len(pdf)
    for i in range(min(n, 2000)):
        s = pdf[i]
        tp = s.get_textpage()
        t = tp.get_text_bounded()
        tp.close()
        z = len(t.strip())
        # Wenige Zeichen neben einem Bild (Seitenzahl, Stempel) machen aus einem Scan noch keinen Text.
        leer += z == 0 or (z < 15 and any(o.type == 3 for o in s.get_objects(max_depth=2)))
        s.close()
        aus.append(t)
        menge += len(t)
        if menge > MAX_TEXT:
            return "teilweise", "Sehr langes Dokument, nur der Anfang ist durchsuchbar.", "\f".join(aus)
    text = "\f".join(aus)
    if leer == n:
        return "ohne_text", "Eingescannt: Das PDF enthält nur Bilder. Dafür ist Texterkennung nötig.", ""
    if leer:
        return "teilweise", satz("{0} von {1} Seiten enthalten keinen Text (vermutlich eingescannt).", leer, n), text
    return "gelesen", "", text


def _office(d: bytes, endung: str) -> tuple[str, str, str]:
    import xml.etree.ElementTree as ET
    if d[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return "verschluesselt", "Das Dokument ist geschützt oder hat ein altes Office-Format.", ""
    try:
        z = zipfile.ZipFile(io.BytesIO(d))
    except zipfile.BadZipFile:
        return "fehler", "Das Dokument ist beschädigt.", ""
    if len(z.infolist()) > 5000:
        return "fehler", "Das Dokument hat ungewöhnlich viele Teile und wurde nicht gelesen.", ""
    rest = [MAX_ENTPACKT]

    def hole(name):
        with z.open(name) as f:
            b = f.read(rest[0] + 1)
        rest[0] -= len(b)
        if rest[0] < 0:
            raise OverflowError
        if b"<!DOCTYPE" in b[:2000]:
            raise ValueError("DOCTYPE")
        return ET.fromstring(b)

    namen = z.namelist()

    def nummer(n):
        return [int(x) for x in re.findall(r"\d+", n)] or [0]
    if endung.startswith("od"):
        if "META-INF/manifest.xml" in namen and b"encryption-data" in z.open("META-INF/manifest.xml").read(2_000_000):
            return "verschluesselt", "Das Dokument ist mit einem Passwort geschützt.", ""
        w, aus = hole("content.xml"), []
        for e in w.iter():
            tag = e.tag.rsplit("}", 1)[-1]
            if tag in ("p", "h"):
                aus.append("".join(e.itertext()))
        return "gelesen", "", "\n".join(aus)
    if endung.startswith("x"):
        geteilt = []
        if "xl/sharedStrings.xml" in namen:
            for si in hole("xl/sharedStrings.xml"):
                geteilt.append("".join(t.text or "" for t in si.iter() if t.tag.endswith("}t")))
        aus = []
        for n in sorted((n for n in namen if re.fullmatch(r"xl/worksheets/[^/]+\.xml", n)), key=nummer):
            for zeile in hole(n).iter():
                if not zeile.tag.endswith("}row"):
                    continue
                werte = []
                for c in zeile:
                    v = next((x.text for x in c if x.tag.endswith("}v")), None)
                    if c.get("t") == "s" and v and v.isdigit() and int(v) < len(geteilt):
                        v = geteilt[int(v)]
                    elif c.get("t") == "inlineStr":
                        v = "".join(x.text or "" for x in c.iter() if x.tag.endswith("}t"))
                    if v:
                        werte.append(v)
                if werte:
                    aus.append("\t".join(werte))
        return "gelesen", "", "\n".join(aus)
    if endung.startswith("p"):
        muster = r"ppt/(slides|notesSlides)/[^/]+\.xml"
    else:
        muster = r"word/(document|header\d*|footer\d*|footnotes|endnotes|comments)\.xml"
    aus = []
    for n in sorted((n for n in namen if re.fullmatch(muster, n)), key=lambda n: ("document" not in n, nummer(n))):
        for p in hole(n).iter():
            if p.tag.endswith("}p"):
                aus.append("".join((x.text or "") if x.tag.endswith("}t") else "\t" if x.tag.endswith("}tab") else "\n" if x.tag.endswith("}br") else "" for x in p.iter()))
    return "gelesen", "", "\n".join(aus)


def rtf_text(d: bytes) -> str:
    r = d.decode("cp1252", "replace")
    r = re.sub(r"\{\\\*?\\?(?:fonttbl|colortbl|stylesheet|info|pict|generator)[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", "", r)
    r = re.sub(r"\{\\\*\\[^{}]*\}", "", r)
    r = re.sub(r"\\'([0-9a-fA-F]{2})", lambda m: bytes([int(m[1], 16)]).decode("cp1252", "replace"), r)
    r = re.sub(r"\\u(-?\d+)\s?\??", lambda m: chr(int(m[1]) % 65536), r)
    return re.sub(r"\\[a-z]+-?\d* ?|[{}]", "", re.sub(r"\\(?:par|line)\b ?", "\n", re.sub(r"[\r\n]+", "", r))).strip()


def lies(d: bytes, endung: str, typ: str) -> tuple[str, str, str]:
    """(Zustand, Hinweis, Text)"""
    from . import nachricht
    a = art(endung, typ)
    if a == "bild":
        return "ohne_text", "Bild: Dafür ist Texterkennung nötig.", ""
    if not a:
        return "nicht_unterstuetzt", "Dieses Dateiformat kann MailTrace nicht lesen.", ""
    if len(d) > MAX_DATEI:
        return "zu_gross", "Die Datei ist größer als 60 MB und wurde nicht gelesen.", ""
    try:
        if a == "pdf":
            z, h, t = _pdf(d)
        elif a == "office":
            z, h, t = _office(d, endung.lower())
        elif a == "zip":
            with zipfile.ZipFile(io.BytesIO(d)) as f:
                z, h, t = "teilweise", "Archiv: Nur die Dateinamen darin sind durchsuchbar.", "\n".join(i.filename for i in f.infolist()[:3000])
        elif a == "eml":
            n = nachricht.lies(d)
            z, h, t = "gelesen", "", "\n".join([n["betreff"], n["von_name"] + " " + n["von"], *(x[1] for x in n["abschnitte"])])
        elif a == "rtf":
            z, h, t = "gelesen", "", rtf_text(d)
        elif a == "html":
            z, h, t = "gelesen", "", nachricht.html_zu_text(nachricht._dekodiere(d, None))[0]
        else:
            if b"\0" in d[:4000] and d[:2] not in (b"\xff\xfe", b"\xfe\xff"):
                return "nicht_unterstuetzt", "Die Datei enthält keinen lesbaren Text.", ""
            z, h, t = "gelesen", "", d.decode("utf-16") if d[:2] in (b"\xff\xfe", b"\xfe\xff") else nachricht._dekodiere(d, None)
    except OverflowError:
        return "fehler", "Die Datei bläht sich beim Entpacken auf und wurde deshalb nicht gelesen.", ""
    except Exception as f:
        return "fehler", satz("Die Datei ist beschädigt oder ungewöhnlich aufgebaut ({0}).", type(f).__name__), ""
    t = nachricht.sauber(t.replace("\f", "\n")).strip()
    if z == "gelesen" and not t:
        return "ohne_text", "Das Dokument enthält keinen Text.", ""
    if len(t) > MAX_TEXT:
        return "teilweise", "Sehr langes Dokument, nur der Anfang ist durchsuchbar.", t[:MAX_TEXT]
    return z, h, t


def hilfsprozess() -> int:
    """Nimmt über die Standardeingabe eine Datei nach der anderen an: Länge, Angaben (JSON), Länge, Inhalt."""
    if os.name == "posix":
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (1536 * 2**20,) * 2)
    ein, aus = sys.stdin.buffer, os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)      # Meldungen fremder Bibliotheken dürfen das Protokoll nicht stören
    while k := ein.read(4):
        a = json.loads(ein.read(struct.unpack(">I", k)[0]))
        d = ein.read(a["laenge"])
        r = json.dumps((mit_ocr if a.get("ocr") else lies)(d, a["endung"], a["typ"])).encode()
        aus.write(struct.pack(">I", len(r)) + r)
        aus.flush()
    return 0


# ---------------------------------------------------------------- im Hauptprozess
class Leser:
    def __init__(self):
        self.p = None

    def _start(self):
        self.p = subprocess.Popen([sys.executable, "-m", "mailtrace", "auslesen"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  cwd=str(Path(__file__).resolve().parent.parent), **({"creationflags": 0x08000000} if os.name == "nt" else {}))

    def lies(self, d: bytes, endung: str, typ: str, ocr: bool = False) -> tuple[str, str, str]:
        if art(endung, typ) in (("",) if ocr else ("", "bild")) or len(d) > MAX_DATEI:
            return lies(d, endung, typ)
        if not self.p or self.p.poll() is not None:
            self._start()
        p = self.p
        zu_lang = []

        def abbruch():
            zu_lang.append(1)
            p.kill()
        uhr = threading.Timer(900 if ocr else ZEIT, abbruch)
        uhr.start()
        try:
            a = json.dumps({"endung": endung, "typ": typ, "laenge": len(d), "ocr": ocr}).encode()
            p.stdin.write(struct.pack(">I", len(a)) + a + d)
            p.stdin.flush()
            k = p.stdout.read(4)
            if len(k) == 4 and len(r := p.stdout.read(struct.unpack(">I", k)[0])):
                return tuple(json.loads(r))
        except (OSError, ValueError):
            pass
        finally:
            uhr.cancel()
        self.beenden()
        return "fehler", "Das Lesen hat zu lange gedauert und wurde abgebrochen." if zu_lang else "Das Lesen dieser Datei ist abgestürzt. Der Bestand ist davon nicht betroffen.", ""

    def beenden(self):
        if self.p:
            self.p.kill()
            self.p.wait()
            for s in (self.p.stdin, self.p.stdout):
                try:
                    s.close()
                except OSError:
                    pass
            self.p = None
