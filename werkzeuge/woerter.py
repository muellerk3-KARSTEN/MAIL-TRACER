"""Prüft die Übersetzungen: Jeder Text aus t('…'), mal(…) und den Namenslisten braucht Englisch und Spanisch."""
import json
import re
import subprocess
import sys
from pathlib import Path

UI = Path(__file__).resolve().parent.parent / "mailtrace" / "ui"


def noetig() -> list[str]:
    aus = []
    for f in ("kern", "suche", "liste", "lesen", "start"):
        s = (UI / f"{f}.js").read_text(encoding="utf-8")
        q = r"'((?:[^'\\]|\\.)*)'"
        for m in re.finditer(rf"\bt\(\s*{q}", s):
            aus.append(m[1])
        for m in re.finditer(rf"\bt\([^()'\"]*(?:\([^()]*\))?[^()'\"]*\?\s*{q}\s*:\s*{q}", s):
            aus += [m[1], m[2]]
        for m in re.finditer(rf"\bmal\([^,']+,\s*{q},\s*{q}", s):
            aus += [m[1], m[2]]
        for m in re.finditer(rf"\b(?:zeile\('\w+', |w\(|z\(|schalter\('\w+', ){q}(?:, {q})?", s):
            aus += [x for x in m.groups() if x]
        for m in re.finditer(r"(?:const|let) (?:export )?(FELDNAMEN|WERTE|MODI|HINWEISE|ART|MAENGEL|FELD|ROLLE|ZUSTAND)\s*=\s*\{(.*?)\};", s, re.S):
            aus += re.findall(rf":\s*{q}", m[2])
        for m in re.finditer(rf"(?:name|info): {q}", s):
            aus.append(m[1])
        for m in re.finditer(rf"\['[^'\]]*', {q}\]", s):
            aus.append(m[1])
        for m in re.finditer(rf"\[(?:true|false), {q}\]", s):
            aus.append(m[1])
        if f == "start":
            m = re.search(r"const p = \{(.*?)\}\[", s)
            aus += re.findall(rf":\s*{q}", m[1])
    fest = ["Schlüsselwort", "Prüfziffer", "Währung", "Fristwort", "Schreibweise", "Bild: Dafür ist Texterkennung nötig.", "Dieses Dateiformat kann MailTrace nicht lesen.", "Eingescannt: Das PDF enthält nur Bilder. Dafür ist Texterkennung nötig.", "Das PDF ist mit einem Passwort geschützt.",
            "Das PDF ist beschädigt.", "Das Dokument ist beschädigt.", "Das Dokument enthält keinen Text.", "Archiv: Nur die Dateinamen darin sind durchsuchbar.", "Das Passwort stimmt nicht.", "Das schließende Anführungszeichen fehlt.", "Hier wird eine Klammer geöffnet, aber nicht geschlossen.", "Hier fehlt ein Suchwort."]
    raus = {"groesse", "Deutsch", "English", "Español", "", "n", "="}
    return [x for x in dict.fromkeys(aus + fest) if x not in raus and re.search(r"[A-Za-zÄÖÜäöü]{2}", x)]


def vorhanden() -> dict:
    r = subprocess.run(["node", "--input-type=module", "-e", f"import {{WOERTER}} from '{UI / 'sprachen.js'}'; console.log(JSON.stringify(WOERTER))"], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


if __name__ == "__main__":
    v = vorhanden() if (UI / "sprachen.js").exists() else {}
    fehlt = [x for x in noetig() if len(v.get(x, [])) != 2]
    print("\n".join(fehlt))
    print(f"{len(noetig())} Texte, {len(fehlt)} ohne Übersetzung", file=sys.stderr)
    sys.exit(bool(fehlt))
