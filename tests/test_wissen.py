"""Wissensengine: Referenzfälle, Umformungen ohne Einfluss, Korrekturen, Stichtag, Berichte."""
import random

import bestand as B
import entwicklung as E
import pytest
import zurueckgehalten as Z
from hilfen import finde, geschichte, lies_ein, mail

from mailtrace import MailFehler, abfrage, akte, arbeit, aussagen, beispiel, bericht, einlesen, wissen


@pytest.fixture(scope="module")
def entw():
    return B.baue(E)


def gruppen(b):
    return sorted(map(sorted, B.ergebnis(b)["vorgaenge"]))


def test_entwicklungsbestand_vollstaendig(entw):
    e = B.ergebnis(entw)
    for art, (gut, soll, ist) in B.messe(E, e).items():
        assert gut == soll == ist, (art, soll - gut, ist - gut)
    assert not [p for p in E.ERWARTET["nie"] if any(set(p) <= g for g in e["vorgaenge"])]
    assert not [a for a in e["aussagen"] if a[0] in E.ERWARTET["keine_aussage"]]


def test_zurueckgehalten_nicht_schlechter_als_dokumentiert():
    e = B.ergebnis(B.baue(Z))
    m = B.messe(Z, e)
    assert all(gut == soll for gut, soll, _ in m.values())
    assert {k: len(ist - gut) for k, (gut, _, ist) in m.items()} == {"vorgaenge": 0, "aussagen": 3, "widersprueche": 1, "offen": 1, "dokumente": 0}
    assert not [p for p in Z.ERWARTET["nie"] if any(set(p) <= g for g in e["vorgaenge"])]


# ---------------------------------------------------------------- Umformungen, die nichts ändern dürfen
def test_reihenfolge_der_mails_ist_egal(entw):
    b = B.baue(E, umordnen=random.Random(3).shuffle)
    assert gruppen(b) == gruppen(entw)
    assert sorted(B.ergebnis(b)["offen"]) == sorted(B.ergebnis(entw)["offen"])


def test_in_zwei_teilen_eingelesen(entw):
    halb = set(list(E.MAILS)[::2])
    b = B.baue(E, nur=halb)
    rest = B.baue(E, nur=set(E.MAILS) - halb)
    (b.probe_ordner / "Rest").write_bytes((rest.probe_ordner / "INBOX").read_bytes())
    lies_ein(b)
    b.kurz = {m: k.split("@")[0] for m, k in b.zeilen("SELECT id, mid FROM mail")}
    assert gruppen(b) == gruppen(entw)
    assert sorted(B.ergebnis(b)["aussagen"]) == sorted(B.ergebnis(entw)["aussagen"])


def test_fremde_mails_aendern_nichts(entw):
    b = B.baue(E)
    vorher = gruppen(b)
    (b.probe_ordner / "Fremd").write_bytes(beispiel.als_mbox([mail(f"Plausch {i}", "Schönes Wetter heute.", mid=f"q{i}@x.example") for i in range(30)]))
    lies_ein(b)
    b.kurz = {m: k.split("@")[0] for m, k in b.zeilen("SELECT id, mid FROM mail")}
    assert gruppen(b) == vorher


def test_neuaufbau_ergibt_dasselbe(entw):
    b = B.baue(E)
    vorher = B.ergebnis(b)
    arbeit.erledige(einlesen.Lauf(b), {"tun": "neuaufbau"})
    nachher = B.ergebnis(b)
    assert {k: sorted(map(str, v)) for k, v in vorher.items() if k != "vorgaenge"} == {k: sorted(map(str, v)) for k, v in nachher.items() if k != "vorgaenge"}
    assert finde(b, "gutachten") and finde(b, "nummer:SC440917")


# ---------------------------------------------------------------- falsche Verbindungen
def test_kundennummer_signatur_und_vordruck_verbinden_nicht():
    b = B.baue(type("R", (), {"ICH": E.ICH, "RUNDMAIL": set(), "MAILS": {
        "a": ("Shop <s@shop.example>", [E.ICH], "2024-01-02", "Lieferung Lampe", "Kundennummer: 88112233\n\nDie Lampe kommt.\n\nMit freundlichen Grüßen\nShop GmbH\nHRB 99887766", None, []),
        "b": ("Shop <s@shop.example>", [E.ICH], "2024-05-02", "Katalog Sommer", "Kundennummer: 88112233\n\nDer Katalog ist da.\n\nMit freundlichen Grüßen\nShop GmbH\nHRB 99887766", None, []),
        "c": ("X <x@eins.example>", [E.ICH], "2024-02-02", "Rechnung", "Rechnung Nr. 2024-001 über 10,00 EUR.", None, []),
        "d": ("Y <y@zwei.example>", [E.ICH], "2024-02-03", "Rechnung", "Rechnung Nr. 2024-001 über 99,00 EUR.", None, [])}}))
    assert b.wert("SELECT count(*) FROM vorgang") == 0


@pytest.mark.parametrize("text", ["Man sagt, wir werden nächste Woche liefern.", "Wenn Sie zahlen, werden wir morgen liefern.", "Wir würden bis Freitag liefern.", "Wir werden nicht bis Freitag liefern.", "Bitte beachten Sie die Hinweise.", "Please do not hesitate to contact me.",
                                  "Werden wir bis Freitag liefern?", "They said we will deliver tomorrow.", "Ich freue mich auf morgen.", "No dude en llamarnos mañana.", "Der Zug fährt um 9 Uhr."])
def test_keine_aussage(text):
    assert not [a for a in aussagen.finde(text, "2024-05-06") if a["art"] != "beilage"]


@pytest.mark.parametrize("text,art,frist", [("Wir liefern den Schrank bis zum 12.06.2024.", "zusage", "2024-06-12"), ("Ich melde mich morgen bei Ihnen.", "zusage", "2024-05-07"), ("I'll send you the report by Friday.", "zusage", ""), ("Le enviaremos el contrato en 5 días.", "zusage", "2024-05-11"),
                                            ("Bitte überweisen Sie den Betrag innerhalb von 14 Tagen.", "bitte", "2024-05-20"), ("Der Termin am 03.06.2024 entfällt leider.", "widerruf", "2024-06-03"), ("The committee has approved the plan.", "entscheidung", ""), ("Hemos enviado el paquete.", "erledigt", "")])
def test_aussage(text, art, frist):
    a = aussagen.finde(text, "2024-05-06")
    assert [(x["art"], x["frist"]) for x in a] == [(art, frist)]


# ---------------------------------------------------------------- Mensch geht vor
def test_korrekturen_ueberstehen_neuaufbau_und_neue_mails():
    b = B.baue(E)
    k = {v: m for m, v in b.kurz.items()}

    def von(x):
        return b.wert("SELECT vorgang FROM vorgang_mail WHERE mail=?", k[x])
    akte.entscheide(b, {"art": "getrennt", "vorgang": von("s4"), "mails": [k["s4"]]})
    wissen.verknuepfe(b)
    assert von("s4") != von("s1") and von("s1") == von("s9")
    akte.entscheide(b, {"art": "zusammen", "a": k["f1"], "b": k["w1"]})
    akte.entscheide(b, {"art": "titel", "vorgang": von("s1"), "wert": "Sturm 2024"})
    a = b.eins("SELECT id FROM aussage WHERE mail=? AND art='bitte'", k["s8"])
    akte.entscheide(b, {"art": "aussage", "id": a["id"], "wert": "erledigt"})
    akte.notiz(b, {"mail": k["s1"], "text": "angerufen"})
    arbeit.erledige(einlesen.Lauf(b), {"tun": "neuaufbau"})
    (b.probe_ordner / "Neu").write_bytes(beispiel.als_mbox([mail("Nachtrag", "Zu SC-440917 noch ein Hinweis.", mid="neu@x.example")]))
    lies_ein(b)
    assert von("s4") != von("s1") and von("f1") == von("w1")
    v = akte.akte(b, von("s1"))
    assert v["titel"] == "Sturm 2024" and len(v["mails_liste"]) == 9 and v["notizen"][0]["text"] == "angerufen"
    assert next(x for x in v["aussagen"] if x["mail"] == k["s8"] and x["art"] == "bitte")["stand"] == "erfuellt"
    for z in akte.entscheidungen(b):
        akte.zuruecknehmen(b, z["id"])
    wissen.verknuepfe(b)
    assert sorted(E.ERWARTET["vorgaenge"][0]) in [[x for x in g if x != "neu"] for g in gruppen_mit(b)]


def gruppen_mit(b):
    k = {m: v.split("@")[0] for m, v in b.zeilen("SELECT id, mid FROM mail")}
    aus = {}
    for v, m in b.zeilen("SELECT vorgang, mail FROM vorgang_mail"):
        aus.setdefault(v, []).append(k[m])
    return [sorted(g) for g in aus.values()]


def test_verworfener_vorschlag_kommt_nicht_wieder():
    b = geschichte()
    v = akte.entdeckungen(b)["verbindung"]["zeilen"]
    assert len(v) == 1
    akte.entscheide(b, {"art": "verworfen", "a": v[0]["a"], "b": v[0]["b"]})
    wissen.verknuepfe(b)
    assert akte.entdeckungen(b)["verbindung"]["anzahl"] == 0


# ---------------------------------------------------------------- Stichtag
def test_stichtag_kennt_nur_damaliges(entw):
    k = {v: m for m, v in entw.kurz.items()}
    vid = entw.wert("SELECT vorgang FROM vorgang_mail WHERE mail=?", k["s1"])

    def stand(tag):
        a = akte.akte(entw, vid, tag)
        return {(entw.kurz[x["mail"]], x["art"]): x["stand"] for x in a["aussagen"]}, len(a["widersprueche"]), a["spaeter"]
    assert stand("2024-11-28")[0][("s2", "zusage")] == "offen" and stand("2024-11-29")[0][("s2", "zusage")] == "erfuellt"
    s, w, spaeter = stand("2024-12-06")
    assert s[("s3", "zusage")] == "offen" and w == 0 and spaeter == 3
    s, w, spaeter = stand("")
    assert s[("s3", "zusage")] == "widerrufen" and w == 1 and spaeter == 0


# ---------------------------------------------------------------- Berichte
def test_bericht_formate_und_belege(entw):
    vid = entw.wert("SELECT id FROM vorgang WHERE mails=9")
    for f in ("md", "html", "json", "csv"):
        d = bericht.erstelle(entw, {"id": vid, "format": f})[1].decode()
        assert "Krause" in d and "vollständig" in d, f
    md = bericht.erstelle(entw, {"id": vid, "format": "md"})[1].decode()
    assert "nicht verschlüsselt" in md and "SHA-256" in md and "s3@referenz.example" in md
    p = bericht.erstelle(entw, {"id": vid, "format": "pdf", "volltext": True, "sprache": "es"})[1]
    import pypdfium2
    t = "\n".join(s.get_textpage().get_text_bounded() for s in pypdfium2.PdfDocument(p))
    assert "Expediente" in t and "Schadennummer" in t and "übernehmen" in t


def test_pseudonym_verraet_keine_namen_und_nummern(entw):
    vid = entw.wert("SELECT id FROM vorgang WHERE mails=9")
    for f in ("md", "html", "json", "csv"):
        d = bericht.erstelle(entw, {"id": vid, "format": f, "pseudonym": True, "volltext": True})[1].decode()
        for w in ("Krause", "Berg", "Lind ", "Schmidt", "Heike", "SC-440917", "VN-2024", "nordlicht", ".example", "@post"):
            assert w not in d, (f, w)


def test_html_bericht_entschaerft():
    b = B.baue(type("R", (), {"ICH": E.ICH, "RUNDMAIL": set(), "MAILS": {
        "a": ("<b>X</b> <x@eins.example>", [E.ICH], "2024-02-02", "<script>alert(1)</script>", "Vorgang Nr. ZZ-778899. Wir liefern <img src=x onerror=1> bis morgen.", None, []),
        "b": ("X <x@eins.example>", [E.ICH], "2024-02-03", "=1+1", "Zu ZZ-778899.", None, [])}}))
    vid = b.wert("SELECT id FROM vorgang")
    d = bericht.erstelle(b, {"id": vid, "format": "html", "volltext": True})[1].decode()
    assert "<script>" not in d and "<img" not in d
    assert "\n2024-02-03T09:02:00Z;Mail;X;'=1+1" in bericht.erstelle(b, {"id": vid, "format": "csv"})[1].decode().replace("\r", "")


def test_passwortschutz():
    import base64
    import hashlib
    import re

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    n, d, _ = bericht.schuetze("Akte.pdf", b"geheimer Inhalt", "application/pdf", "ein-passwort")
    s = d.decode()
    assert n == "Akte (Passwort).html" and "geheimer" not in s and "Akte.pdf" not in s
    k = dict(re.findall(r'"(s|n)": "([^"]+)"', s))
    roh = base64.b64decode(re.search(r'id="d">([^<]+)<', s)[1])
    klar = AESGCM(hashlib.pbkdf2_hmac("sha256", b"ein-passwort", base64.b64decode(k["s"]), 600_000)).decrypt(base64.b64decode(k["n"]), roh, None)
    assert klar.endswith(b"geheimer Inhalt")
    with pytest.raises(MailFehler):
        bericht.schuetze("x", b"", "text/plain", "kurz")


# ---------------------------------------------------------------- Suche über Analysedaten
def test_suche_mit_analysedaten(entw):
    k = {v: m for m, v in entw.kurz.items()}

    def f(t):
        from mailtrace import suche
        return sorted(entw.kurz[z["id"]] for z in suche.suche(entw, abfrage.lies(t), anzahl=100)["zeilen"])
    assert f("hat:widerspruch") == ["s3", "s7", "w1", "w2", "w3", "w4"]
    assert f("hat:offenes") == ["f3", "s8", "w2"]
    assert f("hat:zusage von:krause") == ["s3"]
    assert f(f"bezug:datei/{k['s4']}") == ["s5"] and f(f"bezug:antwort/{k['s7']}") == ["s8"]
    assert "s9" in f(f"bezug:nummer/{k['s1']}")          # über mehrere Stufen: VN-2024/1187, dann SC-440917
    assert f(f"vorgang:{entw.wert('SELECT vorgang FROM vorgang_mail WHERE mail=?', k['f1'])}") == ["f1", "f2", "f3"]
    assert f(f"bezug:vorgang/{k['f1']}") == ["f2", "f3"]
    for t in ("hat:zusage", "beleg:hinweis", "thema:Dach", "bezug:nummer/3", "vorgang:4", "NICHT hat:vorgang"):
        assert abfrage.schreibe(abfrage.lies(t)) == t and abfrage.pruefe(abfrage.lies(t)) == abfrage.lies(t)
    assert f("beleg:belegt") and set(f("NICHT hat:vorgang")) == set(E.MAILS) - {"s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8", "s9", "w1", "w2", "w3", "w4", "f1", "f2", "f3"}
