"""Berichte aus einer Vorgangsakte: Markdown, HTML, PDF, JSON, CSV. Auf Wunsch pseudonymisiert oder mit Passwort.

Jede Aussage trägt die Nummer ihrer Quelle; das Quellenverzeichnis nennt Mail, Kennung und Prüfsumme des Originals.
Der Passwortschutz folgt dem Baustein „HTML-Datei, die sich im Browser entschlüsselt“ aus MEIN-AKTENSCHRANK
(archivwerkzeug/notfall.py, Commit 0fbd678): PBKDF2-SHA256 mit 600.000 Runden, AES-256-GCM, Web Crypto.
"""
from __future__ import annotations

import base64
import csv
import datetime as dt
import hashlib
import html
import io
import json
import os
import re
import unicodedata

from . import MailFehler, akte
from .speicher import Bestand

RUNDEN = 600_000
W = {
    "de": {"akte": "Vorgangsakte", "kurz": "{0} Mails von {1} Beteiligten, {2} bis {3}.", "stichtag": "Stand zum {0}. Später Geschriebenes ist nicht berücksichtigt ({1} Mails).", "maschinell": "Zusagen, Entscheidungen und Widersprüche hat MailTrace mit Regeln im Text erkannt. Sie sind Hinweise, solange sie nicht als bestätigt gekennzeichnet sind. „Offen“ heißt: Im Bestand steht kein Vollzug.",
           "offen_datei": "Diese Datei ist nicht verschlüsselt. Wer sie hat, kann sie lesen.", "pseudo": "Pseudonymisiert: Namen, Mailadressen, Firmen und Nummern sind ersetzt, Straßen, Orte, Tage und Beträge nicht. Aus dem Zusammenhang können Personen erkennbar bleiben. Bitte vor der Weitergabe durchlesen.", "leute": "Beteiligte", "verlauf": "Verlauf", "aussagen": "Zusagen, Bitten, Entscheidungen",
           "wider": "Mögliche Widersprüche", "dok": "Dokumente", "nummern": "Nummern und Kennzeichen", "termine": "Im Text genannte Tage", "luecken": "Lücken", "notizen": "Eigene Notizen", "quellen": "Quellen", "datum": "Datum", "von": "Von", "betreff": "Betreff", "quelle": "Quelle", "art": "Art", "satz": "Wortlaut", "frist": "Frist", "stand": "Stand", "name": "Name", "adresse": "Adresse", "mails": "Mails", "gegen": "steht gegen",
           "zusage": "Zusage", "bitte": "Bitte", "entscheidung": "Entscheidung", "widerruf": "Widerruf, Änderung", "erledigt": "Vollzug", "offen": "offen", "erfuellt": "erfüllt", "beantwortet": "beantwortet", "zugesagt": "zugesagt", "widerrufen": "widerrufen", "verschoben": "verschoben", "bestaetigt": "bestätigt", "verworfen": "verworfen", "hinweis": "Hinweis", "belegt": "belegt",
           "fehlend": "Erwähnte Mails, die im Bestand fehlen: {0}", "unlesbar": "Nicht lesbare Anhänge: {0}", "ohne_anhang": "Die Mail kündigt einen Anhang an, enthält aber keinen", "ohne_datum": "Die Mail hat kein lesbares Datum", "fassung": "ändert {0}", "erzeugt": "Erzeugt am {0} mit MailTrace {1}.", "text": "Volltext der Mails", "zeit": "Zeiten in UTC",
           "geschuetzt": "Geschützte Datei", "passwort": "Passwort", "oeffnen": "Öffnen", "falsch": "Das Passwort stimmt nicht.", "laden": "Datei speichern", "alt": "Dieser Browser kann die Datei nicht entschlüsseln. Bitte einen aktuellen Browser nehmen."},
    "en": {"akte": "Matter file", "kurz": "{0} emails from {1} people, {2} to {3}.", "stichtag": "As of {0}. Later emails are not considered ({1} emails).", "maschinell": "MailTrace recognised commitments, decisions and contradictions in the text by rules. They are hints unless marked as confirmed. “Open” means: this archive contains no completion.",
           "offen_datei": "This file is not encrypted. Anyone who has it can read it.", "pseudo": "Pseudonymised: names, email addresses, companies and numbers are replaced; streets, places, dates and amounts are not. People may remain recognisable from context. Please read it before passing it on.", "leute": "People", "verlauf": "Timeline", "aussagen": "Commitments, requests, decisions",
           "wider": "Possible contradictions", "dok": "Documents", "nummern": "Numbers and identifiers", "termine": "Dates mentioned in the text", "luecken": "Gaps", "notizen": "Own notes", "quellen": "Sources", "datum": "Date", "von": "From", "betreff": "Subject", "quelle": "Source", "art": "Type", "satz": "Wording", "frist": "Due", "stand": "Status", "name": "Name", "adresse": "Address", "mails": "Emails", "gegen": "contradicts",
           "zusage": "Commitment", "bitte": "Request", "entscheidung": "Decision", "widerruf": "Withdrawal, change", "erledigt": "Completion", "offen": "open", "erfuellt": "fulfilled", "beantwortet": "answered", "zugesagt": "promised", "widerrufen": "withdrawn", "verschoben": "postponed", "bestaetigt": "confirmed", "verworfen": "rejected", "hinweis": "hint", "belegt": "documented",
           "fehlend": "Mentioned emails missing from the archive: {0}", "unlesbar": "Unreadable attachments: {0}", "ohne_anhang": "The email announces an attachment but has none", "ohne_datum": "The email has no readable date", "fassung": "changes {0}", "erzeugt": "Created on {0} with MailTrace {1}.", "text": "Full text of the emails", "zeit": "Times in UTC",
           "geschuetzt": "Protected file", "passwort": "Password", "oeffnen": "Open", "falsch": "The password is wrong.", "laden": "Save file", "alt": "This browser cannot decrypt the file. Please use a current browser."},
    "es": {"akte": "Expediente", "kurz": "{0} correos de {1} personas, del {2} al {3}.", "stichtag": "Estado al {0}. Lo escrito después no se tiene en cuenta ({1} correos).", "maschinell": "MailTrace ha reconocido compromisos, decisiones y contradicciones en el texto mediante reglas. Son indicios mientras no figuren como confirmados. «Pendiente» significa: en este archivo no consta el cumplimiento.",
           "offen_datei": "Este archivo no está cifrado. Quien lo tenga puede leerlo.", "pseudo": "Seudonimizado: nombres, direcciones de correo, empresas y números están sustituidos; calles, lugares, fechas e importes no. Las personas pueden seguir siendo reconocibles por el contexto. Léalo antes de entregarlo.", "leute": "Personas", "verlauf": "Cronología", "aussagen": "Compromisos, peticiones, decisiones",
           "wider": "Posibles contradicciones", "dok": "Documentos", "nummern": "Números e identificadores", "termine": "Fechas mencionadas en el texto", "luecken": "Lagunas", "notizen": "Notas propias", "quellen": "Fuentes", "datum": "Fecha", "von": "De", "betreff": "Asunto", "quelle": "Fuente", "art": "Tipo", "satz": "Texto literal", "frist": "Plazo", "stand": "Estado", "name": "Nombre", "adresse": "Dirección", "mails": "Correos", "gegen": "contradice",
           "zusage": "Compromiso", "bitte": "Petición", "entscheidung": "Decisión", "widerruf": "Retirada, cambio", "erledigt": "Cumplimiento", "offen": "pendiente", "erfuellt": "cumplido", "beantwortet": "respondido", "zugesagt": "prometido", "widerrufen": "retirado", "verschoben": "aplazado", "bestaetigt": "confirmado", "verworfen": "descartado", "hinweis": "indicio", "belegt": "probado",
           "fehlend": "Correos mencionados que faltan: {0}", "unlesbar": "Adjuntos no legibles: {0}", "ohne_anhang": "El correo anuncia un adjunto, pero no contiene ninguno", "ohne_datum": "El correo no tiene fecha legible", "fassung": "modifica {0}", "erzeugt": "Creado el {0} con MailTrace {1}.", "text": "Texto completo de los correos", "zeit": "Horas en UTC",
           "geschuetzt": "Archivo protegido", "passwort": "Contraseña", "oeffnen": "Abrir", "falsch": "La contraseña no es correcta.", "laden": "Guardar archivo", "alt": "Este navegador no puede descifrar el archivo. Utilice un navegador actual."},
}


class Pseudonym:
    """Ersetzt Namen, Adressen, Firmen und Nummern überall gleich: Person 1, Firma 1, Nummer 1."""

    def __init__(self, b: Bestand, ids: list[int]):
        p = ",".join("?" * len(ids))
        ersatz: dict[str, str] = {}
        leute: dict[str, str] = {}
        for n, a in b.zeilen(f"SELECT DISTINCT name, adresse FROM adresse WHERE mail IN ({p}) ORDER BY adresse", *ids):
            wer = leute.setdefault(a or n, f"Person {len(leute) + 1}")
            if a:
                ersatz[a] = wer
            if n:
                ersatz[n] = wer
                for t in re.findall(r"[^\W\d_]{3,}", n):
                    ersatz.setdefault(t, wer)
        firmen: dict[str, str] = {}
        for (d,) in b.zeilen(f"SELECT DISTINCT domain FROM adresse WHERE domain<>'' AND mail IN ({p}) ORDER BY domain", *ids):
            if d not in akte.wissen.FREIE:
                f = firmen.setdefault(d, f"Firma {len(firmen) + 1}")
                ersatz[d] = f
                for t in re.findall(r"[^\W\d_]{5,}", d.rsplit(".", 1)[0]):
                    # „gutachten“ in gutachten-ott.de ist ein gewöhnliches Wort, wenn auch andere es schreiben.
                    if b.wert("SELECT count(DISTINCT m.domain) FROM volltext v JOIN mail m ON m.id=v.rowid WHERE volltext MATCH ? AND m.domain<>?", f'{{betreff eigen}} : "{t.lower()}"', d) < 1:
                        ersatz.setdefault(t, f)
        nummern: dict[str, str] = {}
        for w, n in b.zeilen(f"SELECT DISTINCT wert, norm FROM fund WHERE (art LIKE 'referenz:%' OR art IN ('iban','kennzeichen')) AND mail IN ({p}) ORDER BY norm", *ids):
            ersatz[w] = nummern.setdefault(n, f"Nummer {len(nummern) + 1}")
        self.karte = {k.lower(): v for k, v in ersatz.items() if len(k) >= 3}
        teile = sorted(map(re.escape, self.karte), key=len, reverse=True)
        self.muster = re.compile(r"(?<![^\W_])(?:" + "|".join(teile) + r")(?:s|en)?(?![^\W_])", re.I) if teile else None
        self.rest = re.compile(r"\S+@\S+|(?:https?://|www\.)\S+|(?<!\w)(?:\+|00)\d[\d /().-]{6,}\d|\b0\d{2,5}[ /-]?\d[\d -]{4,}\d")

    def __call__(self, t: str) -> str:
        def um(m):
            w = m[0].lower()
            return self.karte.get(w) or self.karte.get(re.sub(r"(?:s|en)$", "", w)) or "…"
        t = self.muster.sub(um, t or "") if self.muster else t or ""
        t = self.rest.sub("…", t)
        return re.sub(r"\b((?:Person|Firma) \d+)(?: \1)+\b", r"\1", t)


def bloecke(b: Bestand, vid: int, sprache: str = "de", tag: str = "", pseudonym: bool = False, volltext: bool = False, geschuetzt: bool = False) -> tuple[str, list, dict]:
    w = W.get(sprache, W["de"])
    a = akte.akte(b, vid, tag)
    if not a["mails_liste"]:
        raise MailFehler("Zu diesem Stichtag gibt es in diesem Vorgang noch keine Mail.")
    ids = [m["id"] for m in a["mails_liste"]]
    um = Pseudonym(b, ids) if pseudonym else (lambda t: t or "")
    q = {m: f"[{i}]" for i, m in enumerate(ids, 1)}

    def d(iso):
        return iso[:10] if iso else "–"

    def f(k, *werte):
        t = w[k]
        for i, x in enumerate(werte):
            t = t.replace("{%d}" % i, str(x))
        return t
    wer = {m["id"]: um(m["von_name"] or m["von"]) for m in a["mails_liste"]}
    from . import __version__
    titel = um(a["titel"])
    aus = [("h1", f"{w['akte']}: {titel}"), ("p", f("kurz", len(ids), sum(1 for x in a["beteiligte"]), d(a["mails_liste"][0]["gesendet"]), d(a["mails_liste"][-1]["gesendet"])) + (" " + ", ".join(map(um, a["worte"])) if a["worte"] else ""))]
    aus += [("hinweis", t) for t in ([f("stichtag", tag, a["spaeter"])] if tag else []) + [w["maschinell"]] + ([w["pseudo"]] if pseudonym else []) + ([] if geschuetzt else [w["offen_datei"]])]
    aus += [("h2", w["leute"]), ("tabelle", [w["name"], w["adresse"], w["mails"]], [[um(x["name"]) or "–", "–" if pseudonym else x["adresse"], x["mails"]] for x in a["beteiligte"]])]
    aus += [("h2", w["verlauf"]), ("tabelle", [w["datum"], w["von"], w["betreff"], w["quelle"]], [[d(m["gesendet"]), wer[m["id"]], um(m["betreff"]) or "–", q[m["id"]]] for m in a["mails_liste"]])]
    gut = [x for x in a["aussagen"] if x["status"] != "verworfen"]
    if gut:
        aus += [("h2", w["aussagen"]), ("tabelle", [w["datum"], w["art"], w["von"], w["satz"], w["frist"], w["stand"], w["quelle"]],
                                        [[d(x["gesendet"]), w[x["art"]], wer[x["mail"]], um(x["text"]), x["frist"] or "–", ", ".join(filter(None, (w.get(x["stand"], ""), w["bestaetigt"] if x["status"] == "bestaetigt" else w["hinweis"]))) + (f" {q[x['durch']]}" if x["durch"] in q else ""), q[x["mail"]]] for x in gut])]
    wid = [x for x in a["widersprueche"] if x["status"] != "verworfen"]
    if wid:
        aus += [("h2", w["wider"]), ("liste", [f"„{um(x['text_a'])}“ {q[x['a']]} {w['gegen']} „{um(x['text_b'])}“ {q[x['b']]} ({w[x['status']]})" for x in wid])]
    if a["dokumente"]:
        aus += [("h2", w["dok"]), ("tabelle", [w["name"], w["datum"], w["von"], w["quelle"]], [[um(x["name"]) + (f" ({f('fassung', um(x['aeltere']['name']) + ' ' + q.get(x['aeltere']['mail'], ''))})" if x.get("aeltere") else ""), d(x["gesendet"]), wer[x["mail"]], " ".join(q[m] for m in x["mails"])] for x in a["dokumente"]])]
    if a["nummern"]:
        aus += [("h2", w["nummern"]), ("liste", [f"{um(x['wert'])} ({x['mails']} {w['mails']})" for x in a["nummern"][:25]])]
    if a["termine"]:
        aus += [("h2", w["termine"]), ("liste", [f"{x['tag']}{' (?)' if not x['sicher'] else ''}: {um(x['satz'])} {q[x['mail']]}" for x in a["termine"][:60]])]
    if a["luecken"]:
        aus += [("h2", w["luecken"]), ("liste", [f(x["art"], x["anzahl"]) + " " + q.get(x["mail"], "") for x in a["luecken"]])]
    if a["notizen"]:
        aus += [("h2", w["notizen"]), ("liste", [um(x["text"]) + f" ({x['zeit'][:10]}) " + q.get(x["mail"], "") for x in a["notizen"]])]
    if volltext:
        aus.append(("h2", w["text"]))
        for m in a["mails_liste"]:
            aus += [("h3", f"{q[m['id']]} {d(m['gesendet'])} {wer[m['id']]}: {um(m['betreff'])}"), ("text", um(b.inhalt(m["id"])["eigen"]).strip() or "–")]
    quellen = []
    for m in a["mails_liste"]:
        z = b.eins("SELECT mid, sha FROM mail WHERE id=?", m["id"])
        quellen.append(f"{q[m['id']]} {(m['gesendet'] or '–').replace('T', ' ').replace('Z', '')}, {wer[m['id']]}: {um(m['betreff'])}" + ("" if pseudonym else f". Message-ID {z['mid'] or '–'}, SHA-256 {z['sha']}"))
    aus += [("h2", w["quellen"]), ("p", w["zeit"] + "."), ("liste", quellen), ("p", f("erzeugt", dt.date.today().isoformat(), __version__))]
    # Dieselben Angaben für andere Programme
    roh = {"titel": titel, "stichtag": tag or None, "pseudonymisiert": pseudonym, "beteiligte": [{"name": um(x["name"]), **({} if pseudonym else {"adresse": x["adresse"]}), "mails": x["mails"], "ich": x["ich"]} for x in a["beteiligte"]],
           "mails": [{"quelle": i, "gesendet": m["gesendet"], "von": wer[m["id"]], "betreff": um(m["betreff"]), "zuordnung": m["status"], **({} if pseudonym else dict(zip(("message_id", "sha256"), b.zeilen("SELECT mid, sha FROM mail WHERE id=?", m["id"])[0])))} for i, m in enumerate(a["mails_liste"], 1)],
           "aussagen": [{"quelle": ids.index(x["mail"]) + 1, "art": x["art"], "text": um(x["text"]), "frist": x["frist"], "stand": x["stand"], "status": x["status"], "regel": x["regel"], "durch": ids.index(x["durch"]) + 1 if x["durch"] in q else None} for x in gut],
           "beziehungen": [{"a": ids.index(k["a"]) + 1, "b": ids.index(k["b"]) + 1, "art": k["art"], "wert": um(k["wert"]), "status": k["status"]} for k in a["netz"]],
           "widersprueche": [{"a": ids.index(x["a"]) + 1, "b": ids.index(x["b"]) + 1, "art": x["art"], "text_a": um(x["text_a"]), "text_b": um(x["text_b"]), "status": x["status"]} for x in wid],
           "termine": [{"tag": x["tag"], "art": x["art"], "satz": um(x["satz"]), "quelle": ids.index(x["mail"]) + 1} for x in a["termine"]], "notizen": [{"text": um(x["text"]), "zeit": x["zeit"]} for x in a["notizen"]]}
    return titel, aus, roh


# ---------------------------------------------------------------- Formate
def markdown(teile) -> str:
    def e(t):
        return re.sub(r"([\\`*_\[\]<>|#])", r"\\\1", re.sub(r"\s+", " ", str(t)))
    aus = []
    for art, *x in teile:
        if art in ("h1", "h2", "h3"):
            aus.append("#" * int(art[1]) + " " + e(x[0]))
        elif art == "hinweis":
            aus.append("> " + e(x[0]))
        elif art == "liste":
            aus.append("\n".join("- " + e(t) for t in x[0]))
        elif art == "tabelle":
            aus.append("\n".join(["| " + " | ".join(map(e, x[0])) + " |", "|" + "---|" * len(x[0]), *("| " + " | ".join(map(e, z)) + " |" for z in x[1])]))
        elif art == "text":
            aus.append("\n".join("    " + z for z in str(x[0]).splitlines()))
        else:
            aus.append(e(x[0]))
    return "\n\n".join(aus) + "\n"


STIL = "body{font:16px/1.55 'Segoe UI',system-ui,sans-serif;color:#1e2428;background:#fff;max-width:62rem;margin:2rem auto;padding:0 1.2rem}h1{font-size:1.7rem;line-height:1.25}h2{font-size:1.2rem;margin-top:2rem}h3{font-size:1rem;margin-top:1.4rem}table{border-collapse:collapse;width:100%}td,th{border-top:1px solid #cbd0d3;padding:.4rem .5rem;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{color:#59636a;font-weight:600}.hinweis{border-left:4px solid #8a5300;padding:.2rem .8rem;color:#59636a}pre{white-space:pre-wrap;font:inherit;border-left:3px solid #cbd0d3;padding-left:.9rem}li{overflow-wrap:anywhere;margin:.3rem 0}@media print{body{margin:0;max-width:none;font-size:11pt}tr{break-inside:avoid}}"


def html_seite(titel: str, teile, sprache: str) -> str:
    e = html.escape
    aus = []
    for art, *x in teile:
        if art in ("h1", "h2", "h3"):
            aus.append(f"<{art}>{e(x[0])}</{art}>")
        elif art == "hinweis":
            aus.append(f'<p class="hinweis">{e(x[0])}</p>')
        elif art == "liste":
            aus.append("<ul>" + "".join(f"<li>{e(str(t))}</li>" for t in x[0]) + "</ul>")
        elif art == "tabelle":
            aus.append("<table><thead><tr>" + "".join(f"<th>{e(t)}</th>" for t in x[0]) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{e(str(t))}</td>" for t in z) + "</tr>" for z in x[1]) + "</tbody></table>")
        elif art == "text":
            aus.append(f"<pre>{e(x[0])}</pre>")
        else:
            aus.append(f"<p>{e(x[0])}</p>")
    return f'<!DOCTYPE html><html lang="{sprache}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>{e(titel)}</title><style>{STIL}</style></head><body>{"".join(aus)}</body></html>'


def pdf(teile) -> bytes:
    """PDF mit den Standardschriften, erzeugt mit pdfium. Zeichen außerhalb westeuropäischer Schrift werden ersetzt."""
    import ctypes

    import pypdfium2 as pdfium
    import pypdfium2.raw as c
    B, H, RAND = 595.0, 842.0, 54.0
    dok = c.FPDF_CreateNewDocument()
    schrift = {k: c.FPDFText_LoadStandardFont(dok, n) for k, n in ((0, b"Helvetica"), (1, b"Helvetica-Bold"))}
    breiten: dict = {}

    def breite(t, fett, gr):
        s = 0.0
        for z in t:
            if (z, fett) not in breiten:
                w = ctypes.c_float()
                o = c.FPDFPageObj_CreateTextObj(dok, schrift[fett], 100.0)
                p = (z + "\0").encode("utf-16-le")
                c.FPDFText_SetText(o, ctypes.cast(ctypes.create_string_buffer(p), ctypes.POINTER(c.FPDF_WCHAR)))
                l, u, r, ob = (ctypes.c_float() for _ in range(4))
                c.FPDFPageObj_GetBounds(o, l, u, r, ob)
                c.FPDFFont_GetGlyphWidth(schrift[fett], ord(z), 100.0, w)
                breiten[z, fett] = w.value / 100 if w.value else 0.56 if z.strip() else 0.278
                c.FPDFPageObj_Destroy(o)
            s += breiten[z, fett]
        return s * gr
    seite, y, seiten = [None], [0.0], []

    def neu():
        if seite[0]:
            c.FPDFPage_GenerateContent(seite[0])
            c.FPDF_ClosePage(seite[0])
        seite[0] = c.FPDFPage_New(dok, len(seiten), B, H)
        seiten.append(1)
        y[0] = H - RAND
        schreibe(str(len(seiten)), B - RAND - 10, 30, 8, 0, 110)

    def sauber(t):
        t = unicodedata.normalize("NFC", re.sub(r"[\t\u00a0]", " ", str(t))).translate({0x201E: '"', 0x201C: '"', 0x201D: '"', 0x2019: "'", 0x2013: "-", 0x2014: "-", 0x2026: "...", 0x2192: "->", 0x2022: "-", 0x20AC: "EUR"})
        return "".join(z if z == "\n" or z.encode("latin-1", "ignore") else "?" for z in t)

    def schreibe(t, x, yy, gr, fett=0, grau=30):
        if not t.strip():
            return
        o = c.FPDFPageObj_CreateTextObj(dok, schrift[fett], gr)
        p = (t + "\0").encode("utf-16-le")
        c.FPDFText_SetText(o, ctypes.cast(ctypes.create_string_buffer(p), ctypes.POINTER(c.FPDF_WCHAR)))
        c.FPDFPageObj_SetFillColor(o, grau, grau, grau, 255)
        c.FPDFPageObj_Transform(o, 1, 0, 0, 1, x, yy)
        c.FPDFPage_InsertObject(seite[0], o)

    def umbruch(t, platz, gr, fett=0):
        aus = []
        for absatz in sauber(t).split("\n"):
            z = ""
            for wort in absatz.split(" "):
                while breite(wort, fett, gr) > platz:          # überlange Wörter wie Prüfsummen teilen
                    n = len(wort)
                    while n > 1 and breite(wort[:n], fett, gr) > platz - (breite(z + " ", fett, gr) if z else 0):
                        n -= 1
                    if n <= 1 and z:
                        aus.append(z)
                        z = ""
                        continue
                    aus.append((z + " " if z else "") + wort[:n])
                    z, wort = "", wort[n:]
                if z and breite(z + " " + wort, fett, gr) > platz:
                    aus.append(z)
                    z = wort
                else:
                    z = f"{z} {wort}" if z else wort
            aus.append(z)
        return aus

    def block(t, gr, x=RAND, platz=B - 2 * RAND, fett=0, grau=30, davor=0.0, danach=4.0, vorn=""):
        y[0] -= davor
        for i, z in enumerate(umbruch(t, platz, gr, fett)):
            if y[0] - gr * 1.4 < RAND:
                neu()
            y[0] -= gr * 1.4
            if vorn and not i:
                schreibe(vorn, x - 10, y[0], gr)
            schreibe(z, x, y[0], gr, fett, grau)
        y[0] -= danach
    neu()
    for art, *x in teile:
        if art == "h1":
            block(x[0], 17, fett=1, danach=8)
        elif art in ("h2", "h3"):
            if y[0] < RAND + 70:
                neu()
            block(x[0], 12.5 if art == "h2" else 10.5, fett=1, davor=10, danach=4)
        elif art == "hinweis":
            block(x[0], 9, x=RAND + 10, platz=B - 2 * RAND - 10, grau=90)
        elif art == "liste":
            for t in x[0]:
                block(t, 9.5, x=RAND + 12, platz=B - 2 * RAND - 12, vorn="-", danach=2)
        elif art == "text":
            block(x[0], 9.5, x=RAND + 10, platz=B - 2 * RAND - 10)
        elif art == "tabelle":
            kopf, zeilen = x
            laenge = [max(4, min(46, max((len(str(z[i])) for z in [kopf, *zeilen]), default=4))) for i in range(len(kopf))]
            mindest = [max((breite(wo, 1, 8.5) for z in [kopf, *zeilen] for wo in sauber(z[i]).split() if len(wo) <= 13), default=0) + 8 for i in range(len(kopf))]
            rest = B - 2 * RAND - sum(mindest)
            sp = [m + rest * n / sum(laenge) for m, n in zip(mindest, laenge)]
            for nr, z in enumerate([kopf, *zeilen]):
                fett = int(nr == 0)
                felder = [umbruch(t, sp[i] - 6, 8.5, fett) for i, t in enumerate(z)]
                hoch = max(map(len, felder))
                ab = 0
                while ab < hoch:
                    frei = int((y[0] - RAND - 4) / 11.6)
                    if frei < min(3, hoch - ab):
                        neu()
                        continue
                    stueck = min(frei, hoch - ab)
                    xx = RAND
                    for i, fe in enumerate(felder):
                        for k, t in enumerate(fe[ab:ab + stueck]):
                            schreibe(t, xx, y[0] - 11.6 * (k + 1), 8.5, fett, 90 if fett else 30)
                        xx += sp[i]
                    y[0] -= 11.6 * stueck + 3
                    ab += stueck
                lin = c.FPDFPageObj_CreateNewPath(RAND, y[0] - 1)
                c.FPDFPath_LineTo(lin, B - RAND, y[0] - 1)
                c.FPDFPageObj_SetStrokeColor(lin, 205, 210, 213, 255)
                c.FPDFPageObj_SetStrokeWidth(lin, 0.5)
                c.FPDFPath_SetDrawMode(lin, 0, True)
                c.FPDFPage_InsertObject(seite[0], lin)
            y[0] -= 6
        else:
            block(x[0], 10)
    c.FPDFPage_GenerateContent(seite[0])
    c.FPDF_ClosePage(seite[0])
    for s in schrift.values():
        c.FPDFFont_Close(s)
    aus = io.BytesIO()
    pdfium.PdfDocument(dok).save(aus)
    return aus.getvalue()


def zelle(t) -> str:
    """Tabellenprogramme dürfen fremden Text nicht als Formel ausführen."""
    t = "" if t is None else str(t)
    return "'" + t if t[:1] in "=+-@\t\r" and t else t


def erstelle(b: Bestand, d: dict) -> tuple[str, bytes, str]:
    """(Dateiname, Inhalt, Typ) für einen Vorgang."""
    form, sprache = d.get("format", "html"), d.get("sprache", "de")
    titel, teile, roh = bloecke(b, int(d["id"]), sprache, d.get("stichtag") or "", bool(d.get("pseudonym")), bool(d.get("volltext")), bool(d.get("passwort")))
    name = re.sub(r"[^\w -]", "", titel)[:60].strip() or "Vorgang"
    if form == "md":
        return name + ".md", markdown(teile).encode("utf-8"), "text/markdown; charset=utf-8"
    if form == "html":
        return name + ".html", html_seite(titel, teile, sprache).encode("utf-8"), "text/html; charset=utf-8"
    if form == "pdf":
        return name + ".pdf", pdf(teile), "application/pdf"
    if form == "json":
        return name + ".json", json.dumps({"programm": "mailtrace", "format": 1, "hinweis": W.get(sprache, W["de"])["maschinell"], **roh}, ensure_ascii=False, indent=1).encode("utf-8"), "application/json"
    if form == "csv":
        aus = io.StringIO()
        w = csv.writer(aus, delimiter=";")
        t = W.get(sprache, W["de"])
        w.writerow([t["datum"], t["art"], t["von"], t["satz"], t["frist"], t["stand"], t["quelle"]])
        zeilen = [(m["gesendet"], "Mail", m["von"], m["betreff"], "", m["zuordnung"], m["quelle"]) for m in roh["mails"]]
        von = {m["quelle"]: m for m in roh["mails"]}
        zeilen += [(von[x["quelle"]]["gesendet"], t[x["art"]], von[x["quelle"]]["von"], x["text"], x["frist"], t.get(x["stand"], ""), x["quelle"]) for x in roh["aussagen"]]
        for z in sorted(zeilen, key=lambda z: (z[0] or "9", z[6])):
            w.writerow([zelle(t[x] if x in ("belegt", "hinweis") else x) for x in z])
        return name + ".csv", ("\ufeff" + aus.getvalue()).encode("utf-8"), "text/csv; charset=utf-8"
    raise ValueError(form)


# ---------------------------------------------------------------- Passwortschutz
def schuetze(name: str, daten: bytes, typ: str, passwort: str, sprache: str = "de") -> tuple[str, bytes, str]:
    """Packt eine beliebige Datei in eine HTML-Seite, die sich nur mit Passwort öffnet, ohne weiteres Programm und ohne Internet."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if len(passwort) < 8:
        raise MailFehler("Das Passwort braucht mindestens 8 Zeichen.")
    w = W.get(sprache, W["de"])
    salz, nonce = os.urandom(16), os.urandom(12)
    k = hashlib.pbkdf2_hmac("sha256", unicodedata.normalize("NFC", passwort).encode(), salz, RUNDEN)
    kopf = json.dumps({"name": name, "typ": typ}, ensure_ascii=False).encode()
    inhalt = AESGCM(k).encrypt(nonce, len(kopf).to_bytes(4, "big") + kopf + daten, None)
    e = html.escape
    skript = """const u=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)),$=i=>document.getElementById(i);if(!crypto?.subtle)$('m').textContent=T.alt;
$('f').onsubmit=async e=>{e.preventDefault();$('m').textContent='…';try{const r=await crypto.subtle.importKey('raw',new TextEncoder().encode($('p').value.normalize('NFC')),'PBKDF2',false,['deriveKey']);
const k=await crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:u(D.s),iterations:D.r},r,{name:'AES-GCM',length:256},false,['decrypt']);
const d=new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:u(D.n)},k,u($('d').textContent))),n=new DataView(d.buffer).getUint32(0),h=JSON.parse(new TextDecoder().decode(d.subarray(4,4+n))),x=d.subarray(4+n);
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([x],{type:h.typ.startsWith('text/html')?'application/octet-stream':h.typ}));a.download=h.name;a.textContent=T.laden+': '+h.name;a.id='laden';$('f').replaceWith(a);$('m').textContent='';
if(h.typ.startsWith('text/')){const i=document.createElement(h.typ.startsWith('text/html')?'iframe':'pre');if(i.tagName==='IFRAME'){i.setAttribute('sandbox','');i.srcdoc=new TextDecoder().decode(x)}else i.textContent=new TextDecoder().decode(x);i.id='inhalt';document.body.append(i)}}catch{$('m').textContent=T.falsch}}"""
    seite = (f'<!DOCTYPE html><html lang="{sprache}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{e(w["geschuetzt"])}</title>'
             "<style>body{font:17px/1.5 'Segoe UI',system-ui,sans-serif;margin:0;padding:2rem;background:#eceeef;color:#1e2428}form{display:flex;gap:.6rem;flex-wrap:wrap;align-items:end}label{display:grid;gap:.2rem;font-weight:600}input,button{font:inherit;padding:.5rem .8rem;border-radius:.4rem;border:1px solid #7d878d}button{background:#c23c12;color:#fff;border-color:#c23c12;font-weight:600}iframe,pre{width:100%;box-sizing:border-box;height:82vh;border:1px solid #cbd0d3;background:#fff;margin-top:1rem;overflow:auto}pre{white-space:pre-wrap;padding:1rem}#m{color:#8a5300}</style></head>"
             f'<body><h1 style="font-size:1.4rem">{e(w["geschuetzt"])}</h1><form id="f"><label>{e(w["passwort"])}<input id="p" type="password" autocomplete="off" autofocus></label><button>{e(w["oeffnen"])}</button></form><p id="m" role="alert"></p>'
             f'<script type="text/plain" id="d">{base64.b64encode(inhalt).decode()}</script><script>const D={json.dumps({"s": base64.b64encode(salz).decode(), "n": base64.b64encode(nonce).decode(), "r": RUNDEN})},T={json.dumps({k: w[k] for k in ("alt", "falsch", "laden")}, ensure_ascii=False)};{skript}</script></body></html>')
    return re.sub(r"\.\w+$", "", name) + " (Passwort).html", seite.encode("utf-8"), "text/html; charset=utf-8"
