"""Macht aus den Markdown-Dateien eine HTML-Datei zum Ansehen, mit Kapitelmarken und eingebetteten Bildern."""
import base64
import re
from pathlib import Path

import markdown

DOCS = Path(__file__).resolve().parent.parent / "docs"
TEILE = [("Handbuch", "MailTrace-Handbuch.md"), ("Stand", "STAND.md"), ("Prüfbericht", "PRUEFBERICHT.md"), ("Architektur", "ARCHITEKTUR.md"), ("Logbuch", "LOGBUCH.md")]
STIL = """:root{color-scheme:light dark;--g:#eceeef;--b:#fbfbfa;--t:#1e2428;--l:#59636a;--r:#cbd0d3;--s:#c23c12}@media(prefers-color-scheme:dark){:root{--g:#171b1d;--b:#23292c;--t:#e8ebeb;--l:#a7b1b6;--r:#3a4347;--s:#ff7d52}}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--g);color:var(--t);font:17px/1.6 "Segoe UI",system-ui,sans-serif;display:grid;grid-template-columns:17rem minmax(0,1fr)}
nav{position:sticky;top:0;height:100vh;overflow:auto;padding:1.5rem 1rem;font-size:.92rem;border-right:1px solid var(--r)}nav a{display:block;color:var(--l);text-decoration:none;padding:.18rem .5rem;border-radius:.3rem}nav a.h1{color:var(--t);font-weight:650;margin-top:.8rem}nav a:hover{background:var(--b);color:var(--t)}
main{background:var(--b);padding:2rem clamp(1rem,4vw,4rem) 5rem;min-width:0}main>*{max-width:56rem}h1{font-size:1.9rem;line-height:1.2;margin:4rem 0 1rem;padding-top:1.5rem;border-top:.25rem solid var(--s)}h1:first-child{margin-top:0}h2{font-size:1.35rem;margin:2.2rem 0 .6rem}h3{margin:1.6rem 0 .4rem}
table{border-collapse:collapse;display:block;overflow-x:auto}td,th{border-top:1px solid var(--r);padding:.4rem .7rem;text-align:left;vertical-align:top}code{font-family:ui-monospace,Consolas,monospace;font-size:.9em;background:var(--g);padding:.1em .3em;border-radius:.25rem}pre{background:var(--g);padding:1rem;overflow:auto;border-radius:.4rem}pre code{padding:0}img{max-width:100%;border:1px solid var(--r);border-radius:.4rem}
@media(max-width:800px){body{display:block}nav{position:static;height:auto;border:0}}"""


def bild(m):
    d = (DOCS / m[1]).read_bytes()
    return f'src="data:image/webp;base64,{base64.b64encode(d).decode()}"'


nav, haupt = [], []
for i, (name, datei) in enumerate(TEILE):
    md = markdown.Markdown(extensions=["tables", "fenced_code", "toc"], extension_configs={"toc": {"slugify": lambda t, s, i=i: f"t{i}-" + re.sub(r"\W+", "-", t.lower()).strip("-")}})
    h = md.convert((DOCS / datei).read_text(encoding="utf-8"))
    haupt.append(re.sub(r'src="(bilder/[^"]+)"', bild, h))
    for k in md.toc_tokens:
        nav.append(f'<a class="h1" href="#{k["id"]}">{name}</a>')
        nav += [f'<a href="#{u["id"]}">{u["name"]}</a>' for u in k["children"]]
(DOCS / "MailTrace-Handbuch.html").write_text(f'<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MailTrace: Handbuch, Stand und Prüfbericht</title><style>{STIL}</style></head><body><nav>{"".join(nav)}</nav><main>{"".join(haupt)}</main></body></html>', encoding="utf-8")
