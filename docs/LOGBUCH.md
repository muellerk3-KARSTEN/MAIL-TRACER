# Entwicklungslogbuch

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
