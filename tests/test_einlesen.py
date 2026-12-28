"""Einlesen: Trennen, Duplikate, Herkunft, Abbruch und Wiederaufnahme, kaputte und feindliche Dateien."""
import io
import json
import os
import zipfile

import pytest
from hilfen import bestand, finde, geschichte, lies_ein, mail

from mailtrace import MailFehler, anzeige, auslesen, beispiel, einlesen, krypto, nachricht, quellen, speicher


def test_from_im_text_trennt_nicht():
    roh = b"From - Mon\nSubject: a\nFrom: x@y.example\n\nHallo\n\nFrom here on it is text.\nEnde\n\nFrom - Tue\nSubject: b\nFrom: x@y.example\n\nzwei\n"
    t = [r for _, _, r in quellen.mbox(io.BytesIO(roh))]
    assert len(t) == 2 and b"From here on" in t[0] and t[1].startswith(b"Subject: b")


@pytest.mark.parametrize("ende", [b"\n", b"\r\n"])
def test_mbox_jede_mail_bytegenau(ende):
    mails = [b"Subject: %d\nFrom: a@b.example\n\n" % i + b"x" * (i * 7919 % 90000) + b"\nEnde %d\n" % i for i in range(300)]
    mails = [m.replace(b"\n", ende) for m in mails]
    roh = b"".join(b"From a@b.example Mon Jan  1 00:00:00 2024" + ende + m + ende for m in mails)
    gelesen = list(quellen.mbox(io.BytesIO(roh)))
    assert [r.rstrip(b"\r\n") for _, _, r in gelesen] == [m.rstrip(b"\r\n") for m in mails]
    # Von jeder gemerkten Stelle aus geht es genau dort weiter.
    for i in (1, 150, 299):
        assert len(list(quellen.mbox(io.BytesIO(roh), gelesen[i][0]))) == 300 - i


def test_blockgrenze_mitten_im_trenner(monkeypatch):
    m = b"Subject: a\nFrom: a@b.example\n\nText\n"
    roh = (b"From - x\n" + m + b"\n") * 50

    class Klein(io.BytesIO):
        def read(self, n=-1):
            return super().read(min(n, 13) if n and n > 0 else n)
    assert len(list(quellen.mbox(Klein(roh)))) == 50


def test_duplikate_eine_mail_alle_fundorte():
    b = geschichte()
    m = b.eins("SELECT id FROM mail WHERE betreff='Schlüsselübergabe'")
    assert b.wert("SELECT count(*) FROM fundort WHERE mail=?", m["id"]) == 3
    assert b.wert("SELECT count(*) FROM mail") == 16
    assert not b.wert("SELECT count(*) FROM mail WHERE betreff='Gelöschte Werbung'")


def test_original_unveraendert_und_nur_kopfzeilen_abgetrennt():
    m = mail("Größe & Maß", "Text\nX-Mozilla-Status: 0001 steht auch im Text")
    b = bestand([m])
    o = b.original(b.wert("SELECT sha FROM mail"))
    ohne = b"\n".join(z for z in m.split(b"\n") if not z.startswith(b"X-Mozilla-Status"))
    assert o.rstrip() == ohne.rstrip()
    assert b"X-Mozilla-Status: 0001" in b.wert("SELECT zusatz FROM fundort").encode()


def test_zweites_einlesen_aendert_nichts_und_statuswechsel_kommt_an():
    b = bestand([mail("eins", status="0000"), mail("zwei", status="0000")])
    r = lies_ein(b)
    assert r["neu"] == 0 and r["unveraendert"] == 1
    f = b.probe_ordner / "INBOX"
    f.write_bytes(f.read_bytes().replace(b"X-Mozilla-Status: 0000", b"X-Mozilla-Status: 0001", 1))
    os.utime(f, (1, 1))
    r = lies_ein(b)
    assert r["neu"] == 0 and b.wert("SELECT count(*) FROM mail WHERE gelesen=1") == 1 and b.wert("SELECT count(*) FROM fundort") == 2


def test_in_der_quelle_geloescht_bleibt_im_bestand():
    a, c = mail("bleibt"), mail("verschwindet")
    b = bestand([a, c])
    (b.probe_ordner / "INBOX").write_bytes(beispiel.als_mbox([a]))
    lies_ein(b)
    assert finde(b, "ist:verschwunden") == ["verschwindet"] and b.wert("SELECT count(*) FROM mail") == 2


@pytest.mark.parametrize("nach", [1, 7, 23])
def test_abbruch_und_wiederaufnahme(nach, monkeypatch):
    """Absturz nach n Bündeln: nichts doppelt, nichts verloren, keine Datei von vorn."""
    monkeypatch.setattr(einlesen, "BUENDEL", 10)
    mails = [mail(f"Nr {i}", f"wort{i}") for i in range(300)]
    b = bestand()
    (b.probe_ordner / "INBOX").write_bytes(beispiel.als_mbox(mails))

    class Aus(BaseException):
        pass
    lauf, echt, zahl = einlesen.Lauf(b), einlesen.Lauf._nachricht, [0]

    def stoerung(self, *a):
        zahl[0] += 1
        if zahl[0] == nach * 10 + 5:
            raise Aus
        return echt(self, *a)
    monkeypatch.setattr(einlesen.Lauf, "_nachricht", stoerung)
    with pytest.raises(Aus):
        lauf.quelle(str(b.probe_ordner))
    lauf._buendel_verwerfen(Aus())
    assert b.wert("SELECT count(*) FROM mail") == nach * 10
    monkeypatch.setattr(einlesen.Lauf, "_nachricht", echt)
    r = lies_ein(b)
    assert r["neu"] == 300 - nach * 10 and r["doppelt"] == 0
    assert b.wert("SELECT count(*) FROM fundort") == b.wert("SELECT count(*) FROM mail") == 300
    assert finde(b, "=wort299") == ["Nr 299"]


def test_anhalten_und_fortsetzen(monkeypatch):
    monkeypatch.setattr(einlesen, "BUENDEL", 10)
    b = bestand()
    (b.probe_ordner / "INBOX").write_bytes(beispiel.als_mbox([mail(f"Nr {i}") for i in range(100)]))
    lauf, echt = einlesen.Lauf(b), einlesen.Lauf._nachricht

    def halt(self, *a):
        if self.zahl["neu"] == 34:
            self.abbrechen()
        return echt(self, *a)
    monkeypatch.setattr(einlesen.Lauf, "_nachricht", halt)
    assert lauf.quelle(str(b.probe_ordner))["abgebrochen"] and b.wert("SELECT count(*) FROM mail") == 40
    monkeypatch.setattr(einlesen.Lauf, "_nachricht", echt)
    assert lies_ein(b)["neu"] == 60 and b.wert("SELECT count(*) FROM fundort") == 100


def test_kaputtes_stoert_den_rest_nicht():
    muell = [b"Dies ist gar keine Mail\n\n\x00\xff\xfe", b"Subject: =?utf-8?B?kaputt\nDate: Quatsch\nFrom: ohne adresse\nContent-Type: multipart/mixed; boundary=\"x\"\n\n--x\nContent-Type: text/plain; charset=gibtsnicht\n\nkarfunkel \xe4\n",
             b"From: a@b.example\nSubject: roh \xc3\xbc\xc3\xa4\nContent-Transfer-Encoding: base64\n\n!!!kein base64", b"Subject: nur Kopf"]
    b = bestand()
    for i, m in enumerate(muell):
        (b.probe_ordner / f"{i}.eml").write_bytes(m)
    (b.probe_ordner / "gut.eml").write_bytes(mail("heil", "alles gut"))
    r = lies_ein(b)
    assert r["fehler"] == 1 and "heil" in finde(b, "")
    assert finde(b, "karfunkel") and finde(b, "roh")[0] == "roh üä"
    assert "datum" in json.loads(b.wert("SELECT maengel FROM mail WHERE mid='' AND maengel LIKE '%datum%' LIMIT 1"))


def test_maildir_und_eml_und_fremde_formate():
    b = bestand()
    md = b.probe_ordner / "Maildir" / "cur"
    md.mkdir(parents=True)
    (md.parent / "new").mkdir()
    tr = ";" if os.name == "nt" else ":"          # Windows erlaubt keinen Doppelpunkt im Dateinamen
    (md / f"1.host{tr}2,FS").write_bytes(mail("gelesen", status=None))
    (md / f"2.host{tr}2,").write_bytes(mail("neu", status=None))
    (md / f"3.host{tr}2,T").write_bytes(mail("weg", status=None))
    (b.probe_ordner / "alt.dbx").write_bytes(b"\xcf\xad")
    r = lies_ein(b)
    assert finde(b, "ist:gelesen ist:markiert") == ["gelesen"] and finde(b, "ist:ungelesen") == ["neu"] and r["geloescht"] == 1
    assert r["fremd_anzahl"] == 1 and "DBX" in r["fremd"][0]["art"]


def test_gmail_takeout_labels_ohne_vervielfachung():
    m = mail("Angebot", status=None).replace(b"From:", b"X-Gmail-Labels: =?UTF-8?Q?Posteingang,Haus_und_Hof,Wichtig,Ge=C3=B6ffnet?=\nFrom:", 1)
    b = bestand([m], ordner="Alle.mbox")
    assert b.wert("SELECT count(*) FROM mail") == 1 and finde(b, 'label:"Haus und Hof"') == ["Angebot"] and finde(b, "label:geöffnet") == ["Angebot"] and finde(b, "ist:gelesen") == ["Angebot"]


def test_unterordner_und_umlaute_aus_imap():
    assert quellen.mutf7("Entw&APw-rfe") == "Entwürfe" and quellen.mutf7("A &- B") == "A & B"
    assert [quellen.rolle(x) for x in ("INBOX", "Gesendet", "Papierkorb/alt", "Projekte/Archiv", "Projekte")] == ["eingang", "gesendet", "papierkorb", "archiv", ""]


def bombe():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", b"<a>" + b" " * (200 * 2**20) + b"</a>")
    return b.getvalue()


def test_feindliche_anhaenge():
    xxe = io.BytesIO()
    with zipfile.ZipFile(xxe, "w") as z:
        z.writestr("word/document.xml", '<!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><a>&x;</a>')
    leser = auslesen.Leser()
    try:
        z, h, t = leser.lies(bombe(), "docx", "")
        assert z == "fehler" and "Entpacken" in h
        assert leser.lies(xxe.getvalue(), "docx", "")[0] == "fehler"
        assert leser.lies(b"%PDF-1.4 kaputt", "pdf", "")[0] == "fehler"
        assert leser.lies(b"PK kein zip", "xlsx", "")[0] == "fehler"
        # Danach arbeitet der Hilfsprozess weiter.
        assert leser.lies(beispiel.pdf(["noch da"]), "pdf", "")[2] == "noch da"
    finally:
        leser.beenden()


def test_haenger_wird_abgebrochen(monkeypatch):
    monkeypatch.setattr(auslesen, "ZEIT", 0.01)
    leser = auslesen.Leser()
    z, h, _ = leser.lies(beispiel.pdf(["x"]), "pdf", "")
    assert z == "fehler" and "zu lange" in h
    monkeypatch.setattr(auslesen, "ZEIT", 40)
    assert leser.lies(beispiel.pdf(["x"]), "pdf", "")[0] == "gelesen"
    leser.beenden()


def test_pdf_mit_passwort():
    pypdf = pytest.importorskip("pypdf")
    w = pypdf.PdfWriter(clone_from=io.BytesIO(beispiel.pdf(["geheim"])))
    w.encrypt("x", algorithm="RC4-128")
    a = io.BytesIO()
    w.write(a)
    assert auslesen.lies(a.getvalue(), "pdf", "")[0] == "verschluesselt"


def test_tabellen_und_folien():
    openpyxl = pytest.importorskip("openpyxl")
    wb = openpyxl.Workbook()
    wb.active.append(["Position", 1250.5, "Gerüst"])
    a = io.BytesIO()
    wb.save(a)
    z, _, t = auslesen.lies(a.getvalue(), "xlsx", "")
    assert z == "gelesen" and "Gerüst" in t and "1250.5" in t


def test_dateinamen_ohne_pfad():
    m = nachricht.lies(mail("x", anhaenge=[("..\\\\..\\\\boese.exe", "application/octet-stream", b"MZ"), ("../../etc/passwd", "text/plain", b"x")]))
    assert [a["name"] for a in m["anhaenge"]] == ["boese.exe", "passwd"]


def test_html_wird_entschaerft():
    h = ('<img src=x onerror=alert(1)><script>alert(1)</script><a href="javascript:alert(1)">a</a><a href="https://boese.example/x">www.bank.example</a><form action="https://x.example"><input></form><iframe src="https://x.example"></iframe>'
         '<div style="background:url(https://x.example/p.gif);position:fixed">t</div><style>@import "https://x.example/a.css"</style><svg onload=alert(1)></svg><meta http-equiv=refresh content="0;url=https://x.example"><link rel=stylesheet href=https://x.example/a>'
         '<p style="color:red;position:fixed">rot</p><base href="https://x.example">')
    b = bestand([mail("h", "x", html=h)])
    s = anzeige.html_seite(b, 1).decode()
    koerper = s.split("<body>")[1].lower()
    for boese in ("<script", "onerror", "onload", "javascript:alert(1)\" href", "href=", "<form", "<input", "<iframe", "url(", "@import", "<svg", "<meta", "<link", "<base", "position", " src="):
        assert boese not in koerper, boese
    assert "color:red" in koerper.replace(" ", "")
    m = anzeige.nachricht_fuers_fenster(b, 1)
    assert [v["verdacht"] for v in m["links"] if "boese" in v["ziel"]] == [True]


def test_versteckter_html_text_ist_nicht_im_verzeichnis():
    b = bestand([mail("h", "", html='<p>sichtbar</p><p style="display: none">unsichtbar</p><div hidden>verborgen</div>')])
    assert finde(b, "sichtbar") == ["h"] and not finde(b, "=unsichtbar") and not finde(b, "=verborgen")


def test_verschluesselung_passwort_und_sicherung(tmp_path):
    b = bestand([mail("Zebrastreifen", "Quarzuhr")], passwort="ein gutes Passwort")
    ziel = b.sichere(tmp_path)
    pfad = b.root
    b.schliessen()
    for o in (pfad, ziel):
        roh = b"".join(f.read_bytes() for f in o.iterdir())
        assert b"Zebra" not in roh and b"Quarz" not in roh and b"SQLite" not in roh
        with pytest.raises(krypto.FalschesPasswort):
            speicher.oeffne(o, "falsch")
        assert finde(speicher.oeffne(o, "ein gutes Passwort"), "quarzuhr") == ["Zebrastreifen"]


def test_fremder_ordner_wird_nicht_ueberschrieben(tmp_path):
    (tmp_path / "wichtig.txt").write_text("x")
    with pytest.raises(MailFehler):
        speicher.anlegen(tmp_path, "x")


def test_eigener_text_zitat_signatur():
    f = [("Antwort oben.\n\nGruß\n\nAm 3. Mai 2024 um 10:00 schrieb Max Muster <m@x.example>:\n> alt\n> älter", "Antwort oben.\n\nGruß", "älter", ""),
         ("Hi,\n\nfine.\n\nBest regards\nBob\n\nOn Mon, May 6, 2024 at 9:00 AM Ann <a@x.example>\nwrote:\n\n> old", "Hi,\n\nfine.", "> old", "Bob"),
         ("Gut.\n\n-----Ursprüngliche Nachricht-----\nVon: Max\nText ohne Zeichen", "Gut.", "Text ohne Zeichen", ""), ("Passt.\n-- \nFirma GmbH\nTel. +00 1", "Passt.", "", "Firma GmbH"),
         ("Vale.\n\nEl 3 de mayo de 2024, Ana escribió:\n> viejo", "Vale.", "viejo", ""), ("Er schrieb mir gestern:\nDas ist kein Zitat.", "Er schrieb mir gestern:\nDas ist kein Zitat.", "", ""),
         ("Oben\n> zitiert\nDazwischen meine Antwort\n> weiter", "Dazwischen meine Antwort", "weiter", "")]
    for text, eigen, zitat, sig in f:
        a = nachricht.zerlege(text)
        assert "\n".join(t for _, t in a) == text
        t = {k: "\n".join(x for y, x in a if y == k) for k in ("eigen", "zitat", "signatur")}
        assert eigen in t["eigen"] and zitat in t["zitat"] and sig in t["signatur"] and (not zitat or zitat not in t["eigen"]), text
