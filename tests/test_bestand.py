"""Datenhaltung: Umbau alter Bestände, Entfernen, Sicherung und Wiederherstellung, Outlook, eigener Prozess."""
import json
import shutil
import tempfile
import time
from pathlib import Path

import pytest
from hilfen import bestand, finde, geschichte, lies_ein, mail

from mailtrace import MailFehler, arbeit, auslesen, beispiel, einlesen, krypto, nachricht, outlook, speicher, suche, wissen


# ---------------------------------------------------------------- Umbau von Fassung 1
def auf_fassung_1(b):
    """Stellt den Aufbau von 0.1.0 her: alte Originaltabelle, ungepackte Texte, keine Analysetabellen."""
    root, schluessel = b.root, b.schluessel
    b.schliessen()
    db = speicher._verbinde(root / "bestand.db", schluessel)
    db.execute("CREATE TABLE alt(sha TEXT PRIMARY KEY, groesse INTEGER, daten BLOB NOT NULL) WITHOUT ROWID")
    db.execute("INSERT INTO alt SELECT sha, groesse, daten FROM original")
    db.execute("DROP TABLE original")
    db.execute("ALTER TABLE alt RENAME TO original")
    db.execute("UPDATE inhalt SET eigen=f_text(eigen), zitat=f_text(zitat), signatur=f_text(signatur)")
    db.execute("UPDATE anhang SET text=f_text(text)")
    for (n,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('gesperrt','dokument','beziehung','aussage','vorgang','vorgang_mail','widerspruch','schlagwort','korrektur','notiz')").fetchall():
        db.execute(f"DROP TABLE {n}")
    db.execute("DELETE FROM fund WHERE art='kennzeichen'")
    db.execute("DELETE FROM einstellung WHERE id IN ('regeln','aussagen_bis','schlagwort_bis')")
    db.execute("PRAGMA user_version=0")
    db.close()
    info = speicher.lies_json(root / "bestand.json")
    speicher.schreibe_json(root / "bestand.json", {**info, "fassung": 1})
    return root


def test_bestand_aus_0_1_0_wird_umgebaut():
    b = bestand([mail(f"Brief {i}", "Ein längerer Text über Ziegel und Dächer. " * 20 + f"Vorgang Nr. ZX-{i // 2}5566", mid=f"u{i}@x.example") for i in range(40)], "umbau-passwort")
    vorher = {z[0]: b.original(z[0]) for z in b.zeilen("SELECT sha FROM mail")}
    texte = {z[0]: b.inhalt(z[0])["eigen"] for z in b.zeilen("SELECT id FROM mail")}
    root = auf_fassung_1(b)
    n = speicher.oeffne(root, "umbau-passwort")
    assert n.info["fassung"] == 2 and n.wert("PRAGMA user_version") == 2 and wissen.veraltet(n)
    assert all(n.original(k) == v for k, v in vorher.items()) and all(n.inhalt(k)["eigen"] == v for k, v in texte.items())
    arbeit.erledige(einlesen.Lauf(n), {"tun": "neuaufbau"})
    assert not wissen.veraltet(n) and n.wert("SELECT count(*) FROM vorgang") == 20 and len(finde(n, "ziegel")) == 40


def test_abgebrochener_umbau_laesst_den_alten_stand(monkeypatch):
    root = auf_fassung_1(bestand([mail("A", "Text")]))
    monkeypatch.setattr(speicher, "WISSEN", speicher.WISSEN + "KAPUTT;\n")
    with pytest.raises(Exception, match="KAPUTT|syntax"):
        speicher.oeffne(root)
    monkeypatch.undo()
    b = speicher.oeffne(root)
    assert b.original(b.wert("SELECT sha FROM mail")) and b.wert("SELECT count(*) FROM vorgang") == 0


def test_originale_brauchen_kaum_mehr_platz_als_ihr_inhalt():
    b = bestand(list(beispiel.massenmails(600)))
    nutz = b.wert("SELECT sum(length(daten)) FROM original")
    vorher = b.wert("PRAGMA freelist_count")
    b.tue("DROP TABLE original")
    belegt = (b.wert("PRAGMA freelist_count") - vorher) * 4096       # frei gewordene Seiten
    assert belegt < nutz * 1.5 + 100_000


# ---------------------------------------------------------------- Entfernen
def spuren(b, wort):
    """Steht das Wort noch irgendwo in der (hier unverschlüsselten) Datenbank?"""
    b.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    return sum(wort.encode() in f.read_bytes() for f in b.root.glob("bestand.db*"))


def test_einzelne_mail_entfernen_ohne_spuren_und_ohne_wiederkehr():
    b = bestand([mail("Bleibt", "Alltag"), mail("Weg damit", "kwyjibowort", mid="weg@x.example", anhaenge=[("Zettel.txt", "text/plain", b"kwyjiboanhang")])])
    assert finde(b, "kwyjibowort") == ["Weg damit"] and spuren(b, "kwyjibo")
    i = b.wert("SELECT id FROM mail WHERE betreff='Weg damit'")
    assert einlesen.betroffen(b, mails=[i, 999]) == {"mails": [i], "bleiben": 0}
    r = arbeit.erledige(einlesen.Lauf(b), {"tun": "entfernen", "mails": [i]})
    assert r["entfernt"] == 1 and finde(b, "kwyjibowort") == [] and finde(b, "") == ["Bleibt"]
    assert b.wert("SELECT count(*) FROM original") == 1 and b.wert("SELECT count(*) FROM anhang") == 0 and not spuren(b, "kwyjibo") and not spuren(b, "Weg damit")
    arbeit.erledige(einlesen.Lauf(b), {"tun": "neuaufbau"})
    b.tue("UPDATE datei SET fertig=0, groesse=-1")
    lies_ein(b)
    assert finde(b, "") == ["Bleibt"]
    b.tue("DELETE FROM gesperrt")
    b.tue("UPDATE datei SET fertig=0, groesse=-1")
    lies_ein(b)
    assert finde(b, "kwyjibowort") == ["Weg damit"]


def test_quelle_entfernen_behaelt_was_auch_woanders_liegt():
    b = geschichte()
    q = b.wert("SELECT id FROM quelle WHERE name='Büro'")
    v = einlesen.betroffen(b, quelle=q)
    assert len(v["mails"]) == 4 and v["bleiben"] == 1
    arbeit.erledige(einlesen.Lauf(b), {"tun": "entfernen", "quelle": q})
    assert b.wert("SELECT count(*) FROM mail") == 12 and finde(b, "schlüssel") == ["Schlüsselübergabe"] and finde(b, "maintenance") == []
    assert b.wert("SELECT count(*) FROM quelle") == 1 and b.wert("SELECT count(*) FROM gesperrt") == 0
    assert b.wert("SELECT count(*) FROM fundort f LEFT JOIN mail m ON m.id=f.mail WHERE m.id IS NULL") == 0


def test_frei_gewordene_nummer_wird_wieder_ausgewertet():
    b = bestand([mail("Eins", "Alltag"), mail("Zwei", "Alltag")])
    arbeit.erledige(einlesen.Lauf(b), {"tun": "entfernen", "mails": [b.wert("SELECT max(id) FROM mail")]})
    (b.probe_ordner / "Neu").write_bytes(beispiel.als_mbox([mail("Drei", "Ich melde mich morgen.")]))
    lies_ein(b)
    assert b.wert("SELECT art FROM aussage") == "zusage"


# ---------------------------------------------------------------- Sicherung
@pytest.fixture()
def gesichert(tmp_path):
    b = bestand([mail(f"M{i}", "Inhalt " * 200, mid=f"s{i}@x.example") for i in range(30)], "sicher-passwort")
    b.tue("INSERT INTO notiz VALUES('n', ?, 'Meine Notiz', '')", b.wert("SELECT abdruck FROM mail LIMIT 1"))
    return b, b.sichere(tmp_path)


def test_sicherung_pruefen_und_wiederherstellen(gesichert, tmp_path):
    b, s = gesichert
    vorher = {f.name: f.read_bytes() for f in s.iterdir()}
    with pytest.raises(krypto.FalschesPasswort):
        speicher.wiederherstellen(s, tmp_path / "x", "falsch-falsch")
    r = speicher.wiederherstellen(s, tmp_path / "zurueck", "sicher-passwort")
    assert r["mails"] == 30 and {f.name: f.read_bytes() for f in s.iterdir()} == vorher
    n = speicher.oeffne(tmp_path / "zurueck", "sicher-passwort")
    for t in ("mail", "original", "fund", "notiz", "vorgang", "volltext"):
        assert n.wert(f"SELECT count(*) FROM {t}") == b.wert(f"SELECT count(*) FROM {t}")
    assert all(n.original(z[0]) == b.original(z[0]) for z in b.zeilen("SELECT sha FROM mail")) and finde(n, "inhalt") == finde(b, "inhalt")
    lies_ein(n, b.probe_ordner)
    assert n.wert("SELECT count(*) FROM mail") == 30
    with pytest.raises(MailFehler, match="nicht leer"):
        speicher.wiederherstellen(s, tmp_path / "zurueck", "sicher-passwort")


def test_beschaedigte_sicherung_wird_erkannt(gesichert, tmp_path):
    _, s = gesichert
    d = bytearray((s / "bestand.db").read_bytes())
    d[len(d) // 2] ^= 0xFF
    (s / "bestand.db").write_bytes(d)
    with pytest.raises(MailFehler, match="beschädigt"):
        speicher.wiederherstellen(s, tmp_path / "z", "sicher-passwort")
    assert not (tmp_path / "z" / "bestand.db").exists() and not (tmp_path / "z" / "bestand.json").exists()


def test_vertauschtes_original_faellt_auf(tmp_path):
    b = bestand([mail("A", "eins"), mail("B", "zwei")])
    b.tue("UPDATE original SET daten=(SELECT daten FROM original WHERE id=1) WHERE id=2")
    with pytest.raises(MailFehler, match="1 Originale"):
        speicher.pruefe_dateien(b.sichere(tmp_path), None)


# ---------------------------------------------------------------- eigener Prozess
def test_einlesen_im_eigenen_prozess():
    b = bestand([mail("Vorher", "da")], "prozess-passwort")
    (b.probe_ordner / "Mehr").write_bytes(beispiel.als_mbox(list(beispiel.massenmails(1500))))
    f = arbeit.Fernlauf(b, {"tun": "auffrischen"} if b.wert("SELECT 1 FROM quelle WHERE art='ordner'") else {"tun": "einlesen", "quellen": [{"pfad": str(b.probe_ordner)}]}, suche.vorwaermen)
    langsam = 0
    while f.aktiv():
        a = time.perf_counter()
        suche.suche(b, None)
        langsam = max(langsam, time.perf_counter() - a)
        time.sleep(0.02)
    assert f.fehler is None and f.ergebnis["neu"] == 1500 and b.wert("SELECT count(*) FROM mail") == 1501
    assert len(finde(b, "vorher")) == 1 and langsam < 3


def test_anhalten_und_fortsetzen_im_eigenen_prozess():
    b = bestand(None)
    (b.probe_ordner / "INBOX").write_bytes(beispiel.als_mbox(list(beispiel.massenmails(3000))))
    f = arbeit.Fernlauf(b, {"tun": "einlesen", "quellen": [{"pfad": str(b.probe_ordner)}]})
    while f.aktiv() and not f.stand["zahl"].get("neu"):
        time.sleep(0.02)
    f.abbrechen()
    f.faden.join(60)
    halb = b.wert("SELECT count(*) FROM mail")
    assert f.ergebnis["abgebrochen"] and 0 < halb < 3000
    f = arbeit.Fernlauf(b, {"tun": "auffrischen"})
    f.faden.join(90)
    assert b.wert("SELECT count(*) FROM mail") == 3000 and b.wert("SELECT count(*) FROM fundort") == 3000


def test_abgestuerzter_prozess_meldet_sich():
    b = bestand([mail("A", "b")])
    (b.probe_ordner / "INBOX2").write_bytes(beispiel.als_mbox(list(beispiel.massenmails(2000))))
    f = arbeit.Fernlauf(b, {"tun": "auffrischen"})
    time.sleep(0.6)
    f.p.kill()
    f.faden.join(20)
    assert f.fehler and "abgebrochen" in f.fehler and not b.im_lauf
    assert b.wert("PRAGMA quick_check") == "ok" and finde(b, "betreff:A")


# ---------------------------------------------------------------- Outlook
def test_outlook_felder_werden_zur_mail():
    import datetime as dt
    e = {0x37: "Müllabfuhr geändert", 0xC1A: "Jörg Groß", 0x5D01: "j.gross@amt.example", 0x39: dt.datetime(2023, 4, 5, 6, 7, tzinfo=dt.timezone.utc), 0x1035: "<ol1@amt.example>", 0x1000: "Neuer Tag: Dienstag.", 0x1042: "<vor@x.example>"}
    roh = outlook.zu_mail(e, [(1, "Anna Berg", "anna.berg@post.example"), (2, "Petra", "p@x.example")], [{"name": "Plan ä.pdf", "typ": "application/pdf", "daten": b"%PDF", "cid": ""}, {"name": "alt.eml", "typ": "message/rfc822", "daten": b"Subject: x\n\ny", "cid": ""}], "pst")
    n = nachricht.lies(roh)
    assert (n["betreff"], n["von"], n["von_name"], n["gesendet"], n["mid"], n["antwort_auf"]) == ("Müllabfuhr geändert", "j.gross@amt.example", "Jörg Groß", "2023-04-05T06:07:00Z", "ol1@amt.example", "vor@x.example")
    assert n["eigen"].strip() == "Neuer Tag: Dienstag." and [a["name"] for a in n["anhaenge"]] == ["Plan ä.pdf", "alt.eml"] and ("cc", "Petra", "p@x.example") in n["empfaenger"] and n["maengel"] == ["umgewandelt"]
    assert roh == outlook.zu_mail(e, [(1, "Anna Berg", "anna.berg@post.example"), (2, "Petra", "p@x.example")], [{"name": "Plan ä.pdf", "typ": "application/pdf", "daten": b"%PDF", "cid": ""}, {"name": "alt.eml", "typ": "message/rfc822", "daten": b"Subject: x\n\ny", "cid": ""}], "pst")


def test_outlook_originalkopf_wird_uebernommen_aber_nicht_sein_aufbau():
    e = {0x7D: "Received: from a; Wed, 5 Apr 2023 08:00:00 +0200\r\nFrom: A <a@x.example>\r\nSubject: Lang\r\n\tund laenger\r\nContent-Type: multipart/alternative;\r\n boundary=\"alt\"\r\nMessage-ID: <k@x.example>\r\nDate: Wed, 5 Apr 2023 07:59:00 +0200\r\n\r\n", 0x1013: "<html><meta charset=windows-1252><b>Grüße</b></html>"}
    n = nachricht.lies(outlook.zu_mail(e, [], [], "msg"))
    assert n["betreff"] == "Lang und laenger" and n["mid"] == "k@x.example" and n["eigen"].strip() == "Grüße" and n["empfangen"].startswith("2023-04-05T06:00")


def test_gepacktes_rtf_nach_beschreibung_von_microsoft():
    # Beispiel aus MS-OXRTFCP, Abschnitt 3.1.1
    d = bytes.fromhex("2d0000002b0000004c5a4675f1c5c7a703000a007263706731323542320af32068656c090020627705b06c647d0a800fa0")
    assert outlook._rtf_entpacken(d) == b"{\\rtf1\\ansi\\ansicpg1252\\pard hello world}\r\n"
    assert auslesen.rtf_text(outlook._rtf_entpacken(d)) == "hello world"


def test_kaputte_outlook_dateien_stoeren_nicht():
    b = bestand(None)
    (b.probe_ordner / "INBOX").write_bytes(beispiel.als_mbox([mail("Gut", "da")]))
    (b.probe_ordner / "a.pst").write_bytes(b"!BDN" + b"\0" * 5000)
    (b.probe_ordner / "b.msg").write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\xff" * 3000)
    lies_ein(b)
    assert finde(b, "") == ["Gut"] and b.wert("SELECT count(*) FROM problem") == 2


# ---------------------------------------------------------------- Texterkennung, dienstliche Bestände, laufendes Thunderbird
@pytest.mark.skipif(not all(auslesen.texterkennung()), reason="kein Tesseract installiert")
def test_scan_wird_mit_tesseract_lesbar():
    pytest.importorskip("PIL")
    import io

    import pypdfium2 as pdfium
    bild = pdfium.PdfDocument(beispiel.pdf(["Kostenvoranschlag Dachreparatur", "Gesamtbetrag 4870 Euro"]))[0].render(scale=2.5).to_pil().crop((100, 50, 1200, 260))
    f = io.BytesIO()
    bild.save(f, "PNG")
    b = bestand([mail("Scan", "siehe Bild", anhaenge=[("Scan.png", "image/png", f.getvalue() + b"\0" * 9000)])])
    assert finde(b, "anhang:kostenvoranschlag") == [] and b.wert("SELECT count(*) FROM anhang WHERE " + einlesen.SCANS) == 1
    arbeit.erledige(einlesen.Lauf(b), {"tun": "scans"})
    assert finde(b, "anhang:kostenvoranschlag") == ["Scan"] and "Lesefehler" in b.wert("SELECT hinweis FROM anhang")


def test_dienstlich_nur_mit_passwort_und_freigabe(tmp_path):
    for p, f in (("", "Leitung, 1.12.2026"), ("dienst-passwort", ""), ("dienst-passwort", "ja")):
        with pytest.raises(MailFehler, match="dienstliche"):
            speicher.anlegen(tmp_path / "d", "Dienst", p, "dienstlich", f)
    b = speicher.anlegen(tmp_path / "d", "Dienst", "dienst-passwort", "dienstlich", "Leitung IT, 1.12.2026")
    assert b.einstellung("freigabe")["text"].startswith("Leitung") and "Leitung" not in (tmp_path / "d" / "bestand.json").read_text("utf-8")


def test_datei_aendert_sich_waehrend_des_lesens(monkeypatch):
    b = bestand([mail("Alt", "da")])
    datei = b.probe_ordner / "INBOX"
    datei.write_bytes(datei.read_bytes() + beispiel.als_mbox([mail("Neu", "da")]))
    echt = einlesen.quellen.mbox

    def stoerung(f, ab=0):
        yield from echt(f, ab)
        with open(datei, "ab") as g:
            g.write(beispiel.als_mbox([mail("Später", "da")]))
    monkeypatch.setattr(einlesen.quellen, "mbox", stoerung)
    assert lies_ein(b)["bewegt"] == 1
    monkeypatch.undo()
    lies_ein(b)
    assert finde(b, "") == ["Alt", "Neu", "Später"] and b.wert("SELECT min(fertig) FROM datei") == 1


def test_meldungen_haben_vorlage_und_werte():
    f = MailFehler("Nötig sind {0} von {1}.", 3, "x")
    assert str(f) == "Nötig sind 3 von x." and f.satz.split("\x1f") == ["Nötig sind {0} von {1}.", "3", "x"]
    assert json.loads(json.dumps(f.satz)) == f.satz and shutil and tempfile and Path
