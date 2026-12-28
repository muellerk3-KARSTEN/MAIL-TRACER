"""Erfundene Beispielmails. Alle Personen, Firmen, Nummern und Adressen sind ausgedacht (Domains enden auf .example).

Die kleine Geschichte dient dem Ausprobieren und zugleich als Prüfbestand mit bekannten Treffern:
zwei Konten, wechselnde Betreffzeilen, eine fehlende Mail, zwei Personen gleichen Namens, widersprüchliche
Zusagen, zwei Fassungen eines Vertrags, ein eingescanntes Schreiben.
"""
from __future__ import annotations

import base64
import datetime as dt
import io
import random
import zipfile
import zlib
from email.header import Header
from pathlib import Path

ICH, ICH2 = ("Anna Berg", "anna.berg@post.example"), ("Anna Berg", "a.berg@werkraum.example")
KRAUSE, SCHMIDT, SCHMIDT2, LIND = ("Jonas Krause", "j.krause@nordlicht-vers.example"), ("Michael Schmidt", "m.schmidt@dachbau-falk.example"), ("Michael Schmidt", "michael.schmidt@tennis-ost.example"), ("Petra Lind", "lind@hausverwaltung-lind.example")
CARTER, NEWS, RUIZ = ("Olivia Carter", "olivia.carter@brightfield.example"), ("Gartenwelt", "news@gartenwelt.example"), ("Lucía Ruiz", "l.ruiz@casa-azul.example")


def pdf(zeilen: list[str]) -> bytes:
    """Kleinstes gültiges PDF mit Text."""
    def esc(t):
        return t.encode("cp1252", "replace").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    inhalt = b"BT /F1 11 Tf 60 780 Td 15 TL " + b" ".join(b"(" + esc(z) + b") Tj T*" for z in zeilen) + b" ET"
    teile = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>", b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
             b"<</Length %d>>stream\n" % len(inhalt) + inhalt + b"\nendstream", b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>"]
    aus, orte = b"%PDF-1.4\n", []
    for i, t in enumerate(teile, 1):
        orte.append(len(aus))
        aus += b"%d 0 obj" % i + t + b"endobj\n"
    x = len(aus)
    return aus + b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in orte) + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % x


def docx(absaetze: list[str]) -> bytes:
    b = io.BytesIO()
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{w}"><w:body>' + "".join(f"<w:p><w:r><w:t>{a}</w:t></w:r></w:p>" for a in absaetze) + "</w:body></w:document>")
    return b.getvalue()


def png(breite=60, hoehe=40) -> bytes:
    import struct
    roh = b"".join(b"\0" + bytes((200, 205, 210)) * breite for _ in range(hoehe))

    def stueck(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + stueck(b"IHDR", struct.pack(">IIBBBBB", breite, hoehe, 8, 2, 0, 0, 0)) + stueck(b"IDAT", zlib.compress(roh)) + stueck(b"IEND", b"")


def mail(von, an, betreff: str, text: str, wann: dt.datetime, mid: str, auf: str = "", bezuege: str = "", cc=(), bcc=(), html: str = "", anhaenge=(), status: str | None = "0001", kopf: str = "") -> bytes:
    def leute(ll):
        return ", ".join(f"{Header(n, 'utf-8').encode() if not n.isascii() else n} <{a}>" for n, a in ll)
    z = []
    if status is not None:
        z += [f"X-Mozilla-Status: {status}", "X-Mozilla-Status2: 00000000"]
    z += [f"From: {leute([von])}", f"To: {leute(an)}"]
    if cc:
        z.append(f"Cc: {leute(cc)}")
    if bcc:
        z.append(f"Bcc: {leute(bcc)}")
    z += [f"Subject: {betreff if betreff.isascii() else Header(betreff, 'utf-8').encode()}", f"Date: {wann.strftime('%a, %d %b %Y %H:%M:%S %z')}", f"Message-ID: <{mid}>"]
    if auf:
        z += [f"In-Reply-To: <{auf}>", f"References: {bezuege or f'<{auf}>'}"]
    if kopf:
        z.append(kopf)
    z.append("MIME-Version: 1.0")

    def b64(d):
        return base64.encodebytes(d).decode()
    kern = f'Content-Type: text/plain; charset="utf-8"\nContent-Transfer-Encoding: base64\n\n{b64(text.encode())}'
    if html:
        kern = f'Content-Type: multipart/alternative; boundary="alt"\n\n--alt\n{kern}\n--alt\nContent-Type: text/html; charset="utf-8"\nContent-Transfer-Encoding: base64\n\n{b64(html.encode())}\n--alt--\n'
    if anhaenge:
        t = "".join(f'--mix\nContent-Type: {typ}; name="{n}"\nContent-Disposition: attachment; filename="{n}"\nContent-Transfer-Encoding: base64\n\n{b64(d)}\n' for n, typ, d in anhaenge)
        kern = f'Content-Type: multipart/mixed; boundary="mix"\n\n--mix\n{kern}\n{t}--mix--\n'
    return ("\n".join(z) + "\n" + kern).encode()


def geschichte() -> dict[str, dict[str, list[bytes]]]:
    """{Konto: {Ordner: [Mails]}}"""
    zone = dt.timezone(dt.timedelta(hours=1))

    def am(j, m, t, h=9, mi=0):
        return dt.datetime(j, m, t, h, mi, tzinfo=zone)
    P, D = "application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    v1 = docx(["Wartungsvertrag, Entwurf", "Vertragsnummer WV-88/2031", "Die jährliche Pauschale beträgt 1.250,00 EUR.", "Die Kündigungsfrist beträgt drei Monate."])
    v2 = docx(["Wartungsvertrag, Endfassung", "Vertragsnummer WV-88/2031", "Die jährliche Pauschale beträgt 1.390,00 EUR.", "Die Kündigungsfrist beträgt sechs Monate."])
    police = pdf(["Nordlicht Versicherung", "Versicherungsschein Nr. VN-2024/1187", "Wohngebäudeversicherung, Selbstbeteiligung 500,00 EUR", "Jahresbeitrag 612,40 EUR, fällig am 01.04.2024"])
    grund = "Mit freundlichen Grüßen"
    ein, ges, werk, wges = [], [], [], []
    ein.append(mail(KRAUSE, [ICH], "Ihre Unterlagen", f"Sehr geehrte Frau Berg,\n\nanbei erhalten Sie Ihre Unterlagen. Der Beitrag von 612,40 EUR ist bis zum 01.04.2024 zu überweisen.\n\n{grund}\nJonas Krause\nNordlicht Versicherung", am(2024, 3, 4), "nl1@nordlicht-vers.example", anhaenge=[("Unterlagen.pdf", P, police)]))
    ges.append(mail(ICH, [KRAUSE], "Frage zum Selbstbehalt", "Guten Tag Herr Krause,\n\ngilt die Selbstbeteiligung von 500 Euro auch bei Sturmschäden?\n\nViele Grüße\nAnna Berg", am(2024, 3, 11, 18), "ab1@post.example", bcc=[LIND]))
    ein.append(mail(LIND, [ICH], "Sturm vom Wochenende", "Liebe Frau Berg,\n\nam Haus hat der Sturm vom 23.11.2024 mehrere Ziegel gelöst. Bitte melden Sie das Ihrer Versicherung, Vertrag Nr. VN-2024/1187.\n\nHerzliche Grüße\nPetra Lind", am(2024, 11, 25), "li1@hausverwaltung-lind.example"))
    ges.append(mail(ICH, [KRAUSE], "Schadensmeldung", "Guten Tag Herr Krause,\n\nam 23.11.2024 sind am Dach Ziegel gelöst worden. Der Kostenvoranschlag folgt.\nWann kommt jemand vorbei?\n\nViele Grüße\nAnna Berg", am(2024, 11, 26, 8), "ab2@post.example", cc=[LIND]))
    ein.append(mail(KRAUSE, [ICH], "AW: Schadensmeldung", "Sehr geehrte Frau Berg,\n\nwir übernehmen die Kosten vollständig. Unsere Schadennummer: SC-440917. Der Gutachter kommt am 03.12.2024.\n\n" + grund + "\nJonas Krause\n\n"
                    "Am 26.11.2024 um 08:00 schrieb Anna Berg:\n> am 23.11.2024 sind am Dach Ziegel gelöst worden.\n> Wann kommt jemand vorbei?", am(2024, 11, 27), "nl2@nordlicht-vers.example", "ab2@post.example"))
    ein.append(mail(SCHMIDT, [ICH], "Angebot Dach", "Hallo Frau Berg,\n\nunser Angebot Nr. DF-5521 über 4.870,00 € liegt bei. Es gilt bis zum 20.12.2024.\n\nMfG\nMichael Schmidt\nDachbau Falk", am(2024, 11, 29), "df1@dachbau-falk.example",
                    anhaenge=[("Angebot_DF-5521.pdf", P, pdf(["Dachbau Falk", "Angebot Nr. DF-5521", "Dachreparatur, 38 Ziegel, Gerüst", "Gesamtbetrag 4.870,00 EUR", "Bezug: Versicherung VN-2024/1187"]))]))
    # Bezieht sich auf eine Mail, die im Bestand fehlt.
    ein.append(mail(KRAUSE, [ICH], "Ihr Schreiben vom 5. Dezember", "Sehr geehrte Frau Berg,\n\nzu SC-440917: Nach Prüfung können wir die Kosten nur abzüglich der Selbstbeteiligung von 500,00 EUR übernehmen. Wir erstatten 4.370,00 EUR.\n\n" + grund + "\nJonas Krause",
                    am(2024, 12, 12), "nl3@nordlicht-vers.example", "verloren-ab3@post.example"))
    ein.append(mail(KRAUSE, [ICH], "Gutachten", "Sehr geehrte Frau Berg,\n\ndas Gutachten finden Sie im Anhang.\n\n" + grund + "\nJonas Krause", am(2024, 12, 16), "nl4@nordlicht-vers.example", anhaenge=[("Scan_0007.png", "image/png", png())], status="0000"))
    ein.append(mail(SCHMIDT2, [ICH], "Turnier am Samstag", "Hallo Anna,\n\nspielst du am 14.06.2025 mit? Das Startgeld beträgt 15 Euro.\n\nLG\nMichael", am(2025, 6, 2), "to1@tennis-ost.example"))
    ein.append(mail(NEWS, [ICH], "Rosen im Angebot: Versicherung für Ihr Glück", "Unsere Rosen jetzt ab 9,90 €. Bis zum 30.06.2025.", am(2025, 6, 5), "gw1@gartenwelt.example", kopf="List-Unsubscribe: <https://gartenwelt.example/ab>", status="0000",
                    html='<html><body><h1>Rosen im Angebot</h1><img src="https://gartenwelt.example/zaehler.gif" width="1"><p>Jetzt ab <b>9,90 €</b> bis zum 30.06.2025.</p><script>alert("x")</script><p><a href="https://gartenwelt.example/rosen">Zum Garten</a></p></body></html>'))
    ein.append(mail(RUIZ, [ICH], "Reserva en agosto", "Hola Anna:\n\nLe confirmo la reserva del 10 de agosto de 2025. El importe es de 840,00 EUR, a pagar antes del 1 de julio de 2025.\n\nUn saludo\nLucía Ruiz", am(2025, 5, 20), "ca1@casa-azul.example", status="0005"))

    werk.append(mail(CARTER, [ICH2], "Maintenance contract draft", "Hi Anna,\n\nplease find the draft attached. Could you confirm the annual fee by May 15, 2025?\n\nBest regards\nOlivia Carter", am(2025, 5, 5), "bf1@brightfield.example", anhaenge=[("Wartungsvertrag.docx", D, v1)]))
    wges.append(mail(ICH2, [CARTER], "Re: Maintenance contract draft", "Hi Olivia,\n\nthe fee of EUR 1,250.00 is fine for us. We will sign by June 1, 2025.\n\nBest regards\nAnna Berg\n\nOn 5 May 2025 Olivia Carter wrote:\n> Could you confirm the annual fee by May 15, 2025?", am(2025, 5, 12), "wb1@werkraum.example", "bf1@brightfield.example"))
    werk.append(mail(CARTER, [ICH2], "Final version", "Hi Anna,\n\nhere is the final version for contract no. WV-88/2031. Note the updated fee.\n\nBest regards\nOlivia Carter", am(2025, 5, 28), "bf2@brightfield.example", "wb1@werkraum.example", "<bf1@brightfield.example> <wb1@werkraum.example>", anhaenge=[("Wartungsvertrag.docx", D, v2)]))
    wges.append(mail(ICH2, [CARTER], "Unterschrift", "Hi Olivia,\n\nwe have to postpone the signature. Is the fee of EUR 1,390.00 negotiable?\n\nBest regards\nAnna Berg", am(2025, 6, 3), "wb2@werkraum.example"))
    # Dieselbe Mail in beiden Konten und in zwei Ordnern: eine Nachricht, drei Fundorte.
    beide = mail(LIND, [ICH, ICH2], "Schlüsselübergabe", "Liebe Frau Berg,\n\ndie Schlüssel liegen ab dem 02.07.2025 bereit.\n\nHerzliche Grüße\nPetra Lind", am(2025, 6, 25), "li2@hausverwaltung-lind.example")
    ein.append(beide)
    werk.append(beide.replace(b"X-Mozilla-Status: 0001", b"X-Mozilla-Status: 0000"))
    geloescht = mail(NEWS, [ICH], "Gelöschte Werbung", "Schon gelöscht.", am(2025, 6, 7), "gw2@gartenwelt.example", status="0009")
    return {"post.example": {"INBOX": ein + [geloescht], "Sent": ges, "Archives.sbd/2025": [beide]}, "werkraum.example": {"INBOX": werk, "Gesendet": wges}}


def als_mbox(mails: list[bytes]) -> bytes:
    return b"".join(b"From - Mon Jan 01 00:00:00 2024\n" + m.rstrip(b"\n") + b"\n\n" for m in mails)


def thunderbird(ziel: Path) -> Path:
    """Legt ein erfundenes Thunderbird-Profil an und gibt den Ordner mit den Konten zurück."""
    profil = Path(ziel) / "Profiles" / "beispiel.default"
    for konto, ordner in geschichte().items():
        for name, mails in ordner.items():
            f = profil / "ImapMail" / konto / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(als_mbox(mails))
            Path(str(f) + ".msf").write_text("// Beispiel")
    zeilen = []
    for i, (konto, adr) in enumerate((("post.example", ICH[1]), ("werkraum.example", ICH2[1])), 1):
        zeilen += [f'user_pref("mail.server.server{i}.directory-rel", "[ProfD]ImapMail/{konto}");', f'user_pref("mail.server.server{i}.name", "{adr}");', f'user_pref("mail.server.server{i}.type", "imap");',
                   f'user_pref("mail.account.account{i}.server", "server{i}");', f'user_pref("mail.account.account{i}.identities", "id{i}");', f'user_pref("mail.identity.id{i}.useremail", "{adr}");']
    (profil / "prefs.js").write_text("\n".join(zeilen), encoding="utf-8")
    return profil / "ImapMail"


# ---------------------------------------------------------------- große Mengen für Messungen
_WORT = ("Termin Rechnung Vertrag Lieferung Projekt Angebot Bestellung Zahlung Unterlagen Besprechung Protokoll Änderung Kündigung Verlängerung Mietvertrag Handwerker Heizung Rückfrage Freigabe Bericht Entwurf Lager Versand "
         "schedule invoice delivery meeting update draft budget report supplier shipment approval deadline contract review feedback planning support customer release factura reunión entrega").split()
_SATZ = ("Vielen Dank für Ihre Nachricht zum Thema {}.", "Bitte prüfen Sie {} bis Ende der Woche.", "Wir haben {} und {} noch einmal abgeglichen.", "Please have a look at the {} and the {}.", "Könnten Sie mir {} zusenden?", "Die Unterlagen zu {} liegen im Büro.",
         "Bezüglich {} gibt es noch eine offene Frage.", "The {} will follow next week.", "Der Betrag von {},{} EUR wurde überwiesen.")


def massenmails(anzahl: int, saat: int = 7):
    """Zufällige, aber bei gleicher Saat immer gleiche Mails in Gesprächen."""
    r = random.Random(saat)
    leute = [(f"{v} {n}", f"{v}.{n}@firma{r.randrange(400)}.example".lower()) for v in "Paul Mia Jan Lea Tom Eva Max Ida Ben Zoe Kim Ada Leo Uta Kai".split() for n in "Adler Brandt Conrad Dietz Ebert Fuchs Graf Horn Imhof Jahn Kern Lenz Maurer Nagel Otto Pohl Quast Renz Sauer Thal Ulrich Vogt Wolf Zander".split()]
    silben = "ba be bi bo da de du fa fe go ha ka ke ki la le lo ma me mo na ne ni pa pe ra re ri ro sa se so ta te ti to wa we zu".split()
    selten = ["".join(r.choice(silben) for _ in range(r.randrange(3, 6))) for _ in range(30000)]
    t0 = dt.datetime(2015, 1, 1, tzinfo=dt.timezone.utc)
    faden: list = []
    for i in range(anzahl):
        neu = not faden or r.random() < 0.35
        if neu:
            partner = r.choice(leute)
            faden = [f"{r.choice(_WORT)} {r.choice(_WORT)} {r.choice(selten)}", partner, [], ""]
        thema, partner, ids, letzter = faden
        von, an = ((ICH, partner) if r.random() < 0.4 else (partner, ICH))
        saetze = []
        for _ in range(r.randrange(4, 28)):
            s = r.choice(_SATZ)
            saetze.append(s.format(*[str(r.randrange(10, 9999)), f"{r.randrange(100):02d}"] if "EUR" in s else [r.choice(_WORT), r.choice(selten)]))
        text = " ".join(saetze) + f"\n\nVorgang {r.randrange(10**6, 10**7)}\n\nViele Grüße\n{von[0]}"
        if letzter and r.random() < 0.7:
            text += f"\n\nAm {r.randrange(1, 29)}.{r.randrange(1, 13)}.2020 schrieb {an[0]}:\n" + "\n".join("> " + z for z in letzter.split("\n"))
        mid = f"m{i}@beispiel.example"
        anh = [(f"Dokument_{i}.pdf", "application/pdf", pdf([r.choice(_WORT) + " " + r.choice(selten) for _ in range(20)]))] if r.random() < 0.04 else ()
        yield mail(von, [an], ("AW: " if ids else "") + thema, text, t0 + dt.timedelta(minutes=57 * i), mid, ids[-1] if ids else "", " ".join(f"<{x}>" for x in ids[-10:]), anhaenge=anh, status=r.choice(("0001", "0001", "0000", "0005")),
                   html=f"<html><body><p>{text}</p></body></html>" if r.random() < 0.3 else "", kopf="List-Id: <liste.example>" if r.random() < 0.08 else "")
        faden = [thema, partner, ids + [mid], text.split("\n\nAm ")[0]]
