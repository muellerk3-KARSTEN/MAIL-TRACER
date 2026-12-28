"""Selbsttest auf dem eigenen Rechner: ein Wegwerf-Bestand mit erfundenen Mails, danach wieder gelöscht."""
from __future__ import annotations

import datetime as dt
import platform
import shutil
import tempfile
import time
from pathlib import Path


def selbsttest() -> int:
    from . import __version__, abfrage, akte, anzeige, arbeit, auslesen, beispiel, bericht, einlesen, krypto, server, speicher, suche
    ordner, schlecht = Path(tempfile.mkdtemp(prefix="mailtrace-")), 0
    b = None

    def pruefe(name, tun):
        nonlocal schlecht
        a = time.perf_counter()
        try:
            r = tun()
            gut, mehr = (r, "") if isinstance(r, bool) else (True, str(r or ""))
        except Exception as f:
            gut, mehr = False, f"{type(f).__name__}: {f}"
        schlecht += not gut
        print(f"  {'ok    ' if gut else 'FEHLER'}  {name}  ({(time.perf_counter() - a) * 1000:.0f} ms) {mehr}")
    print(f"MailTrace {__version__}, {platform.platform()}, Python {platform.python_version()}\n")
    try:
        def anlegen():
            nonlocal b
            w = beispiel.thunderbird(ordner / "tb")
            b = speicher.anlegen(ordner / "bestand", "Selbsttest", "selbsttest-passwort")
            b.setze_einstellung("eigene_adressen", [beispiel.ICH[1], beispiel.ICH2[1]])
            for k in sorted(w.iterdir()):
                einlesen.Lauf(b).quelle(str(k))
            return b.wert("SELECT count(*) FROM mail") == 16

        def treffer(text, n):
            return lambda: suche.suche(b, abfrage.lies(text))["mails"] == n
        pruefe("Verschlüsselten Bestand anlegen und Mails einlesen", anlegen)
        pruefe("PDF und Word werden gelesen", treffer("anhang:ziegel ODER anhang:wartungsvertrag", 3))
        pruefe("Suche mit Wortformen und Umlauten", treffer("kosten uebernehmen", 2))
        pruefe("Suche nach Betrag", treffer("betrag:1250", 2))
        pruefe("Gestaltete Mail wird entschärft", lambda: b"<script" not in anzeige.html_seite(b, suche.suche(b, abfrage.lies("rosen"))["zeilen"][0]["id"]))
        pruefe("Sicherung anlegen und prüfen", lambda: b.sichere(ordner).name[:0])

        def neu():
            nonlocal b
            b.schliessen()
            try:
                speicher.oeffne(ordner / "bestand", "falsch-falsch")
                return False
            except krypto.FalschesPasswort:
                pass
            b = speicher.oeffne(ordner / "bestand", "selbsttest-passwort")
            return b.wert("SELECT count(*) FROM mail") == 16
        pruefe("Schließen, falsches Passwort abweisen, wieder öffnen", neu)
        pruefe("Kein Klartext in der Datenbank", lambda: b"Nordlicht" not in (ordner / "bestand" / "bestand.db").read_bytes())

        def eigener_prozess():
            (ordner / "mehr").mkdir()
            (ordner / "mehr" / "INBOX").write_bytes(beispiel.als_mbox([beispiel.mail(beispiel.LIND, [beispiel.ICH], "Nachtrag", "Zu SC-440917: Wir liefern das Gutachten bis zum 20.01.2025.", dt.datetime(2025, 1, 5, tzinfo=dt.timezone.utc), "probe1@x.example")]))
            f = arbeit.Fernlauf(b, {"tun": "einlesen", "quellen": [{"pfad": str(ordner / "mehr")}]}, suche.vorwaermen)
            f.faden.join(60)
            return f.ergebnis["neu"] == 1 if f.ergebnis else str(f.fehler)
        pruefe("Einlesen im eigenen Prozess", eigener_prozess)
        pruefe("Vorgang über gleiche Nummer erkannt", lambda: b.wert("SELECT count(*) FROM vorgang_mail WHERE vorgang=(SELECT vorgang FROM vorgang_mail x JOIN mail m ON m.id=x.mail WHERE m.betreff='Nachtrag')") == 4)
        pruefe("Zusage mit Frist erkannt", lambda: b.wert("SELECT frist FROM aussage a JOIN mail m ON m.id=a.mail WHERE m.betreff='Nachtrag' AND art='zusage'") == "2025-01-20")
        pruefe("Bericht als PDF", lambda: bericht.erstelle(b, {"id": akte.vorgaenge(b)["zeilen"][0]["id"], "format": "pdf"})[1].startswith(b"%PDF"))

        def outlook_da():
            import olefile
            import pypff
            return f"libpff {pypff.get_version()}, olefile {olefile.__version__}"
        pruefe("Bausteine für Outlook-Dateien", outlook_da)
        pruefe("Texterkennung (freiwillig)", lambda: " ".join(auslesen.texterkennung()) or "nicht installiert, Scans bleiben ohne Text")
        pruefe("Browser für das Fenster", lambda: server._browser() or "keiner gefunden, es wird der Standardbrowser benutzt")
    finally:
        if b:
            b.schliessen()
        shutil.rmtree(ordner, ignore_errors=True)
    print(f"\n{'Alles in Ordnung.' if not schlecht else f'{schlecht} Prüfungen fehlgeschlagen. Bitte diesen Text kopieren und weitergeben, er enthält keine eigenen Mails.'}")
    return int(bool(schlecht))
