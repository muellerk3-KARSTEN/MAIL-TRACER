"""Wo Mails liegen und wie man sie der Reihe nach herausliest. Quellen werden nur gelesen, nie verändert.

Unterstützt: Thunderbird (MBOX und Maildir), MBOX-Dateien (auch Google Takeout), EML-Dateien, Maildir,
in Erprobung Outlook-Dateien (PST, OST, MSG, siehe outlook.py).
"""
from __future__ import annotations

import base64
import os
import re
from pathlib import Path
from typing import BinaryIO, Iterator

MAX_MAIL = 250 * 2**20
FREMD = {"dbx": "Outlook Express (DBX)", "olm": "Outlook für Mac (OLM)"}
OUTLOOK = {"pst": "pst", "ost": "pst", "msg": "msg"}
_TRENNER = re.compile(rb"(?:\n\r?\n|\n(?=From - ))From [^\r\n]{0,400}\r?\n(?=[!-9;-~]{1,80}:|>From )")
_ANFANG = re.compile(rb"\s*From [^\r\n]{0,400}\r?\n")
ROLLEN = [("eingang", r"inbox|posteingang|eingang|bandeja de entrada"), ("gesendet", r"sent|sent[ -](?:mail|items|messages)|gesendet|gesendete (?:elemente|objekte|nachrichten)|enviados?|elementos enviados"),
          ("entwurf", r"drafts?|entw(?:ü|ue)rfe?|borradores|templates|vorlagen"), ("papierkorb", r"trash|papierkorb|gel(?:ö|oe)schte? (?:elemente|objekte)|deleted(?: items| messages)?|papelera"),
          ("spam", r"spam|junk(?:[ -]e?-?mail)?|bulk mail|correo no deseado"), ("archiv", r"archives?|archiv|alle nachrichten|all mail|todos")]


def rolle(pfad: str) -> str:
    """Rolle eines Ordners nach dem Namen. Unterordner erben sie nicht, außer bei Papierkorb und Spam."""
    teile = [t.strip().lower() for t in pfad.split("/")]
    for r, m in ROLLEN:
        if re.fullmatch(m, teile[-1]) or (r in ("papierkorb", "spam") and any(re.fullmatch(m, t) for t in teile)):
            return r
    return ""


def mutf7(t: str) -> str:
    """Ordnernamen aus IMAP: „Entw&APw-rfe“ wird „Entwürfe“."""
    def um(m):
        if not m[1]:
            return "&"
        b = m[1].replace(",", "/")
        try:
            return base64.b64decode(b + "=" * (-len(b) % 4)).decode("utf-16-be")
        except ValueError:
            return m[0]
    return re.sub(r"&([A-Za-z0-9+,]*)-", um, t)


def mbox(f: BinaryIO, ab: int = 0) -> Iterator[tuple[int, int, bytes | None]]:
    """(Stelle, nächste Stelle, Nachricht). Eine übergroße Nachricht kommt als None.

    Getrennt wird nur an „From “ nach einer Leerzeile, wenn danach eine Kopfzeile folgt. Ein Satz im Text,
    der mit „From “ beginnt, zerschneidet deshalb keine Nachricht.
    """
    f.seek(ab)
    puffer, basis, ende = b"", ab, False
    kopf_ab = None      # Beginn der laufenden Nachricht (nach ihrer From-Zeile) im Puffer
    start = ab
    suche_ab, uebergross = 0, False
    while True:
        if kopf_ab is None:
            while len(puffer) < 2**16 and not ende:
                b = f.read(2**22)
                ende = not b
                puffer += b
            m = _ANFANG.match(puffer)
            if not m:
                if puffer.strip():
                    raise ValueError("keine MBOX-Datei")
                return
            start, kopf_ab, suche_ab = basis + m.start(), m.end(), max(0, m.end() - 2)
        t = _TRENNER.search(puffer, suche_ab)
        if t:
            yield start, basis + t.end(), None if uebergross else puffer[kopf_ab:t.start() + 1]
            uebergross = False
            start = basis + puffer.index(b"From ", t.start())
            basis += t.end()
            puffer, kopf_ab, suche_ab = puffer[t.end():], 0, 0
            continue
        if ende:
            yield start, basis + len(puffer), None if uebergross else puffer[kopf_ab:]
            return
        suche_ab = max(kopf_ab, len(puffer) - 600)
        if len(puffer) - kopf_ab > MAX_MAIL:
            weg = len(puffer) - 600
            basis, puffer, kopf_ab, suche_ab, uebergross = basis + weg, puffer[weg:], 0, 0, True
        b = f.read(2**22)
        ende = not b
        puffer += b


def ist_mbox(pfad: Path) -> bool:
    try:
        with open(pfad, "rb") as f:
            a = f.read(2000).lstrip()
        return bool(re.match(rb"From [^\r\n]{0,400}\r?\n[!-9;-~]{1,80}:", a) or re.match(rb"From [^\r\n]{0,400}\r?\n>From ", a))
    except OSError:
        return False


def untersuche(wurzel: Path) -> tuple[list[dict], list[dict]]:
    """Alle Maildateien unter einem Pfad: ({pfad, ordner, art}, Hinweise auf nicht Unterstütztes)."""
    wurzel = Path(wurzel)
    funde, fremd = [], []
    if wurzel.is_file():
        e = wurzel.suffix.lower().lstrip(".")
        if e in FREMD:
            fremd.append({"pfad": str(wurzel), "art": FREMD[e]})
        elif e == "eml":
            funde.append({"pfad": wurzel, "ordner": wurzel.parent.name, "art": "eml"})
        elif e in OUTLOOK:
            funde.append({"pfad": wurzel, "ordner": wurzel.stem if e != "msg" else wurzel.parent.name, "art": OUTLOOK[e]})
        elif ist_mbox(wurzel):
            funde.append({"pfad": wurzel, "ordner": mutf7(wurzel.stem if e in ("mbox", "mbx") else wurzel.name), "art": "mbox"})
        return funde, fremd
    for o, unter, dateien in os.walk(wurzel, followlinks=False):
        unter.sort()
        p = Path(o)
        rel = "/".join(mutf7(re.sub(r"\.(sbd|mbox)$", "", t)) for t in p.relative_to(wurzel).parts)
        md = p.name in ("cur", "new") and (p.parent / ("new" if p.name == "cur" else "cur")).is_dir() or (p.name == "cur" and Path(o + "/../tmp").is_dir())
        for d in sorted(dateien):
            q = p / d
            e = q.suffix.lower().lstrip(".")
            if md:
                if not d.startswith("."):
                    funde.append({"pfad": q, "ordner": rel.rsplit("/", 1)[0] if "/" in rel else wurzel.name, "art": "maildir"})
            elif e in FREMD:
                fremd.append({"pfad": str(q), "art": FREMD[e]})
            elif e == "eml":
                funde.append({"pfad": q, "ordner": rel or wurzel.name, "art": "eml"})
            elif e in OUTLOOK:
                funde.append({"pfad": q, "ordner": rel or wurzel.name if e == "msg" else f"{rel}/{q.stem}" if rel else q.stem, "art": OUTLOOK[e]})
            elif e in ("msf", "dat", "json", "sqlite", "html", "js", "txt", "log", "ini", "wdseml", "db") or q.is_symlink():
                continue
            elif (e in ("", "mbox", "mbx") or (p / (d + ".msf")).exists() or p.name.endswith(".sbd")) and ist_mbox(q):
                name = mutf7(q.stem if e in ("mbox", "mbx") else d)
                funde.append({"pfad": q, "ordner": rel if name.lower() == "mbox" and rel else f"{rel}/{name}" if rel else name, "art": "mbox"})
    return funde, fremd


def maildir_zustand(name: str) -> dict:
    m = re.search(r"[:;!]2,([A-Za-z]*)$", name)
    f = m[1] if m else ""
    return {"gelesen": "S" in f if m else None, "markiert": "F" in f if m else None, "geloescht": "T" in f, "labels": []}


def thunderbird() -> list[dict]:
    """Konten der Thunderbird-Profile dieses Rechners: Name, Ordner, eigene Adressen."""
    if eigen := os.environ.get("MAILTRACE_THUNDERBIRD"):
        basen = [Path(eigen)]
    elif os.name == "nt":
        basen = [Path(os.environ.get("APPDATA", "")) / "Thunderbird"]
    else:
        h = Path.home()
        basen = [h / ".thunderbird", h / "snap/thunderbird/common/.thunderbird", h / ".var/app/org.mozilla.Thunderbird/.thunderbird", h / "Library/Thunderbird"]
    aus = []
    for b in basen:
        for prefs in sorted([*b.glob("Profiles/*/prefs.js"), *b.glob("*/prefs.js")]):
            profil = prefs.parent
            try:
                werte = dict(re.findall(r'user_pref\("(mail\.[^"]+)",\s*"?((?:[^"\\]|\\.)*)"?\);', prefs.read_text(encoding="utf-8", errors="replace")))
            except OSError:
                continue
            adressen = {}
            for k, v in werte.items():
                if m := re.fullmatch(r"mail\.identity\.(\w+)\.useremail", k):
                    adressen[m[1]] = v.lower()
            for k, v in werte.items():
                m = re.fullmatch(r"mail\.server\.(server\d+)\.directory-rel", k)
                if not m:
                    continue
                pfad = profil / v.replace("[ProfD]", "").replace("\\\\", "/")
                if not pfad.is_dir():
                    continue
                konto = next((kk.split(".")[2] for kk, vv in werte.items() if re.fullmatch(r"mail\.account\.\w+\.server", kk) and vv == m[1]), "")
                ids = [i.strip() for i in werte.get(f"mail.account.{konto}.identities", "").split(",") if i.strip()]
                name = werte.get(f"mail.server.{m[1]}.name", "") or pfad.name
                groesse = sum(f.stat().st_size for f in pfad.rglob("*") if f.is_file() and f.suffix not in (".msf", ".dat"))
                aus.append({"name": name.encode().decode("unicode_escape", "replace") if "\\u" in name else name, "pfad": str(pfad), "adressen": [adressen[i] for i in ids if i in adressen],
                            "groesse": groesse, "art": werte.get(f"mail.server.{m[1]}.type", "")})
    return aus
