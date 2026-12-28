"""Wörter: Schreibweisen, Wortformen, Tippfehler. Ohne Wörterbuch, ohne KI.

Das Suchverzeichnis hält jedes Wort so, wie es dasteht (nur klein geschrieben). Alle Lockerungen passieren
beim Suchen über den Wortschatz des Bestands. So bleibt die genaue Suche genau, und das Programm kann
zeigen, welche Wörter es mitgesucht hat.
"""
from __future__ import annotations

import functools
import re
import unicodedata

UMLAUT = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "æ": "ae", "ø": "oe", "œ": "oe"})
GRUNDLAUT = str.maketrans({"ä": "a", "ö": "o", "ü": "u", "ß": "ss"})
# Trennung wie unicode61 in SQLite: Buchstaben und Ziffern gehören zum Wort, alles andere trennt.
WORT = re.compile(r"[^\W_]+", re.UNICODE)


def zerlege(text: str) -> list[str]:
    return [w.lower() for w in WORT.findall(text or "")]


def _ohne_akzente(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c))


@functools.lru_cache(maxsize=50_000)
def norm(wort: str) -> str:
    """Müller = Mueller, Straße = Strasse, café = cafe."""
    return _ohne_akzente(unicodedata.normalize("NFC", wort or "").lower().translate(UMLAUT))


def grundform(wort: str) -> str:
    """Wie norm(), aber Umlaute auf den Grundlaut: Verträge wird vertrage. So findet „vertrag“ auch gebeugte Wörter als Wortteil."""
    return _ohne_akzente(unicodedata.normalize("NFC", wort or "").lower().translate(GRUNDLAUT))


ENDUNGEN = ("ungen", "ern", "est", "ing", "ung", "em", "en", "er", "es", "et", "ed", "ly", "e", "s", "n", "t")


@functools.lru_cache(maxsize=50_000)
def stamm(wort: str) -> str:
    """Leichter Stamm für Deutsch und Englisch: Vertrag, Verträge, Vertrages. Lieber zu wenig kürzen als zu viel."""
    w = unicodedata.normalize("NFC", wort or "").lower()
    if any(c.isdigit() for c in w):
        return norm(w)
    w = _ohne_akzente(w.translate(GRUNDLAUT))
    w = re.sub(r"(?<=[^aeou])ies$", "y", w)
    for _ in range(2):
        if w.endswith("ment"):
            break
        for e in ENDUNGEN:
            if w.endswith(e) and len(w) - len(e) >= 4:
                w = w[:-len(e)] + ("ung" if e in ("ung", "ungen") else "")
                break
        else:
            break
        if w.endswith("ung"):
            break
    return w


def abstand_hoechstens(a: str, b: str, grenze: int) -> bool:
    """Tippfehler zählen (auch vertauschte Nachbarn), Abbruch sobald es zu viele sind."""
    if abs(len(a) - len(b)) > grenze:
        return False
    if a == b:
        return True
    vorvor, vor = None, list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        zeile = [i]
        for j, y in enumerate(b, 1):
            k = min(vor[j] + 1, zeile[j - 1] + 1, vor[j - 1] + (x != y))
            if vorvor and j > 1 and x == b[j - 2] and a[i - 2] == y:
                k = min(k, vorvor[j - 2] + 1)
            zeile.append(k)
        if min(zeile) > grenze:
            return False
        vorvor, vor = vor, zeile
    return vor[-1] <= grenze


def erlaubte_fehler(wort: str) -> int:
    return 0 if len(wort) < 4 or any(c.isdigit() for c in wort) else 1 if len(wort) < 8 else 2
