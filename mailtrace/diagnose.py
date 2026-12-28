"""Selbsttest auf dem eigenen Rechner: ein Wegwerf-Bestand mit erfundenen Mails, danach wieder gelöscht."""
from __future__ import annotations

import platform
import shutil
import tempfile
import time
from pathlib import Path


def selbsttest() -> int:
    from . import __version__, abfrage, anzeige, beispiel, einlesen, krypto, server, speicher, suche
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
        pruefe("Browser für das Fenster", lambda: server._browser() or "keiner gefunden, es wird der Standardbrowser benutzt")
    finally:
        if b:
            b.schliessen()
        shutil.rmtree(ordner, ignore_errors=True)
    print(f"\n{'Alles in Ordnung.' if not schlecht else f'{schlecht} Prüfungen fehlgeschlagen. Bitte diesen Text kopieren und weitergeben, er enthält keine eigenen Mails.'}")
    return int(bool(schlecht))
