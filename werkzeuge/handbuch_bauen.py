"""Baut Handbuch (drei Sprachen) und Projektunterlagen als HTML zum Ansehen, mit Kapitelmarken und eingebetteten Bildern.

  python werkzeuge/handbuch_bauen.py

Quelle sind docs/handbuch/{de,en,es}.md. [[Beschriftung]] steht dort immer deutsch und wird durch den Text ersetzt,
der in der jeweiligen Sprache wirklich auf dem Knopf steht. Fehlt er in ui/sprachen.js, bricht der Bau ab.
Dazu entstehen docs/MailTrace-Handbuch.md, -Manual-EN.md und -Manual-ES.md zum Lesen im Repository.
"""
import base64
import json
import re
import sys
from pathlib import Path

import markdown

WURZEL = Path(__file__).resolve().parent.parent
DOCS = WURZEL / "docs"
sys.path.insert(0, str(WURZEL))
from mailtrace import __version__, abfrage  # noqa: E402

UNTERLAGEN = [("Stand", "STAND.md"), ("Prüfbericht", "PRUEFBERICHT.md"), ("Erkennungsgüte", "ERKENNUNGSGUETE.md"), ("Architektur", "ARCHITEKTUR.md"), ("Marktvergleich", "MARKTVERGLEICH.md"),
              ("Soll-Ist-Abgleich", "SOLL_IST_V3.md"), ("Lizenzen", "LIZENZEN.md"), ("Logbuch", "LOGBUCH.md")]
STIL = """:root{color-scheme:light dark;--g:#eceeef;--b:#fbfbfa;--t:#1e2428;--l:#59636a;--r:#cbd0d3;--s:#c23c12}@media(prefers-color-scheme:dark){:root{--g:#171b1d;--b:#23292c;--t:#e8ebeb;--l:#a7b1b6;--r:#3a4347;--s:#ff7d52}}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--g);color:var(--t);font:17px/1.6 "Segoe UI",system-ui,sans-serif;display:grid;grid-template-columns:17rem minmax(0,1fr)}
nav{position:sticky;top:0;height:100vh;overflow:auto;padding:1.5rem 1rem;font-size:.92rem;border-right:1px solid var(--r)}nav a{display:block;color:var(--l);text-decoration:none;padding:.18rem .5rem;border-radius:.3rem}nav a.h1{color:var(--t);font-weight:650;margin-top:.8rem}nav a:hover{background:var(--b);color:var(--t)}
main{background:var(--b);padding:2rem clamp(1rem,4vw,4rem) 5rem;min-width:0}main>*{max-width:56rem}h1{font-size:1.9rem;line-height:1.2;margin:4rem 0 1rem;padding-top:1.5rem;border-top:.25rem solid var(--s)}h1:first-child{margin-top:0}h2{font-size:1.35rem;margin:2.2rem 0 .6rem}h3{margin:1.6rem 0 .4rem}
table{border-collapse:collapse;display:block;overflow-x:auto}td,th{border-top:1px solid var(--r);padding:.4rem .7rem;text-align:left;vertical-align:top}code{font-family:ui-monospace,Consolas,monospace;font-size:.9em;background:var(--g);padding:.1em .3em;border-radius:.25rem}pre{background:var(--g);padding:1rem;overflow:auto;border-radius:.4rem}pre code{padding:0}img{max-width:100%;border:1px solid var(--r);border-radius:.4rem}
@media(max-width:800px){body{display:block}nav{position:static;height:auto;border:0}}"""


def woerter() -> dict:
    s = (WURZEL / "mailtrace" / "ui" / "sprachen.js").read_text(encoding="utf-8")
    return {json.loads(k): json.loads(v) for k, v in re.findall(r'^  ("(?:[^"\\]|\\.)*"): (\["(?:[^"\\]|\\.)*", "(?:[^"\\]|\\.)*"\]),?$', s, re.M)}


def bild(m):
    return f'src="data:image/webp;base64,{base64.b64encode((DOCS / m[1]).read_bytes()).decode()}"'


def seite(ziel: str, titel: str, sprache: str, teile: list[tuple[str, str]]) -> None:
    nav, haupt = [], []
    for i, (name, text) in enumerate(teile):
        md = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"], extension_configs={"toc": {"slugify": lambda t, s, i=i: f"t{i}-" + re.sub(r"\W+", "-", t.lower()).strip("-")}})
        haupt.append(re.sub(r'src="(bilder/[^"]+)"', bild, md.convert(text)))
        for k in md.toc_tokens:
            nav.append(f'<a class="h1" href="#{k["id"]}">{name}</a>')
            nav += [f'<a href="#{u["id"]}">{u["name"]}</a>' for u in k["children"]]
    (DOCS / ziel).write_text(f'<!DOCTYPE html><html lang="{sprache}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{titel}</title><style>{STIL}</style></head><body><nav>{"".join(nav)}</nav><main>{"".join(haupt)}</main></body></html>', encoding="utf-8")


def pruefe_abfragen(text: str, sprache: str) -> None:
    """Jede Beispielabfrage im Handbuch muss die Suche auch verstehen."""
    kapitel = re.split(r"^## ", text, flags=re.M)[4]
    for a in re.findall(r"`([^`]+)`", kapitel):
        if a in ("heute", "gestern", "letzte-30", ">=2024-05", "today", "yesterday", "last-30", "hoy", "ayer", "ultimos-30") or a.endswith(":"):
            a = f"datum:{a}" if not a.endswith(":") else a + "1" if abfrage.FELDER[abfrage.ALIAS[a[:-1]]][0] in ("text", "person", "domain", "name") else ""
        if a:
            abfrage.lies(a)
    for zeile in re.findall(r"^\| `(hat|has|tiene|ist|is|es|beleg|evidence|prueba):` \| [^|]+ \| ([^|]+) \|", kapitel, re.M):
        for wert in zeile[1].split(":")[-1].split(","):
            abfrage.lies(f"{zeile[0]}:{wert.strip()}")


if __name__ == "__main__":
    W = woerter()
    for nr, (k, md, html, titel) in enumerate((("de", "MailTrace-Handbuch.md", "MailTrace-Handbuch.html", "Handbuch"), ("en", "MailTrace-Manual-EN.md", "MailTrace-Manual-EN.html", "Manual"), ("es", "MailTrace-Manual-ES.md", "MailTrace-Manual-ES.html", "Manual"))):
        t = (DOCS / "handbuch" / f"{k}.md").read_text(encoding="utf-8").replace("{FASSUNG}", __version__)
        t = re.sub(r"\[\[([^\]]+)\]\]", lambda m, nr=nr: f"**{m[1] if nr == 0 and (W[m[1]] or 1) else W[m[1]][nr - 1]}**", t)
        pruefe_abfragen(t, k)
        (DOCS / md).write_text(t, encoding="utf-8")
        seite(html, f"MailTrace: {titel}", k, [(titel, t)])
    seite("MailTrace-Unterlagen.html", "MailTrace: Stand, Prüfungen, Architektur", "de", [(n, (DOCS / d).read_text(encoding="utf-8")) for n, d in UNTERLAGEN])
