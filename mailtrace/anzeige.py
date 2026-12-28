"""Eine Nachricht für das Fenster: geprüftes HTML, Einzelheiten, Zusammenhänge. Fremder Inhalt bleibt fremd."""
from __future__ import annotations

import base64
import html
import json
import re
from email import message_from_bytes

import nh3

from . import nachricht, suche
from .einlesen import anhangdaten
from .erkennung import kompakt
from .speicher import Bestand
from .woerter import zerlege

GEFAEHRLICH = set("exe com scr bat cmd ps1 vbs vbe js jse wsf wsh msi msp hta lnk pif cpl jar reg dll sys iso img vhd vhdx appx msix application gadget inf scf url docm xlsm pptm dotm xltm xlam one sh py".split())
STIL = {"color", "background-color", "font-weight", "font-style", "font-size", "font-family", "text-align", "text-decoration", "line-height", "padding", "padding-left", "padding-right", "padding-top", "padding-bottom",
        "margin", "margin-left", "margin-right", "margin-top", "margin-bottom", "border", "border-top", "border-bottom", "border-left", "border-right", "border-collapse", "border-color", "border-radius", "width", "max-width", "vertical-align", "white-space"}
MARKEN = set("a abbr b blockquote br caption center code col colgroup dd del div dl dt em font h1 h2 h3 h4 h5 h6 hr i img ins li ol p pre q s small span strike strong sub sup table tbody td tfoot th thead tr tt u ul".split())
KENNZEICHEN = re.compile(r"\b(?=[\w./-]*\d)[A-Za-z0-9]+(?:[-/.][A-Za-z0-9]+)+\b|\b[A-Z]{1,5}\d{4,}\b|\b\d{6,}\b")
HTML_CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; form-action 'none'; base-uri 'none'; frame-ancestors 'self'; sandbox"


def html_seite(b: Bestand, id: int, dunkel: bool = False) -> bytes:
    """Das HTML der Mail ohne Skripte, Formulare, Fremdbilder und anklickbare Verweise."""
    m = message_from_bytes(b.original(b.wert("SELECT sha FROM mail WHERE id=?", id)))
    teile, bilder, menge = [], {}, 0
    for t in nachricht.teile(m):
        if t.get_content_type() == "text/html" and not t.get_filename():
            teile.append(nachricht._rumpf(t))
        elif t.get("Content-ID") and t.get_content_type() in ("image/png", "image/jpeg", "image/gif", "image/webp", "image/bmp"):
            d = nachricht.anhangbytes(t)
            menge += len(d)
            if menge < 15 * 2**20:
                bilder[str(t.get("Content-ID")).strip().strip("<>")] = f"data:{t.get_content_type()};base64,{base64.b64encode(d).decode()}"

    def attribut(tag, name, wert):
        if name == "src":
            return bilder.get(wert[4:]) if wert.lower().startswith("cid:") else wert if re.match(r"data:image/(png|jpeg|gif|webp);base64,", wert) else None
        if name == "href":
            return None
        if name == "style" and re.search(r"url\s*\(|expression|@import|\\", wert, re.I):
            return None
        return wert
    quelle = "\n<hr>\n".join(teile)[:6_000_000]
    # Verweise behalten ihr Ziel sichtbar im Hinweistext, sind aber nicht anklickbar.
    quelle = re.sub(r"(<a\b[^>]*?)\shref\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", lambda x: f"{x[1]} title=\"{html.escape(html.unescape(x[2].strip(chr(34) + chr(39))), quote=True)}\"", quelle, flags=re.I)
    rein = nh3.clean(quelle, tags=MARKEN, clean_content_tags={"script", "style", "title", "head", "svg", "math", "template", "noscript", "object", "iframe", "textarea", "select"},
                     attributes={"*": {"style", "align", "valign", "title", "dir"}, "a": {"title"}, "img": {"src", "alt", "width", "height"}, "td": {"colspan", "rowspan", "width", "bgcolor"}, "th": {"colspan", "rowspan", "width", "bgcolor"},
                                 "table": {"width", "cellpadding", "cellspacing", "border", "bgcolor"}, "font": {"color", "size", "face"}, "ol": {"start"}},
                     attribute_filter=attribut, url_schemes={"data", "cid"}, link_rel=None, filter_style_properties=STIL, strip_comments=True)
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>html{{color-scheme:light;background:#fff}}body{{margin:20px 24px;font:15px/1.55 "Segoe UI",system-ui,sans-serif;color:#1c2024;overflow-wrap:anywhere}}'
            f'img{{max-width:100%;height:auto}}img:not([src]){{display:none}}table{{max-width:100%}}a{{text-decoration:underline;cursor:help}}blockquote{{margin:.6em 0;padding-left:1em;border-left:3px solid #c8ced4}}</style></head><body>{rein}</body></html>').encode("utf-8", "replace")


def fremdinhalte(roh_html: str) -> dict:
    """Was beim Öffnen nachgeladen worden wäre."""
    bilder = re.findall(r"<img\b[^>]*?\bsrc\s*=\s*[\"']?\s*(https?://[^\"'\s>]+)", roh_html, re.I)
    klein = [x for x in re.findall(r"<img\b[^>]*>", roh_html, re.I) if re.search(r"https?://", x) and re.search(r"(?:width|height)\s*[=:]\s*[\"']?\s*[01](?:px)?\b", x, re.I)]
    return {"bilder": len(bilder), "zaehlpixel": len(klein)}


def _verdacht(text: str, ziel: str) -> bool:
    """Der sichtbare Text nennt eine andere Adresse als das Ziel."""
    m = re.search(r"\b((?:[\w-]+\.)+[a-z]{2,})\b", text.lower())
    z = re.match(r"https?://(?:[^/@]*@)?([^/:?#]+)", ziel.lower())
    if not m or not z:
        return False
    return ".".join(m[1].split(".")[-2:]) != ".".join(z[1].split(".")[-2:])


def nachricht_fuers_fenster(b: Bestand, id: int, begriffe: list[dict] | None = None) -> dict | None:
    m = b.eins("SELECT * FROM mail WHERE id=?", id)
    if not m:
        return None
    m.pop("abdruck")
    m["maengel"] = json.loads(m["maengel"])
    m.pop("bezuege")
    i = b.eins("SELECT * FROM inhalt WHERE mail=?", id)
    # Die Abschnitte in der Reihenfolge der Mail; gespeichert sind sie nach Art getrennt.
    rest = {a: i[a] for a in ("eigen", "zitat", "signatur")}
    m["abschnitte"] = []
    for art, laenge in json.loads(i["teile"]):
        m["abschnitte"].append([art, rest[art][:laenge]])
        rest[art] = rest[art][laenge + 1:]
    m["leute"] = b.alle("SELECT rolle, name, adresse FROM adresse WHERE mail=?", id)
    m["anhaenge_liste"] = b.alle("SELECT id, nr, name, typ, endung, groesse, eingebettet, zustand, hinweis, length(text) zeichen FROM anhang WHERE mail=? ORDER BY nr", id)
    for a in m["anhaenge_liste"]:
        a["gefaehrlich"] = a["endung"] in GEFAEHRLICH or bool(re.search(r"\.(pdf|docx?|xlsx?|jpg|png|txt)\s*\.\w{2,4}$", a["name"], re.I) and a["endung"] in GEFAEHRLICH)
    m["fundorte"] = b.alle("SELECT q.name quelle, o.pfad ordner, d.pfad datei, f.stelle, f.labels, f.sha FROM fundort f JOIN ordner o ON o.id=f.ordner JOIN quelle q ON q.id=o.quelle JOIN datei d ON d.id=f.datei WHERE f.mail=? ORDER BY f.id", id)
    m["funde"] = b.alle("SELECT f.art, f.wert, f.norm, f.feld, f.methode, f.sicher, f.anhang, a.name datei FROM fund f LEFT JOIN anhang a ON a.id=f.anhang WHERE f.mail=? ORDER BY f.id LIMIT 400", id)
    roh = b.original(m["sha"])
    baum = message_from_bytes(roh)
    htm = "\n".join(nachricht._rumpf(t) for t in nachricht.teile(baum) if t.get_content_type() == "text/html" and not t.get_filename())
    m["hat_html"] = bool(htm)
    m["fremd"] = fremdinhalte(htm)
    links = nachricht.html_zu_text(htm)[1] if htm else [(u, u) for u in re.findall(r"https?://[^\s<>\"')\]]+", "\n".join(t for _, t in m["abschnitte"]))]
    m["links"] = [{"text": t, "ziel": z[:2000], "verdacht": _verdacht(t, z)} for z, t in dict.fromkeys(links) if re.match(r"https?:|mailto:", z, re.I)][:200]
    m["gespraech_liste"] = b.alle("SELECT id, betreff, von, von_name, gesendet, richtung, anhaenge, vorschau FROM mail WHERE gespraech=? ORDER BY gesendet='', gesendet, id LIMIT 300", m["gespraech"])
    m["fehlend"] = b.wert("SELECT count(*) FROM fehlend WHERE gespraech=?", m["gespraech"])
    m["fehlt_vorgaenger"] = bool(m["antwort_auf"] and b.wert("SELECT 1 FROM fehlend WHERE mid=?", m["antwort_auf"]))
    m["verwandt"] = verwandt(b, m)
    m["begriffe"] = begriffe or []
    m["fundstellen"] = suche.fundstellen(b, id, m["betreff"], begriffe) if begriffe else []
    m["zwilling"] = b.wert("SELECT count(*) FROM mail WHERE mid=? AND id<>?", m["mid"], id) if m["mid"] else 0
    return m


def verwandt(b: Bestand, m: dict) -> list[dict]:
    """Andere Gespräche, die zum selben Vorgang gehören könnten. Jede Zeile nennt ihren Grund.

    Gleiche Nummer gilt als belegter Zusammenhang, gleicher Betreff mit gleichen Beteiligten nur als Hinweis.
    Nummern, die in sehr vielen Mails stehen (etwa die eigene Kundennummer in jeder Fußzeile), zählen nicht.
    """
    aus: dict[int, dict] = {}
    nummern = {n: w for _, n, w in b.zeilen("SELECT art, norm, min(wert) FROM fund WHERE mail=? AND (art LIKE 'referenz:%' OR art='iban') GROUP BY art, norm LIMIT 40", m["id"])}
    # Nummern ohne „Nr.“ davor zählen, wenn eine andere Mail sie ausdrücklich als Nummer nennt.
    text = m["betreff"] + "\n" + "\n".join(t for a, t in m["abschnitte"] if a != "zitat")
    for w in list(dict.fromkeys(KENNZEICHEN.findall(text)))[:60]:
        if (n := kompakt(w)) not in nummern and len(n) >= 5 and b.wert("SELECT 1 FROM fund WHERE art LIKE 'referenz:%' AND norm=? AND sicher=1 LIMIT 1", n):
            nummern[n] = w
    for norm, wert in nummern.items():
        if len(norm) < 5:
            continue
        andere = {z[0] for z in b.zeilen("SELECT DISTINCT mail FROM fund WHERE norm=? AND (art LIKE 'referenz:%' OR art='iban') LIMIT 400", norm)}
        andere |= {z[0] for z in b.zeilen("SELECT rowid FROM volltext WHERE volltext MATCH ? LIMIT 400", '"' + " ".join(zerlege(wert)) + '"')}
        andere = {z[0] for z in b.zeilen(f"SELECT id FROM mail WHERE gespraech<>? AND id IN ({','.join('?' * len(andere))})", m["gespraech"], *andere)}
        if len(andere) <= 60:
            for i in andere:
                aus.setdefault(i, {"id": i, "gruende": [], "belegt": True})["gruende"].append({"art": "nummer", "wert": wert})
    if len(m["thema"]) >= 8:
        for i, in b.zeilen("SELECT DISTINCT x.id FROM mail x JOIN adresse a ON a.mail=x.id WHERE x.thema=? AND x.gespraech<>? AND x.liste=0 AND a.adresse<>'' AND a.adresse IN (SELECT adresse FROM adresse WHERE mail=?) "
                           "AND a.adresse NOT IN (SELECT value FROM json_each(coalesce((SELECT wert FROM einstellung WHERE id='eigene_adressen'),'[]'))) LIMIT 40", m["thema"], m["gespraech"], m["id"]):
            aus.setdefault(i, {"id": i, "gruende": [], "belegt": False})["gruende"].append({"art": "betreff"})
    if not aus:
        return []
    z = {r["id"]: r for r in b.alle(f"SELECT id, betreff, von, von_name, gesendet, gespraech FROM mail WHERE id IN ({','.join('?' * len(aus))})", *aus)}
    return sorted(({**z[i], **v} for i, v in aus.items()), key=lambda r: (not r["belegt"], r["gesendet"]))[:60]


def anhang(b: Bestand, aid: int) -> tuple[str, bytes] | None:
    a = b.eins("SELECT mail, nr, name FROM anhang WHERE id=?", aid)
    return (a["name"], anhangdaten(b, a["mail"]).get(a["nr"], b"")) if a else None
