# Entwicklungslogbuch

## 2026-12-28 – 0.2.0: V3, Rest von Stufe 1, Wissensengine

**Auftrag:** V3 hinterlegen, Soll-Ist-Abgleich, offene Punkte der Stufe 1, danach die Wissensengine ohne Sprachmodell. Der Abgleich steht in `SOLL_IST_V3.md`.

### Ablauf in Commits

| Commit | Inhalt |
|---|---|
| `f0504c4` | V3, Soll-Ist-Abgleich, Marktvergleich |
| `c96cb52` | Referenzfälle, **bevor** es Erkennungsregeln gab |
| `5d42b68` | Regeln eingefroren, danach erste Auswertung des zurückgehaltenen Bestands |
| `dc58d29` | Akten, Entdeckungen, Berichte, Entfernen, Wiederherstellen, Praxistest, Übersetzungen |
| `416a81f`, `3f1ac42` | Linux-Paket, Selbsttest, Prüfablauf für beide Systeme |
| `7d94223` und folgender | halber Arbeitsspeicher, Handbuch in drei Sprachen, Unterlagen |

### Übernahmematrix

| Funktion | Vorhanden | Entscheidung | Begründung |
|---|---|---|---|
| Verknüpfen mit Grund, belegt oder vermutet | `cmp-data-verknuepfung-mit-grund` (MEIN-AKTENSCHRANK `wissen.py` @0fbd678) | nur Verfahren | Grundsatz übernommen. Dort wird ein Dokument einer Akte zugeordnet; hier entstehen Vorgänge aus einem Netz von Gesprächen, mit Trennen und Zusammenführen |
| Texterkennung | `cmp-doc-ocr-je-seite-mit-wortsicherheit` (Dokumenten-und-OCR-Aufbereiter @c733626) | nur Verfahren | ruft dasselbe Tesseract; mitliefern würde das Paket vervielfachen |
| Datei, die sich im Browser mit Passwort öffnet | MEIN-AKTENSCHRANK `archivwerkzeug/notfall.py` @0fbd678 | übernommen, erweitert | nimmt jetzt jede Dateiart auf |
| PDF-Bericht | `cmp-doc-pdf-bericht-ohne-bibliothek` (NEUBAU-MUELLER-CHECK) | bewusst neu | dort TypeScript im Browser; pypdfium2 ist hier schon im Paket |
| Mails zu Ereignissen | `cmp-data-ereignisimport-mit-adaptern` (INCIDENT-TOOL) | bewusst neu | zerlegt kopierten Text, keine Maildateien |
| PST, MSG lesen | gesucht, nicht gefunden | fremde Bausteine | libpff-python, olefile |
| Zusagen, Widersprüche, Dokumentfassungen | gesucht, nicht gefunden | neu | |

### Befunde und Folgen

- **Platzbedarf:** Nicht das Suchverzeichnis war schuld, sondern die Tabellenart der Originale. Andere Tabellenart, längere Texte gepackt.
- **Zähe Suche beim Einlesen:** Python teilt sich in einem Prozess die Rechenzeit. Einlesen läuft jetzt in einem eigenen.
- **Arbeitsspeicher der Auswertung:** erst 1,2 GB bei 100.000 Mails, weil alle Aussagen gleichzeitig geladen waren. Jetzt in Portionen, 492 MB.
- **Paketbau:** Eine Aufräumregel für Linux löschte unter Windows `Lib/threading.py`, weil Windows Groß- und Kleinschreibung nicht unterscheidet. Der Selbsttest des fertigen Pakets hat es gefunden, bevor etwas ausgeliefert wurde.
- **PST:** Der Baustein bricht an beschädigten Ordnern und bestimmten Anhängen ab. Solche Stellen werden übersprungen und gemeldet.
- **Erkennung:** Drei Fehler zeigte erst der zurückgehaltene Bestand, siehe `ERKENNUNGSGUETE.md`.

- **Beschreibung gegen Code:** Beim Gegenlesen stand in den Unterlagen, nur Belegtes verbinde Mails. Der Code verbindet auch über unbeschriftete Nummern und überarbeitete Fassungen und kennzeichnet das als Hinweis. Die Texte sind berichtigt.

### Prüfläufe

`python -m pytest tests` (185), `python tests/browserlauf.py` (77), `python werkzeuge/woerter.py`, `python werkzeuge/handbuch_bauen.py`, `python werkzeuge/messen.py 1000 10000 100000`, GitHub-Ablauf `pruefen` auf Windows, Ubuntu und Debian 11. Ergebnisse in PRUEFBERICHT.

### Zwölf Fragen der Vorprüfung (kurz)

1 bis 3, 5, 6: kein Rechner, nicht betroffen. 4 und 7: Akte mit Verlauf, Zeitregler und Beleg je Aussage; Muster aus dem Atlas geprüft, nichts Passendes. 8: Referenzbestände vor der Umsetzung. 9 Zu vermeiden: Vermutung als Tatsache, stilles Verschmelzen, Knopf ohne Wirkung. 10 bis 12: siehe Matrix.

## 2026-12-28 – 0.1.0: Einlesen, Suche, Oberfläche

**Auftrag:** eigenständiges Mailprogramm mit Suche und Wissensengine; Reihenfolge geändert, Umfang nicht. Thunderbird bleibt vorerst produktiv. Die angekündigte V3 lag nicht bei. Begonnen wurde mit dem Kern, den jede Reihenfolge braucht und der nichts zerstören kann: nur lesen.

### Übernahmematrix

Atlas-Stand: Vault-Commit `1a0b579`. Suchworte unter anderem: E-Mail EML MBOX importieren; Volltextsuche SQLite FTS5 deutsch; Suche mit Tippfehlern und Umlauten; Abfragesprache mit UND ODER NICHT; Text aus PDF und Office lokal auslesen; HTML sicher anzeigen fremder Inhalt; Referenznummern Beträge Fristen erkennen; verschiebbare Bereiche Layout speichern.

| Funktion | Vorhanden | Entscheidung | Begründung |
|---|---|---|---|
| Verschlüsselung | MEIN-AKTENSCHRANK `krypto.py` @0fbd678 | übernommen, gekürzt | |
| Datenbank, Vorgang, Zwischenspeicher | MEIN-AKTENSCHRANK `speicher.py`, `cmp-persistence-zwischenspeicher-am-bestand` | angepasst | zwei Verbindungen, Originale in der Datenbank |
| Örtlicher Server und Fenster | MEIN-AKTENSCHRANK `server.py`, Ursprung `cmp-ui-lokale-browseroberflaeche-mit-formular-token` | angepasst | |
| Windows-Paket | MEIN-AKTENSCHRANK `paket_bauen.py` | angepasst | ohne Texterkennung und Sprache |
| IBAN-Prüfziffer | familienarchiv-tool, über MEIN-AKTENSCHRANK | übernommen | |
| Nummern, Beträge, Fristen | `cmp-data-dokumentwerte-regelbasiert-mit-fundstelle` | nur Verfahren | auf eingescannte Briefe zugeschnitten, braucht hier drei Sprachen und kein Lesefehler-Ausbessern |
| Lesen im eigenen Prozess | Dokumenten-und-OCR-Aufbereiter, MEIN-AKTENSCHRANK `leseprozess.py` | nur Verfahren | dort ein Prozess je Dokument, bei tausenden Anhängen zu langsam |
| Volltextsuche | `cmp-search-projektindex-fts5-inkrementell`, `cmp-search-lokale-suche-mit-zusammensetzungen`, MEIN-AKTENSCHRANK `suche.py` | nur Verfahren | für einige tausend Einträge gebaut; Abfragesprache fehlt dort |
| Arbeitsfläche | `cmp-ui-arbeitsflaeche-mit-layoutmodell` | bewusst neu | freies Raster; ein Mailprogramm braucht wenige feste Bereiche mit Trennlinien |
| Mailformate, Abfragesprache, dreiwertige Suche | gesucht, nicht gefunden | neu | |
| Lokale Wissenssuche | Repository `Lokale-Wissenssuche-TOOL` ist leer | – | nichts zu übernehmen |

### Zwölf Fragen der Vorprüfung (kurz)

1 bis 3, 5, 6: kein Rechner, nicht betroffen. 4 Benutzerführung: Einstieg nach dem Muster geführter Schritte. 7 Ergebnisdarstellung: neu. 8 Tests: Aufbau aus MEIN-AKTENSCHRANK. 9 Zu vermeiden: Knopf ohne Wirkung, Fokusverlust beim Neuzeichnen, Farbe als einziges Merkmal. 10 bis 12: siehe Matrix.

### Von den Tests gefunden und behoben

- Umlaute in Kopfzeilen ohne Kodierung wurden zu Fragezeichen.
- Kurze PDFs galten als eingescannt.
- `*vertrag*` fand Verträge nicht.
- Die Suche war während des Einlesens von 100.000 Mails dauerhaft zäh (im Mittel 1,5 Sekunden). Ergebnisse dürfen dabei jetzt einige Sekunden alt sein; die meisten Suchen sind damit sofort da, einzelne dauern weiterhin bis 5 Sekunden.
- Layout ging verloren, wenn direkt danach neu geladen wurde.
- Unter Windows verbieten Dateinamen den Doppelpunkt; die Maildir-Prüfung war darauf nicht vorbereitet.

### Prüfläufe

`python -m pytest tests` (131), `python tests/browserlauf.py` (50), `python werkzeuge/messen.py 1000 10000 100000`, GitHub-Ablauf `pruefen` auf Windows und Linux. Ergebnisse in PRUEFBERICHT.
