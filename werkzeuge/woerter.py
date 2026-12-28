"""Prüft die Übersetzungen: Jeder Text aus t('…'), mal(…) und den Namenslisten braucht Englisch und Spanisch."""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

UI = Path(__file__).resolve().parent.parent / "mailtrace" / "ui"


def noetig() -> list[str]:
    aus = []
    for f in ("kern", "suche", "liste", "lesen", "start", "ausgabe", "wissen", "praxistest"):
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
        for m in re.finditer(r"(?:const|let) (?:export )?(FELDNAMEN|WERTE|MODI|HINWEISE|ART|MAENGEL|FELD|ROLLE|ZUSTAND|AUSSAGE|STAND|WARUM|WIDER|LUECKE|KANTE|ENTSCHEID|URTEIL|G)\s*=\s*\{(.*?)\};", s, re.S):
            aus += re.findall(rf":\s*{q}", m[2])
        for m in re.finditer(rf"(?:name|info): {q}", s):
            aus.append(m[1])
        for m in re.finditer(rf"\bt\([^()']*\[?\{{([^{{}}]*)\}}\[", s):      # t({ a: 'Wort', b: 'Wort' }[x])
            aus += re.findall(rf":\s*{q}", m[1])
        for m in re.finditer(rf"\bt\([\w.]+ \|\| {q}\)", s):
            aus.append(m[1])
        for m in re.finditer(rf"\w+: \[{q}, '(?:minmax|[\d.]+rem)", s):       # Spalten
            aus.append(m[1])
        for m in re.finditer(rf"\b(?:haken|leer|n|tun|urteil|weg)\((?:[^()'\"]|'\w+'|\{{[^{{}}]*\}})*?{q}(?:, {q})?\)", s):
            aus += [x for x in m.groups() if x and " " in x or x and x[0].isupper()]
        for m in re.finditer(rf"suchzeile\({q}", s):
            aus.append(m[1])
        for m in re.finditer(rf"\['\w*', {q}, {q}\]", s):
            aus += [m[1], m[2]]
        for m in re.finditer(rf"\['(\w+)', {q}, [\w.]+(?:\.length)?, \w+\(a", s):
            aus.append(m[2])
        for m in re.finditer(rf"const (?:was|art) = \{{(.*?)\}}\[", s):
            aus += re.findall(rf":\s*{q}", m[1])
        if "Erfundene Beispielmails" in s:
            aus.append("Erfundene Beispielmails")
        for m in re.finditer(r"\[((?:'[^']+'(?:, )?)+)\]\.map\(x => el\('th'", s):
            aus += re.findall(q, m[1])
        for m in re.finditer(rf"\['[^'\]]*', {q}\]", s):
            aus.append(m[1])
        for m in re.finditer(rf"\[(?:true|false), {q}\]", s):
            aus.append(m[1])
        if f == "start":
            m = re.search(r"const p = \{(.*?)\}\[", s)
            aus += re.findall(rf":\s*{q}", m[1])
    fest = ["Schlüsselwort", "Prüfziffer", "Währung", "Fristwort", "Schreibweise", "Bild: Dafür ist Texterkennung nötig.", "Dieses Dateiformat kann MailTrace nicht lesen.", "Eingescannt: Das PDF enthält nur Bilder. Dafür ist Texterkennung nötig.", "Das PDF ist mit einem Passwort geschützt.",
            "Das PDF ist beschädigt.", "Das Dokument ist beschädigt.", "Das Dokument enthält keinen Text.", "Archiv: Nur die Dateinamen darin sind durchsuchbar.", "Das Passwort stimmt nicht.", "Das schließende Anführungszeichen fehlt.", "Hier wird eine Klammer geöffnet, aber nicht geschlossen.", "Hier fehlt ein Suchwort."]
    aus += servertexte()
    raus = {"hinweis", "bestaetigt", "teils", "nein", "Praxistest.md", "HTML", "Markdown", "groesse", "Deutsch", "English", "Español", "", "n", "="}
    return [x for x in dict.fromkeys(aus + fest) if x not in raus and re.search(r"[A-Za-zÄÖÜäöü]{2}", x)]


def servertexte() -> list[str]:
    """Alle Meldungen des Programms: MailFehler, satz(), gemeldete Probleme, Hinweise zu Anhängen und Antworten des Servers."""
    aus = []
    for f in sorted(UI.parent.glob("*.py")):
        if f.stem in ("beispiel", "diagnose", "bericht"):
            continue            # Berichte bringen ihre drei Sprachen selbst mit
        for k in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(k, ast.Call):
                name = getattr(k.func, "id", getattr(k.func, "attr", ""))
                stelle = {"MailFehler": 0, "AbfrageFehler": 0, "FalschesPasswort": 0, "satz": 0, "_text": 1, "_problem": 4}.get(name)
                if stelle is not None and len(k.args) > stelle and isinstance(k.args[stelle], ast.Constant) and isinstance(k.args[stelle].value, str):
                    aus.append(k.args[stelle].value)
                assert not (stelle == 0 and k.args and isinstance(k.args[0], ast.JoinedStr)), f"{f.name}:{k.lineno}: Meldung mit f-Zeichenkette lässt sich nicht übersetzen"
            elif isinstance(k, ast.Dict):
                aus += [v.value for s, v in zip(k.keys, k.values) if isinstance(s, ast.Constant) and s.value == "fehler" and isinstance(v, ast.Constant) and isinstance(v.value, str)]
            elif isinstance(k, ast.Assign) and any(getattr(t, "id", "") == "FREMD" for t in k.targets):
                aus += [v.value for v in k.value.values]
            elif isinstance(k, ast.Return) and isinstance(k.value, ast.Tuple) and f.stem == "auslesen":
                aus += [x.value for x in k.value.elts[1:2] if isinstance(x, ast.Constant) and isinstance(x.value, str)]
            elif isinstance(k, ast.BoolOp) and f.stem == "arbeit" or isinstance(k, ast.IfExp):
                aus += [x.value for x in ast.walk(k) if isinstance(x, ast.Constant) and isinstance(x.value, str) and x.value.endswith(".") and " " in x.value and f.stem in ("arbeit", "auslesen")]
    return aus


def vorhanden() -> dict:
    r = subprocess.run(["node", "--input-type=module", "-e", f"import {{WOERTER}} from '{UI / 'sprachen.js'}'; console.log(JSON.stringify(WOERTER))"], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


if __name__ == "__main__":
    v = vorhanden() if (UI / "sprachen.js").exists() else {}
    fehlt = [x for x in noetig() if len(v.get(x, [])) != 2]
    print("\n".join(fehlt))
    print(f"{len(noetig())} Texte, {len(fehlt)} ohne Übersetzung", file=sys.stderr)
    sys.exit(bool(fehlt))
