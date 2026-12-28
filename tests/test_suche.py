"""Suche gegen bekannte Treffer und gegen eine unabhängige, langsame Nachrechnung."""
import datetime as dt
import random
import re

import pytest
from hilfen import UTC, bestand, finde, geschichte, mail

from mailtrace import abfrage, beispiel, einlesen, erkennung, suche, woerter


@pytest.fixture(scope="module")
def g():
    return geschichte()


FAELLE = {
    # Anforderungen aus Abschnitt 5 der Anweisung
    "domain:nordlicht-vers.example datum:2024-11..2024-12 NICHT ist:rundmail": ["AW: Schadensmeldung", "Gutachten", "Ihr Schreiben vom 5. Dezember", "Schadensmeldung"],
    "typ:pdf nummer:VN-2024/1187 NICHT betreff:VN-2024/1187": ["Angebot Dach", "Ihre Unterlagen"],
    "betrag:1250": ["Maintenance contract draft", "Re: Maintenance contract draft"],
    "ist:gesendet hat:frage ist:unbeantwortet": ["Frage zum Selbstbehalt", "Unterschrift"],
    # Wörter
    "=vertrag": ["Sturm vom Wochenende"], "ziegle~": ["AW: Schadensmeldung", "Angebot Dach", "Schadensmeldung", "Sturm vom Wochenende"], "ziegle": [], "schlues*": ["Schlüsselübergabe"], "*gutacht*": ["AW: Schadensmeldung", "Gutachten"],
    '"wir übernehmen die kosten"': ["AW: Schadensmeldung"], '"übernehmen wir die kosten"': [], "kosten uebernehmen": ["AW: Schadensmeldung", "Ihr Schreiben vom 5. Dezember"],
    "gutachter NAHE/3 kommt": ["AW: Schadensmeldung"], "gutachter NAHE/0 vollständig": [], "reserva agosto": ["Reserva en agosto"],
    # Teile der Mail
    "text:ziegel": ["Schadensmeldung", "Sturm vom Wochenende"], "zitat:ziegel": ["AW: Schadensmeldung"], "anhang:ziegel": ["Angebot Dach"], "signatur:dachbau": ["Angebot Dach"], "datei:wartungsvertrag": ["Final version", "Maintenance contract draft"],
    "anhang:sechs": ["Final version"], "betreff:(draft ODER final)": ["Final version", "Maintenance contract draft", "Re: Maintenance contract draft"],
    # Personen: gleicher Name, verschiedene Menschen
    'von:"michael schmidt"': ["Angebot Dach", "Turnier am Samstag"], "von:michael.schmidt@tennis-ost.example": ["Turnier am Samstag"], "cc:lind": ["Schadensmeldung"], "bcc:lind": ["Frage zum Selbstbehalt"], "beteiligt:lind NICHT von:lind": ["Frage zum Selbstbehalt", "Schadensmeldung"],
    # Werte
    "betrag:4000..5000": ["Angebot Dach", "Ihr Schreiben vom 5. Dezember"], "betrag:>=4870,00": ["Angebot Dach"], "betrag:<10 ist:rundmail": ["Rosen im Angebot: Versicherung für Ihr Glück"], "frist:2025-06-01": ["Re: Maintenance contract draft"], "frist:2025-07-01": ["Reserva en agosto"],
    "ereignis:2024-11-23": ["AW: Schadensmeldung", "Schadensmeldung", "Sturm vom Wochenende"], "nummer:wv882031": ["Final version", "Maintenance contract draft"], "datum:2024-03-04": ["Ihre Unterlagen"], "datum:<2024-03-10": ["Ihre Unterlagen"],
    # Ablage und Zustand
    "ist:mehrfach": ["Schlüsselübergabe"], "konto:büro ordner:gesendet": ["Re: Maintenance contract draft", "Unterschrift"], "ist:markiert": ["Reserva en agosto"], "ist:unlesbar": ["Gutachten"], "typ:bild": ["Gutachten"],
    # Verknüpfungen
    "(rosen ODER turnier) NICHT von:schmidt": ["Rosen im Angebot: Versicherung für Ihr Glück"], "NICHT (datum:2024 ODER datum:2025)": [], "rosen -versicherung": [],
}


@pytest.mark.parametrize("text", FAELLE)
def test_bekannte_treffer(g, text):
    assert finde(g, text) == FAELLE[text]


def test_ungewiss_ist_weder_treffer_noch_ausschluss(g):
    ja, nein = suche.suche(g, abfrage.lies("anhang:gutachten")), suche.suche(g, abfrage.lies("NICHT anhang:gutachten"))
    assert ja["mails"] == 0 and ja["ungewiss"] == 1 and nein["mails"] == 15 and nein["ungewiss"] == 1
    assert [z["betreff"] for z in suche.suche(g, abfrage.lies("anhang:gutachten"), nur_ungewisse=True)["zeilen"]] == ["Gutachten"]
    # Sicher ausgeschlossen ist nicht ungewiss.
    assert suche.suche(g, abfrage.lies("anhang:gutachten datum:2023"))["ungewiss"] == 0
    assert suche.suche(g, abfrage.lies("anhang:gutachten ODER von:krause"))["ungewiss"] == 0


def test_ohne_eigene_adressen_bleibt_die_richtung_unbekannt():
    b = bestand([mail("a"), mail("b")], eigene=False)
    r = suche.suche(b, abfrage.lies("ist:gesendet"))
    assert r["mails"] == 0 and r["ungewiss"] == 2


def test_gespraeche_und_luecken(g):
    z = {m["betreff"]: m for m in g.alle("SELECT * FROM mail")}
    assert z["Schadensmeldung"]["gespraech"] == z["AW: Schadensmeldung"]["gespraech"] and z["Schadensmeldung"]["beantwortet"] == 1
    assert z["Final version"]["gespraech"] == z["Maintenance contract draft"]["gespraech"]           # wechselnder Betreff
    assert z["Angebot Dach"]["gespraech"] != z["Turnier am Samstag"]["gespraech"]                  # gleicher Name
    assert g.zeilen("SELECT mid FROM fehlend") == [("verloren-ab3@post.example",)]


def test_antwort_kommt_vor_der_frage_herein():
    """Reihenfolge des Einlesens spielt keine Rolle; später Eingelesenes schließt Lücken."""
    frage, antwort = mail("F", "Wann?", mid="f@x.example", von=beispiel.ICH, an=[("V", "v@x.example")]), mail("AW: F", "Morgen.", mid="a@x.example", von=("V", "v@x.example"), auf="f@x.example", wann=dt.datetime(2024, 5, 7, tzinfo=UTC))
    b = bestand([antwort])
    assert b.wert("SELECT count(*) FROM fehlend") == 1
    (b.probe_ordner / "Sent").write_bytes(beispiel.als_mbox([frage]))
    einlesen.Lauf(b).quelle(str(b.probe_ordner))
    assert b.wert("SELECT count(*) FROM fehlend") == 0 and b.wert("SELECT count(DISTINCT gespraech) FROM mail") == 1 and not finde(b, "hat:frage ist:unbeantwortet")


def test_deutsch():
    b = bestand([mail(str(i), t) for i, t in enumerate(["Die Straße ist gesperrt", "STRASSE", "Müller kommt", "Mueller geht", "der Mullerbau", "viele Häuser", "ein Haus", "Mietvertragsentwurf", "die Verträge", "cafe", "Café", "MASSE", "Maße"])])
    assert finde(b, "strasse") == finde(b, "straße") == ["0", "1"] and finde(b, "=strasse") == ["1"]
    assert finde(b, "müller") == finde(b, "mueller") == ["2", "3"] and finde(b, "haus") == ["5", "6"]
    assert finde(b, "vertrag") == ["8"] and finde(b, "*vertrag*") == ["7", "8"] and finde(b, "cafe") == ["10", "9"]
    assert finde(b, "=mull") == [] and finde(b, "=MASSE") == ["11"]
    r = suche.suche(b, abfrage.lies("vertrag"))
    assert r["mitgesucht"][0]["verwandt"] == 1 and "verträge" in r["mitgesucht"][0]["auch"]


def test_tippfehlergrenzen():
    assert woerter.abstand_hoechstens("rechnugn", "rechnung", 1) and not woerter.abstand_hoechstens("haus", "maut", 1)
    assert woerter.erlaubte_fehler("vn2024") == 0 and woerter.erlaubte_fehler("abc") == 0


# ---------------------------------------------------------------- unabhängige Nachrechnung
W = ["alpha", "beta", "gamma", "delta", "omega", "sigma"]


def _bestand_zufall(n=160):
    r = random.Random(4)
    daten = []
    for i in range(n):
        kaputt = r.random() < 0.2
        d = {"betreff": [r.choice(W)], "text": r.choices(W, k=r.randrange(1, 9)), "anhang": r.choices(W, k=3) if r.random() < 0.4 else [], "unlesbar": kaputt, "tag": dt.date(2024, 1, 1) + dt.timedelta(r.randrange(360)), "nr": i, "betrag": r.randrange(1, 40) if r.random() < 0.3 else None}
        anh = ([("a.txt", "text/plain", " ".join(d["anhang"]).encode())] if d["anhang"] else []) + ([("s.png", "image/png", beispiel.png())] if kaputt else [])
        daten.append((d, mail(d["betreff"][0], " ".join(d["text"]) + (f"\n{d['betrag']},00 EUR" if d["betrag"] else ""), mid=f"z{i}@x.example", wann=dt.datetime.combine(d["tag"], dt.time(12), UTC), anhaenge=anh)))
    b = bestand([m for _, m in daten])
    ids = dict((int(re.search(r"\d+", m)[0]), i) for i, m in b.zeilen("SELECT id, mid FROM mail"))
    return b, {ids[d["nr"]]: d for d, _ in daten}


def _wahr(x, d):
    """Ja (1), nein (0), ungewiss (None). Bewusst schlicht und ohne Code aus suche.py."""
    a = x["art"]
    if a == "und":
        w = [_wahr(k, d) for k in x["teile"]]
        return 0 if 0 in w else None if None in w else 1
    if a == "oder":
        w = [_wahr(k, d) for k in x["teile"]]
        return 1 if 1 in w else None if None in w else 0
    if a == "nicht":
        w = _wahr(x["teil"], d)
        return None if w is None else 1 - w
    f = x.get("feld")
    if a == "folge":
        folge = x["text"].split()
        texte = {"betreff": [d["betreff"]], "text": [d["text"]], "anhang": [d["anhang"]], None: [d["betreff"], d["text"], d["anhang"]]}[f]
        r = int(any(t[i:i + len(folge)] == folge for t in texte for i in range(len(t))))
    elif a == "wort":
        r = int(any(x["text"] in t for t in {"betreff": [d["betreff"]], "text": [d["text"]], "anhang": [d["anhang"]], None: [d["betreff"], d["text"], d["anhang"]]}[f]))
    elif f == "datum":
        return int(d["tag"].isoformat()[:7] == x["wert"])
    elif f == "betrag":
        return int(d["betrag"] is not None and d["betrag"] >= int(x["wert"]))
    elif f == "ist":
        return int(d["unlesbar"])
    return None if f == "anhang" and not r and d["unlesbar"] else r


def _zufallsbaum(r, tiefe=0):
    if tiefe < 3 and r.random() < 0.6:
        a = r.choice(["und", "oder", "nicht"])
        if a == "nicht":
            return {"art": a, "teil": _zufallsbaum(r, tiefe + 1)}
        return abfrage._fasse(a, [_zufallsbaum(r, tiefe + 1) for _ in range(r.randrange(2, 4))])
    k = r.random()
    feld = r.choice([None, "betreff", "text", "anhang"])
    f = {"feld": feld} if feld else {}
    if k < 0.55:
        return {"art": "wort", "modus": r.choice(["genau", "normal"]), "text": r.choice(W), **f}
    if k < 0.7:
        return {"art": "folge", "text": " ".join(r.choices(W, k=2)), **f}
    return r.choice([{"art": "feld", "feld": "datum", "vergleich": "=", "wert": f"2024-{r.randrange(1, 13):02d}"}, {"art": "feld", "feld": "betrag", "vergleich": ">=", "wert": str(r.randrange(1, 40))}, {"art": "feld", "feld": "ist", "wert": "unlesbar"}])


def test_400_zufallsabfragen_gegen_nachrechnung_und_textform():
    b, daten = _bestand_zufall()
    r = random.Random(11)
    treffer = ungewiss = 0
    for _ in range(400):
        x = _zufallsbaum(r)
        text = abfrage.schreibe(x)
        assert abfrage.lies(text) == x, text                    # verlustfrei: Baum → Text → Baum
        assert abfrage.pruefe(x) == x
        _, t, u = suche._werte(b, x)
        w = {i: _wahr(x, d) for i, d in daten.items()}
        assert suche.mitglieder(t) == sorted(i for i, v in w.items() if v == 1), text
        assert suche.mitglieder(u) == sorted(i for i, v in w.items() if v is None), text
        treffer += t.bit_count()
        ungewiss += u.bit_count()
    assert treffer > 5000 and ungewiss > 500                     # die Prüfung war nicht leer


@pytest.mark.parametrize("text", ['vertrag -kündigung', 'von:"Anna Weber" datum:2024-01..2024-06 betrag:>=1.000,00', 'betreff:(x ODER "y z") a NAHE/5 b~', 'NICHT (a ODER NICHT b)', 'ordner:"Alte Mails/2019"', "datum:..2020", "groesse:>5mb hat:anhang", "from:max AND has:attachment OR NOT x"])
def test_text_bleibt_nach_einem_durchgang_stabil(text):
    x = abfrage.lies(text)
    assert abfrage.lies(abfrage.schreibe(x)) == x == abfrage.pruefe(x)


@pytest.mark.parametrize("text", ["foo:bar", "(a", "a)", '"offen', "datum:gestrn", "UND x", "a NAHE", "NICHT", "betrag:..", "a*b", "von:", "()", "ist:blau", "datum:2025..2024", "hat:", "*a*", "a NAHE/999 b", "(" * 60 + "a" + ")" * 60, "x" * 9000])
def test_ungueltiges_wird_verstaendlich_gemeldet(text):
    with pytest.raises(abfrage.AbfrageFehler) as f:
        abfrage.lies(text)
    assert len(str(f.value)) > 15 and 0 <= f.value.stelle <= len(text)


def test_eingaben_brechen_nichts():
    b = bestand([mail("a", "b")])
    r = random.Random(2)
    for _ in range(1500):
        t = "".join(r.choice(['"', "(", ")", "*", ":", "'", "%", "_", "\\", "-", "~", "=", "..", " ", "von", "datum", "ODER", "NICHT", "NAHE/2", "a", "ß", "1", ";", "--", "\0", "{", "}", "^", "domain:", "label:"]) for _ in range(r.randrange(1, 9)))
        try:
            suche.suche(b, abfrage.lies(t))
        except abfrage.AbfrageFehler:
            pass


# ---------------------------------------------------------------- Erkennung
@pytest.mark.parametrize("text,art,norm", [
    ("Rechnung Nr. RE-2024/0815", "referenz:rechnung", "RE20240815"), ("Contract no. WV-88/2031", "referenz:vertrag", "WV882031"), ("Aktenzeichen: 12 C 345/24", None, None), ("Kundennummer 998877", "referenz:kunde", "998877"), ("IBAN DE89 3704 0044 0532 0130 00", "iban", "DE89370400440532013000"),
    ("IBAN DE88 3704 0044 0532 0130 00", None, None), ("1.234,50 €", "betrag", "1234.50 EUR"), ("USD 1,250.00", "betrag", "1250.00 USD"), ("EUR 99,-", "betrag", "99.00 EUR"), ("bis zum 15.06.2024", "frist", "2024-06-15"), ("due by June 30, 2024", "frist", "2024-06-30"), ("antes del 1 de julio de 2025", "frist", "2025-07-01"),
    ("vom 1.3. bis 5.3.2024", "datum", "2024-03-05"), ("am 31.02.2024", None, None), ("Vertrag 2024 läuft", None, None), ("seit 2019", None, None)])
def test_erkennung(text, art, norm):
    f = erkennung.finde(text, "2024-01-10")
    if art is None:
        assert not f, f
    else:
        assert (art, norm) in [(x["art"], x["norm"]) for x in f], f
        assert all(text[x["von"]:x["bis"]] == x["wert"] for x in f)
