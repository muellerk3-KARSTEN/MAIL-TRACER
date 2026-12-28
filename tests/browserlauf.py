"""Bedienung im echten Browser (Chromium über Playwright): die Hauptwege mit erfundenen Mails.

  python tests/browserlauf.py [Ordner für Bilder]
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
from mailtrace import beispiel  # noqa: E402

BILDER = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ok, schlecht, fremd = 0, [], []


def pruefe(name, bedingung, mehr=""):
    global ok
    if bedingung:
        ok += 1
    else:
        schlecht.append(name)
    print(("ok      " if bedingung else "FEHLER  ") + name + (f"  [{mehr}]" if mehr and not bedingung else ""))


class Programm:
    def __init__(self, ordner):
        self.umgebung = {**os.environ, "MAILTRACE_KONFIG": str(ordner / "konfig"), "MAILTRACE_THUNDERBIRD": str(ordner / "tb"), "MAILTRACE_OHNE_FENSTER": "1", "MAILTRACE_ZEIGE_ADRESSE": "1", "MAILTRACE_PORT": "0", "HOME": str(ordner), "USERPROFILE": str(ordner)}
        self.an()

    def an(self):
        self.p = subprocess.Popen([sys.executable, "-m", "mailtrace"], cwd=WURZEL, env=self.umgebung, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        self.adresse = self.p.stdout.readline().strip()

    def aus(self):
        self.p.terminate()
        self.p.wait(20)


def main():
    t = Path(tempfile.mkdtemp())
    beispiel.thunderbird(t / "tb")
    vorher = {f: f.read_bytes() for f in (t / "tb").rglob("*") if f.is_file()}
    prog = Programm(t)
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel=os.environ.get("MAILTRACE_PROBE_KANAL") or None)
        kontext = b.new_context(viewport={"width": 1500, "height": 900}, locale="de-DE", accept_downloads=True)
        s = kontext.new_page()
        s.set_default_timeout(12000)
        fehler = []
        s.on("pageerror", lambda e: fehler.append(str(e)))
        s.on("console", lambda m: fehler.append(m.text) if m.type == "error" and "400" not in m.text else None)
        kontext.on("request", lambda r: fremd.append(r.url) if r.url.startswith(("http", "ws")) and not r.url.startswith("http://127.0.0.1") else None)

        def bild(n):
            if BILDER:
                BILDER.mkdir(parents=True, exist_ok=True)
                s.screenshot(path=str(BILDER / f"{n}.png"))

        def suche(text, zahl=None, warte=None):
            s.fill("#suche", text)
            s.keyboard.press("Enter")
            if zahl is not None:
                try:
                    s.wait_for_function("([z]) => document.querySelector('#anzahl')?.textContent.replace(/\\D/g,'') === String(z)", arg=[zahl], timeout=4000)
                except Exception:
                    return False
            else:
                s.wait_for_timeout(500)
            return True

        # ---- Einstieg: Thunderbird, Passwort, Einlesen
        s.goto(prog.adresse)
        s.wait_for_selector(".wahl")
        bild("01-einstieg")
        s.click("text=Mails einlesen")
        s.wait_for_selector("text=anna.berg@post.example")
        bild("02-quelle")
        pruefe("Thunderbird-Konten werden gefunden", s.locator(".wahl input[type=checkbox]").count() == 2)
        pruefe("Kein Konto ist vorab ausgewählt", s.locator(".wahl input[type=checkbox]:checked").count() == 0)
        s.click("button:has-text('Weiter')")
        pruefe("Ohne Auswahl geht es nicht weiter", s.locator("text=Bitte zuerst eine Quelle wählen").is_visible())
        for k in s.locator(".wahl input[type=checkbox]").all():
            k.check()
        s.click("button:has-text('Weiter')")
        s.click("button:has-text('Dienstlich')")
        pruefe("Dienstlich verlangt eine Freigabe", s.locator("text=Wer hat es wann freigegeben").is_visible())
        s.click("button:has-text('Privat')")
        s.click("button:has-text('Anlegen und einlesen')")
        pruefe("Leeres Passwort wird erklärt", s.locator("text=Bitte ein Passwort eingeben").is_visible())
        for f in s.locator("input[type=password]").all():
            f.fill("probe-passwort")
        bild("03-ort")
        s.click("button:has-text('Anlegen und einlesen')")
        s.wait_for_selector(".z .wer", timeout=20000)
        pruefe("Nach dem Einlesen stehen 16 Mails da", suche("", 16), s.text_content("#anzahl"))
        s.wait_for_function("() => document.getElementById('lauf').hidden", timeout=20000)
        pruefe("Adressen aus Thunderbird sind übernommen, keine Rückfrage", s.locator("dialog[open]").count() == 0)
        pruefe("Quelldateien sind unverändert", all(f.read_bytes() == d for f, d in vorher.items()))

        # ---- Suchen
        for text, n in (("VN-2024/1187", 3), ("VN20241187", 3), ("police ODER versicherungsschein", 1), ("ist:gesendet hat:frage ist:unbeantwortet", 2), ("von:schmidt", 2), ("anhang:gutachten", 0), ("*vertrag*", 3)):
            pruefe(f"Suche {text!r} findet {n}", suche(text, n), s.text_content("#anzahl"))
        suche("anhang:gutachten")
        s.click("text=Ansehen")
        s.wait_for_function("() => document.querySelector('#anzahl').textContent.startsWith('1 ')")
        pruefe("Ungewisse Mail wird gezeigt", "Gutachten" in s.text_content(".z"))
        s.fill("#suche", "datum:gestrn")
        s.wait_for_selector("#suchfehler")
        pruefe("Fehlerhafte Abfrage: Meldung statt Abbruch, Liste bleibt", s.locator(".z").count() > 0 and s.get_attribute("#suche", "aria-invalid") == "true")
        suche("vertrag", 1)
        s.click("button:has-text('zusammengesetzten Wörtern')")
        pruefe("Vorschlag erweitert auf zusammengesetzte Wörter", s.input_value("#suche") == "*vertrag*")

        # ---- Recherche, Filter, Zusammenhang
        s.click("[data-l=recherche]")
        suche("", 16)
        s.click(".nav .zeile:has-text('Jonas Krause')")
        s.wait_for_function("() => document.querySelector('#anzahl').textContent.startsWith('4 ')")
        pruefe("Filter klickt eine Bedingung dazu", "von:j.krause" in s.input_value("#suche"))
        s.click(".chip button")
        pruefe("Bedingung lässt sich einzeln entfernen", suche("", 16) and s.input_value("#suche") == "")
        suche("dach", 3)
        s.click(".z >> nth=0")
        s.wait_for_selector(".mail h1")
        s.wait_for_timeout(300)
        bild("04-recherche")
        suche("SC-440917", 2)
        s.click(".z:has-text('Ihr Schreiben')")
        s.wait_for_selector(".mail h1:has-text('Ihr Schreiben')")
        pruefe("Fehlende Vorgängermail wird gezeigt", s.locator(".spur .fehlt").count() == 1 and s.locator(".mail .hinweis:has-text('im Bestand fehlt')").count() == 1)
        pruefe("Zusammenhang über gleiche Nummer mit Grund", s.locator(".verbund button:has-text('gleiche Nummer SC-440917')").count() >= 1)
        bild("05-zusammenhang")
        s.click(".funde button:has-text('4.370,00')")
        s.wait_for_function("() => document.querySelector('#suche').value.startsWith('betrag:')")
        pruefe("Klick auf Betrag sucht ihn überall", "betrag:4370.00eur" == s.input_value("#suche"), s.input_value("#suche"))

        # ---- Einheiten
        suche("", 16)
        s.click(".listenkopf button:has-text('Dokumente')")
        s.wait_for_function("() => document.querySelector('#anzahl').textContent.startsWith('5 ')")
        pruefe("Dokumente: 5 Dateien, Scan mit Grund", s.locator(".z:has-text('Texterkennung')").count() == 1)
        s.click(".listenkopf button:has-text('Gespräche')")
        s.wait_for_function("() => document.querySelector('#anzahl').textContent.startsWith('13 ')")
        pruefe("Gespräche: 13 Gruppen", True)
        s.click(".listenkopf button:has-text('Mails')")

        # ---- Grafische Suche und Text sind dasselbe
        suche("(rosen ODER ziegel~) NICHT von:lind betrag:1..5000")
        s.click("button:has-text('Grafisch')")
        s.wait_for_selector(".bau .bz")
        bild("06-grafisch")
        pruefe("Grafische Suche zeigt die Abfrage", s.locator(".bg.oder").count() == 1 and s.locator(".bz select").count() >= 8)
        suche("")
        s.wait_for_timeout(300)
        s.locator(".suchfeld button:has-text('Grafisch')").focus()
        s.click(".bau button:has-text('Bedingung hinzufügen')")
        s.locator(".bau .bz select").nth(1).select_option("betrag")
        s.locator(".bau input").last.fill("500")
        s.wait_for_function("() => document.querySelector('#suche').value === 'betrag:500'", timeout=4000)
        pruefe("Zeile in der grafischen Suche wird zu Text", True)
        pruefe("Fokus bleibt beim Tippen im Feld", s.evaluate("document.activeElement.closest('.bau') !== null"))
        s.click("button:has-text('Grafisch')")

        # ---- Mail mit HTML: nichts Fremdes
        suche("rosen", 1)
        s.click(".z >> nth=0")
        s.wait_for_selector(".mail h1:has-text('Rosen')")
        s.click(".mail .gruppe button:has-text('Gestaltet')")
        r = s.frame_locator(".mail iframe")
        r.locator("h1").wait_for()
        pruefe("Gestaltete Ansicht ohne Skript, Bild und Verweisziel", r.locator("script").count() == 0 and r.locator("a[href]").count() == 0 and r.locator("img[src]").count() == 0)
        pruefe("Zählpixel wird gemeldet", s.locator("text=Zählpixel").count() == 1)
        bild("07-gestaltet")
        s.click(".mail .gruppe button:has-text('Text')")

        # ---- Speichern, Ausgeben
        suche("typ:word", 2)
        s.click(".z >> nth=0")
        s.wait_for_selector(".anhang")
        with s.expect_download() as d:
            s.click(".anhang button:has-text('Speichern')")
        pruefe("Anhang lässt sich speichern", Path(d.value.path()).read_bytes()[:2] == b"PK")
        with s.expect_download() as d:
            s.click("button:has-text('Original speichern')")
            pruefe("Ausgabe warnt vor unverschlüsselter Datei", s.locator("dialog .hinweis:has-text('unverschlüsselt')").is_visible())
            s.click("dialog button[type=submit]")
        pruefe("Original kommt als EML ohne Verwaltungszeilen", b"X-Mozilla" not in Path(d.value.path()).read_bytes() and b"Message-ID" in Path(d.value.path()).read_bytes())
        with s.expect_download() as d:
            s.click("button:has-text('Als Tabelle ausgeben')")
            s.click("dialog button[type=submit]")
        pruefe("Trefferliste als CSV", Path(d.value.path()).read_text("utf-8-sig").count("\n") == 3)

        # ---- Suche speichern
        s.click("button:has-text('Suche speichern')")
        s.locator("dialog input").fill("Verträge")
        s.keyboard.press("Enter")
        s.click(".reiter button:has-text('Ordner')")
        s.wait_for_selector(".nav .paar:has-text('Verträge')")
        suche("", 16)
        s.click(".nav .paar .zeile")
        s.wait_for_function("() => document.querySelector('#anzahl').textContent.startsWith('2 ')")
        pruefe("Gespeicherte Suche wirkt wie ein Ordner", True)

        # ---- Tastatur und Fokus
        suche("", 16)
        s.locator(".rolle").focus()
        s.keyboard.press("ArrowDown")
        s.keyboard.press("ArrowDown")
        s.wait_for_selector(".mail h1:has-text('Rosen')")
        pruefe("Pfeiltasten öffnen die nächste Mail", s.locator(".z.an").count() == 1)
        s.keyboard.press("/")
        pruefe("Schrägstrich springt in die Suche", s.evaluate("document.activeElement.id") == "suche")
        s.locator(".teiler").nth(1).focus()
        w = s.locator(".liste").bounding_box()["width"]
        s.keyboard.press("ArrowRight")
        s.keyboard.press("ArrowRight")
        pruefe("Bereichsbreite per Tastatur", s.locator(".liste").bounding_box()["width"] > w + 20)
        breite = s.locator(".liste").bounding_box()["width"]

        # ---- Breit, dunkel, Sprachen, schmal
        s.click("[data-l=breit]")
        s.wait_for_timeout(200)
        pruefe("Layout Breit: Mail unter der Liste", s.locator(".lesen").bounding_box()["y"] > s.locator(".liste").bounding_box()["y"] + 200)
        bild("08-breit")
        s.click("button:has-text('Einstellungen')")
        s.click("dialog button:has-text('Dunkel')")
        s.click("dialog button:has-text('Kompakt')")
        bild("09-einstellungen-dunkel")
        s.click("dialog button:has-text('Schließen')")
        s.click("[data-l=recherche]")
        suche("ziegel", 4)
        s.click(".z >> nth=0")
        s.wait_for_timeout(300)
        bild("10-dunkel")
        for sp, wort in (("English", "Research"), ("Español", "Investigación"), ("Deutsch", "Recherche")):
            s.locator(".kopf > button").last.click()
            s.click(f"dialog button:has-text('{sp}')")
            s.wait_for_selector(f"[data-l=recherche]:has-text('{wort}')")
            s.locator("dialog button").first.click()
            pruefe(f"{sp}: umgestellt, Suche bleibt stehen", s.input_value("#suche") == "ziegel")
            if sp == "English":
                bild("11-englisch")
        for br in (320, 700, 1024, 1900):
            s.set_viewport_size({"width": br, "height": 800})
            s.wait_for_timeout(200)
            ueber = s.evaluate("[...document.querySelectorAll('button,input,select')].filter(e => { const r = e.getBoundingClientRect(); return r.width && getComputedStyle(e).visibility !== 'hidden' && !e.closest('.bereich') && (r.right > innerWidth + 1 || r.left < -1); }).map(e => e.textContent || e.id)")
            pruefe(f"Breite {br}: kein Bedienelement außerhalb", not ueber and s.evaluate("document.documentElement.scrollWidth <= innerWidth"), str(ueber))
        s.set_viewport_size({"width": 390, "height": 800})
        s.click(".schmal button:has-text('Liste')")
        s.click(".z >> nth=1")
        s.wait_for_selector(".mail h1")
        pruefe("Schmal: Mail füllt das Fenster, Rückweg sichtbar", s.locator(".zurueck >> nth=0").is_visible())
        bild("12-schmal")
        s.set_viewport_size({"width": 1500, "height": 900})

        # ---- Datei hineinziehen
        eml = beispiel.mail(("Test", "t@probe.example"), [beispiel.ICH], "Hineingezogen", "Ein kiebitzgrünes Wort.", __import__("datetime").datetime(2025, 1, 2, tzinfo=__import__("datetime").timezone.utc), "zieh1@probe.example", status=None)
        s.evaluate("""([d]) => { const dt = new DataTransfer(); dt.items.add(new File([d], 'neu.eml')); document.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true })); }""", [eml.decode()])
        s.wait_for_selector("#meldung:has-text('Neue Mails: 1')")
        pruefe("Hineingezogene EML ist sofort durchsuchbar", suche("kiebitzgrünes", 1))

        # ---- Vorgänge
        s.click("[aria-label=Bereiche] button:has-text('Vorgänge')")
        suche("")
        s.wait_for_selector(".wliste .vz")
        pruefe("Drei Vorgänge stehen da", s.locator(".wliste .vz").count() == 3, str(s.locator(".wliste .vz").count()))
        s.click(".wliste .vz:has-text('Schadensmeldung')")
        s.wait_for_selector(".akte h1:has-text('Schadensmeldung')")
        s.wait_for_timeout(200)
        bild("13-vorgang")
        pruefe("Akte zeigt Widerspruch mit beiden Textstellen", s.locator("#t-wider .wider:has-text('vollständig'):has-text('nur abzüglich')").count() == 1)
        s.click("#t-wider .wider .beleg >> nth=1")
        s.wait_for_selector(".wflaeche .mail h1:has-text('Ihr Schreiben')")
        pruefe("Klick auf den Beleg führt zur markierten Textstelle", "nur abzüglich" in (s.text_content(".wflaeche .mail mark") or ""))
        bild("14-beleg")
        s.click("button:has-text('Mail schließen')")
        s.locator(".regler input").focus()
        s.keyboard.press("ArrowLeft")
        s.wait_for_selector(".regler.an")
        s.wait_for_timeout(300)
        pruefe("Zeitregler: damals galt die Zusage noch, kein Widerspruch", s.locator("#t-offen .aussage:has-text('vollständig')").count() == 1 and s.locator("#t-wider .wider").count() == 0)
        bild("15-stichtag")
        s.click("button:has-text('Zurück zu heute')")
        s.wait_for_selector(".regler:not(.an)")
        s.click("#t-netz button:has-text('Tabelle')")
        pruefe("Beziehungen als Tabelle mit Grund", s.locator("#t-netz table:has-text('SC-440917')").count() == 1)
        s.click("#t-netz button:has-text('Bild')")
        pruefe("Beziehungen als Bild", s.locator(".netz circle").count() == 3 and s.locator(".netz .kante").count() >= 2)
        s.click(".akte button:has-text('Umbenennen')")
        s.fill("dialog input", "Sturmschaden 2024")
        s.keyboard.press("Enter")
        s.wait_for_selector(".akte h1:has-text('Sturmschaden 2024')")
        s.fill("#t-notizen textarea", "Am Telefon nachgefragt")
        s.click("button:has-text('Notiz speichern')")
        s.wait_for_selector(".notiz:has-text('Am Telefon')")
        for art, anfang in (("PDF", b"%PDF"), ("Markdown", b"# Vorgangsakte"), ("Daten (JSON)", b"{")):
            with s.expect_download() as d:
                s.click(".akte button:has-text('Bericht')")
                s.click(f"dialog button:has-text('{art}')")
                s.click("dialog button[type=submit]")
            pruefe(f"Bericht als {art}", Path(d.value.path()).read_bytes().startswith(anfang))
        with s.expect_download() as d:
            s.click(".akte button:has-text('Bericht')")
            s.click("dialog button:has-text('HTML')")
            s.click("dialog button:has-text('Mit Passwort')")
            for f in s.locator("dialog input[type=password]").all():
                f.fill("bericht-passwort")
            bild("16-bericht")
            s.click("dialog button[type=submit]")
        geschuetzt = t / "geschuetzt.html"
        geschuetzt.write_bytes(Path(d.value.path()).read_bytes())
        pruefe("Geschützter Bericht enthält keinen Klartext", b"Krause" not in geschuetzt.read_bytes() and d.value.suggested_filename.endswith("(Passwort).html"))
        x = kontext.new_page()
        x.goto(geschuetzt.as_uri())
        x.fill("#p", "falsch-falsch")
        x.keyboard.press("Enter")
        x.wait_for_function("() => document.getElementById('m').textContent.includes('stimmt nicht')")
        x.fill("#p", "bericht-passwort")
        x.keyboard.press("Enter")
        pruefe("Geschützter Bericht öffnet sich im Browser", x.frame_locator("#inhalt").locator("text=Sturmschaden 2024").first.text_content(timeout=15000) is not None)
        x.close()

        # ---- Entdeckungen: bestätigen verbindet zwei Vorgänge, zurücknehmen trennt sie wieder
        s.click("[aria-label=Bereiche] button:has-text('Entdeckungen')")
        s.wait_for_selector(".karte:has-text('Sturm vom Wochenende')")
        bild("17-entdeckungen")
        s.click(".karte:has-text('Sturm vom Wochenende'):has-text('Schadensmeldung') button:has-text('Gehört zusammen')")
        s.wait_for_selector("#meldung:has-text('Verbunden')")
        s.click("[aria-label=Bereiche] button:has-text('Vorgänge')")
        s.wait_for_selector(".wliste .vz:has-text('6 Mails')")
        pruefe("Bestätigte Verbindung führt zwei Vorgänge zusammen, eigener Titel bleibt", s.locator(".wliste .vz:has-text('Sturmschaden 2024')").count() == 1 and s.locator(".wliste .vz").count() == 2)
        s.click(".wliste .vz:has-text('Sturmschaden 2024')")
        s.wait_for_selector("#t-verlauf li:has-text('Angebot Dach')")
        s.wait_for_timeout(200)
        bild("18-verbunden")
        s.click("#t-verlauf > ol > li:has-text('Angebot Dach') >> button:has-text('Gehört nicht dazu')")
        s.click("dialog button:has-text('Herauslösen')")
        s.wait_for_selector("#meldung:has-text('Herausgelöst')")
        pruefe("Herausgelöste Mail bekommt eine eigene Akte", s.locator(".wliste .vz:has-text('Angebot Dach')").count() == 1 and s.locator(".wliste .vz:has-text('5 Mails')").count() == 1)
        s.locator(".kopf > button").last.click()
        s.click("dialog button:has-text('Meine Entscheidungen')")
        s.wait_for_selector("dialog .karte")
        while s.locator("dialog .karte button").count():
            n = s.locator("dialog .karte button").count()
            s.locator("dialog .karte button").first.click()
            s.wait_for_function("([n]) => document.querySelectorAll('dialog .karte button').length < n", arg=[n])
        s.locator("dialog button").first.click()
        s.wait_for_selector(".wliste .vz:has-text('Schadensmeldung')")
        pruefe("Alle Entscheidungen zurückgenommen: Ausgangslage", s.locator(".wliste .vz").count() == 3)

        # ---- Personen, Themen
        s.click("[aria-label=Bereiche] button:has-text('Personen')")
        s.fill(".wkopf input", "krause")
        s.click(".wliste .vz:has-text('Jonas Krause')")
        s.wait_for_selector(".akte h1:has-text('Jonas Krause')")
        bild("19-person")
        pruefe("Personenprofil nennt Vorgänge", s.locator(".akte .verweis:has-text('Schadensmeldung')").count() == 1)
        s.click("[aria-label=Bereiche] button:has-text('Themen')")
        s.wait_for_selector(".wkopf")
        pruefe("Themen öffnen ohne Fehler", s.locator(".wliste").count() == 1)

        # ---- Praxistest
        s.click("[aria-label=Bereiche] button:has-text('Praxistest')")
        s.wait_for_selector(".frage")
        pruefe("Praxistest: 30 Fragen", s.locator(".frage").count() == 30)
        bild("20-praxistest")
        s.click(".frage button >> nth=0")
        s.wait_for_selector(".testleiste")
        suche("DF-5521", 1)
        s.click(".testleiste button:has-text('Gefunden') >> nth=0")
        s.locator("dialog input[type=number]").first.fill("1")
        s.click("dialog button:has-text('Speichern')")
        s.wait_for_selector(".frage.fertig:has-text('1 übersehen')")
        with s.expect_download() as d:
            s.click("button:has-text('Ergebnis ausgeben')")
            s.click("dialog button[type=submit]")
        e = Path(d.value.path()).read_text("utf-8")
        pruefe("Praxistest-Ausgabe enthält nur Zahlen", "DF-5521" not in e and "| 1 | Gefunden | 1 |" in e, e[:200])

        # ---- Vergleich, Tabelle, Entfernen
        s.click("[aria-label=Bereiche] button:has-text('Mails')")
        suche("ziegel", 4)
        s.click("button:has-text('Vergleichen')")
        suche("von:schmidt", 2)
        s.wait_for_selector(".hinweis:has-text('weggefallen')")
        pruefe("Vergleich zweier Suchen", s.locator(".hinweis:has-text('1 neu'):has-text('3 weggefallen')").count() == 1, s.text_content(".hinweis"))
        s.click("button:has-text('Vergleich beenden')")
        suche("kiebitzgrünes", 1)
        s.click("button:has-text('Treffer entfernen')")
        s.wait_for_selector("dialog:has-text('In Thunderbird und in deinen Dateien ändert sich nichts')")
        bild("21-entfernen")
        s.click("dialog button:has-text('1 Mail entfernen')")
        s.wait_for_selector("#meldung:has-text('1 Mail entfernt')", timeout=30000)
        pruefe("Entfernte Mail ist weg", suche("kiebitzgrünes", 0) and suche("", 16))
        s.locator(".kopf > button").last.click()
        s.click("dialog button:has-text('Tabelle')")
        s.locator("dialog button").first.click()
        s.wait_for_selector(".z.tab")
        bild("22-tabelle")
        pruefe("Tabellenansicht mit Spaltenkopf", s.locator(".spaltenkopf span").count() == 4)
        s.locator(".kopf > button").last.click()
        s.click("dialog button:has-text('Kompakt')")
        s.click("dialog button:has-text('Als eigenes Layout speichern')")
        s.fill("dialog input", "Mein Layout")
        s.keyboard.press("Enter")
        s.wait_for_selector(".lay.an:has-text('Mein Layout')")
        s.click("[data-l=recherche]")

        # ---- Sicherung, Prüfung, Wiederherstellung über die Oberfläche
        (t / "sicher").mkdir()
        s.evaluate("""([p]) => fetch('/api/sichern', { method: 'POST', headers: { 'X-MailTrace': '1' }, body: JSON.stringify({ pfad: p }) }).then(r => r.json())""", [str(t / "sicher")])
        sicherung = next((t / "sicher").iterdir())
        stand_vorher = {f.name: f.read_bytes() for f in sicherung.iterdir()}
        s.locator(".kopf > button").last.click()
        s.click("dialog button:has-text('Sicherung prüfen')")
        # Bis zum Ordner klicken: Einstieg ist der eigene Ordner (HOME zeigt auf den Prüfordner).
        s.click("dialog .ordnerliste button >> nth=0")
        s.click("dialog .ordnerliste button:has-text('sicher')")
        s.click("dialog .ordnerliste button:has-text('MailTrace-Sicherung')")
        s.wait_for_selector("dialog .reihe span:has-text('MailTrace-Sicherung')")
        s.click("dialog button:has-text('Diese Sicherung prüfen')")
        s.wait_for_selector("dialog form input[type=password]")
        s.fill("dialog input[type=password]", "probe-passwort")
        s.keyboard.press("Enter")
        s.wait_for_selector("dialog .gut:has-text('16 Mails')", timeout=20000)
        bild("23-wiederherstellen")
        s.locator("dialog input").fill(str(t / "zurueck"))
        s.click("dialog button:has-text('Wiederherstellen und öffnen')")
        s.wait_for_selector("#meldung:has-text('Wiederhergestellt')", timeout=20000)
        pruefe("Wiederhergestellter Bestand ist geöffnet und vollständig", suche("", 16) and suche("VN-2024/1187", 3))
        pruefe("Sicherung selbst unverändert", {f.name: f.read_bytes() for f in sicherung.iterdir()} == stand_vorher)

        # ---- Neustart: Passwort, Layout, gespeicherte Suche
        s.wait_for_timeout(400)
        prog.aus()
        prog.an()
        s.goto(prog.adresse)
        s.wait_for_selector("input[type=password]")
        s.fill("input[type=password]", "falsch-falsch")
        s.keyboard.press("Enter")
        s.wait_for_selector("text=Das Passwort stimmt nicht")
        s.fill("input[type=password]", "probe-passwort")
        s.keyboard.press("Enter")
        s.wait_for_selector(".z .wer")
        pruefe("Nach Neustart: Layout, Breite, Farbe und Dichte erhalten", s.get_attribute("html", "data-farbe") == "dunkel" and abs(s.locator(".liste").bounding_box()["width"] - breite) < 2 and s.locator(".dichte-kompakt").count() == 1)
        s.click(".reiter button:has-text('Ordner')")
        pruefe("Nach Neustart: gespeicherte Suche da", s.locator(".nav .paar:has-text('Verträge')").count() == 1)
        ges = b"".join(f.read_bytes() for f in t.rglob("bestand.db*"))
        pruefe("Bestand verschlüsselt: kein Klartext auf der Platte", b"kiebitz" not in ges and b"Nordlicht" not in ges and b"SQLite format" not in ges)
        kf = " ".join(f.read_text("utf-8", "replace") for f in (t / "konfig").rglob("*") if f.is_file())
        pruefe("Einstellungen und Protokoll ohne Mailinhalte", "Nordlicht" not in kf and "kiebitz" not in kf.lower())
        pruefe("Keine Fehler im Browser", not fehler, json.dumps(fehler[:3]))
        pruefe("Keine Verbindung nach außen", not fremd, str(fremd[:3]))
        b.close()
    prog.aus()
    print(f"\n{ok} bestanden, {len(schlecht)} fehlgeschlagen", *schlecht, sep="\n  " if schlecht else "")
    return bool(schlecht)


if __name__ == "__main__":
    a = time.time()
    r = main()
    print(f"{time.time() - a:.0f} s")
    sys.exit(r)
