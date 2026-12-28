"""Baut aus einem Referenzbestand echte Mails und liest sie ein. Ordnet die Kürzel (s1, w2 …) den Mails im Bestand zu."""
import datetime as dt
import re

from hilfen import bestand
from mailtrace import beispiel


def baue(R, nur=None, umordnen=None):
    def leute(t):
        m = re.fullmatch(r"(.*) <(.*)>", t)
        return m[1], m[2]
    roh, tag = [], 0
    for k, (von, an, datum, betreff, text, auf, anh) in R.MAILS.items():
        if nur and k not in nur:
            continue
        tag += 1
        wann = dt.datetime.fromisoformat(datum).replace(hour=9, minute=tag % 60, tzinfo=dt.timezone.utc)
        teile = [(n, "application/pdf" if n.endswith("pdf") else "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                  beispiel.pdf(t.split("\n")) if n.endswith("pdf") else beispiel.docx(t.split("\n"))) for n, t in anh]
        roh.append(beispiel.mail(leute(von), [leute(a) for a in an], betreff, text, wann, f"{k}@referenz.example", auf=f"{auf}@referenz.example" if auf else "", anhaenge=teile, kopf="List-Unsubscribe: <mailto:x@y.example>\n" if k in R.RUNDMAIL else ""))
    if umordnen:
        umordnen(roh)
    b = bestand(None, eigene=False)
    b.setze_einstellung("eigene_adressen", [leute(R.ICH)[1]])
    from hilfen import lies_ein
    (b.probe_ordner / "INBOX").write_bytes(beispiel.als_mbox(roh))
    lies_ein(b)
    b.kurz = {m: k.split("@")[0] for m, k in b.zeilen("SELECT id, mid FROM mail")}
    return b


def ergebnis(b):
    k = b.kurz
    v = {}
    for vid, m in b.zeilen("SELECT vorgang, mail FROM vorgang_mail"):
        v.setdefault(vid, set()).add(k[m])
    return {"vorgaenge": list(v.values()), "aussagen": [(k[m], a, t) for m, a, t in b.zeilen("SELECT mail, art, text FROM aussage WHERE art<>'beilage'")],
            "widersprueche": {tuple(sorted((k[x], k[y]))): (a, s, t) for x, y, a, s, t in b.zeilen("SELECT a, b, art, text_a, text_b FROM widerspruch")},
            "offen": [(k[m], a) for m, a in b.zeilen("SELECT mail, art FROM aussage WHERE stand IN ('offen','verschoben')")],
            "dokumente": [(k[x], k[y], {"datei": "gleich"}.get(a, a)) for x, y, a in b.zeilen("SELECT a, b, art FROM beziehung WHERE art IN ('datei','fassung')")]}


def messe(R, e):
    """Trefferquote und Präzision je Art. Paare statt ganzer Gruppen, damit ein Teilfehler nicht alles verdeckt."""
    def paare(gruppen):
        return {frozenset((x, y)) for g in gruppen for x in g for y in g if x < y}
    gespraech = {}
    for k, m in R.MAILS.items():
        gespraech[k] = gespraech.get(m[5], m[5]) or k
    W = R.ERWARTET
    fremd = {p for p in (paare(e["vorgaenge"])) if len({gespraech[x] for x in p}) > 1}
    soll = {p for p in paare(W["vorgaenge"]) if len({gespraech[x] for x in p}) > 1}
    aus = {"vorgaenge": (fremd & soll, soll, fremd)}
    a_soll = {(m, a, t) for m, a, t in W["aussagen"]}
    a_ist = {(m, a, next((t for mm, aa, t in W["aussagen"] if mm == m and aa == a and t in text), text)) for m, a, text in e["aussagen"]}
    aus["aussagen"] = (a_ist & a_soll, a_soll, a_ist)
    for n in ("widersprueche", "offen", "dokumente"):
        s, i = ({tuple(sorted(x[:2])) + tuple(x[2:]) if n != "offen" else tuple(x) for x in q} for q in (W[n], e[n]))
        aus[n] = (i & s, s, i)
    return aus


def bericht(R, e) -> str:
    z = ["| Art | erwartet | gefunden | davon richtig | Trefferquote | Präzision |", "|---|---|---|---|---|---|"]
    m = messe(R, e)
    for n, (gut, soll, ist) in m.items():
        z.append(f"| {n} | {len(soll)} | {len(ist)} | {len(gut)} | {100 * len(gut) / len(soll):.0f} % | {100 * len(gut) / len(ist) if ist else 0:.0f} % |")
    verboten = [p for p in R.ERWARTET["nie"] if any(set(p) <= g for g in e["vorgaenge"])]
    falsch = [(x, a, t) for x, a, t in e["aussagen"] if x in R.ERWARTET["keine_aussage"]]
    z.append(f"\nVerbotene Verbindungen: {len(verboten)} von {len(R.ERWARTET['nie'])}. Aussagen in Mails ohne Aussage: {len(falsch)} (geprüft {len(R.ERWARTET['keine_aussage'])} Mails).")
    for n, (gut, soll, ist) in m.items():
        for x in sorted(map(str, (sorted(p) if isinstance(p, frozenset) else p for p in soll - gut))):
            z.append(f"- übersehen, {n}: {x}")
        for x in sorted(map(str, (sorted(p) if isinstance(p, frozenset) else p for p in ist - gut))):
            z.append(f"- zusätzlich, {n}: {x}")
    return "\n".join(z)


if __name__ == "__main__":
    import importlib
    import sys
    R = importlib.import_module(sys.argv[1] if len(sys.argv) > 1 else "entwicklung")
    print(bericht(R, ergebnis(baue(R))))
