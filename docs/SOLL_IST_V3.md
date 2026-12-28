# Soll-Ist-Abgleich mit der Master-Anweisung V3

Ausgangspunkt: Fassung 0.1.0 (Commit `6b17b42`, 28.12.2026). Diese Liste ist der Arbeitsplan; der jeweils aktuelle Stand steht in `STAND.md`.

**✔** vorhanden und geprüft · **◐** teilweise · **✘** fehlt · Spalte „Stufe“ nach Abschnitt 11 der V3

| Nr. | Forderung der V3 (Abschnitt) | 0.1.0 | Was fehlt | Stufe |
|---|---|---|---|---|
| 1 | Windows und Linux gleichberechtigt, Pakete für beide (1, 2) | ◐ | Linux läuft aus dem Quelltext, kein Paket, unterstützte Distributionen nicht benannt | 1 |
| 2 | Marktvergleich mit Belegen (2) | ✘ | alles | 1 |
| 3 | Bestand im Atlas geführt (2) | ◐ | Übergabenotiz ja, Eintrag nein | 1 |
| 4 | Transportadapter vorgesehen (2) | ✘ | Schnittstelle beschreiben und absichern | 1 |
| 5 | Kanonische Kennungen, getrennte Synchronisationsdaten (2) | ◐ | `mail`, `fundort` trennen Nachricht und Ablageort; Synchronisationsdaten kommen mit Stufe 3 | 1, 3 |
| 6 | Thunderbird, MBOX, EML, Maildir, Takeout (4) | ✔ | mit echtem Profil ungeprüft; laufendes Thunderbird nicht behandelt | 1 |
| 7 | MSG, PST (4) | ✘ | untersuchen und, wo verlässlich, bauen | 1 |
| 8 | Keine Vorauswahl der Konten (Auftrag) | ✘ | Konten waren vorab angehakt | 1 |
| 9 | Suchzentrale, Text ⇄ Bausteine (5) | ✔ | | 1 |
| 10 | Vergleich zweier Suchergebnisse (5) | ✘ | neu, weggefallen, anders gruppiert | 1 |
| 11 | Suche nach Beziehungen, Mehrschritt (5) | ✘ | gleiche Nummer, gleicher Anhang, Antwort auf | 2 |
| 12 | Spanisch: Akzente, Formate (5) | ◐ | Akzente ja, eigene Prüfungen wenige | 1 |
| 13 | Spaltenauswahl und eigene Layoutnamen (8) | ✘ | | 2 |
| 14 | Alle Meldungen, Hilfe und Handbuch in drei Sprachen (8) | ◐ | Meldungen des Programms nur Deutsch, Handbuch nur Deutsch | 1 |
| 15 | Selektives Löschen, Neuaufbau des Verzeichnisses (9) | ✘ | | 1 |
| 16 | Exporte gekennzeichnet und geschützt (9, 10) | ✘ | kein Hinweis, kein Schutz | 1 |
| 17 | Sicherung und Wiederherstellung geprüft (9, 11) | ◐ | Anlegen geprüft, vollständige Wiederherstellung über die Oberfläche nicht | 1 |
| 18 | Dienstliche Bestände erst nach dokumentierter Freigabe (9) | ✘ | nur im Handbuch erwähnt | 1 |
| 19 | Testdaten, lokaler Import und echtes Konto erkennbar (3) | ◐ | Beispielbestand heißt so, sonst keine Kennzeichnung | 1 |
| 20 | Speicherbedarf und Tempo beim Einlesen (11) | ◐ | Bestand dreimal so groß wie die Quelle, einzelne Suchen 5 s | 1 |
| 21 | 30 Recherchefragen für den Praxistest (11) | ✘ | | 1 |
| 22 | Vorgänge über Gespräche hinweg, Akten (6, 8) | ◐ | nur Vorschläge über gleiche Nummern | 2 |
| 23 | Zusagen, Entscheidungen, Widerrufe, Widersprüche, offene Punkte (6) | ✘ | | 2 |
| 24 | Personen, Firmen, mögliche Aliase (6) | ✘ | | 2 |
| 25 | Themen (6) | ✘ | | 2 |
| 26 | Dokumente: gleich, ähnlich, Fassungen (6) | ✘ | | 2 |
| 27 | Zeitachse, Stand zu einem Stichtag (6) | ✘ | | 2 |
| 28 | Entdeckungen: begründete Vorschläge (6) | ✘ | | 2 |
| 29 | Texterkennung (6) | ✘ | Baustein vorhanden, Paket würde stark wachsen | 2 |
| 30 | Status je Aussage, Korrekturen bleiben (7) | ✘ | | 2 |
| 31 | Beziehungsgraph und Tabelle, Notizen (8) | ✘ | | 2 |
| 32 | Berichte in Markdown, HTML, PDF, JSON, CSV, pseudonymisiert (10) | ◐ | nur CSV | 2 |
| 33 | Referenzfälle vor der Umsetzung, zurückgehaltener Bestand (11) | ✘ | | 2 |
| 34 | Konten, Abruf, Synchronisation (3) | ✘ | | 3 |
| 35 | Schreiben, Senden, Serveraktionen (3) | ✘ | | 4 |
| 36 | Modellbetrieb (7) | ✘ | nur auf Freigabe | 5 |

## Ursache des Speicherbedarfs

Gemessen mit 10.000 erfundenen Mails (25,8 MB Quelle, 83,3 MB Bestand):

| Teil | Größe | davon ungenutzt |
|---|---|---|
| **Originale** | **37,3 MB** | **24,4 MB** |
| Textfassung | 14,6 MB | 2,7 MB |
| Kopfdaten | 7,0 MB | 0,7 MB |
| Suchverzeichnis | 6,6 MB | 0,1 MB |
| Nummern, Beträge, Daten mit Verzeichnissen | 6,2 MB | 0,4 MB |
| übrige Tabellen und Verzeichnisse | 11 MB | 1 MB |

Die gepackten Originale brauchen nur 12 MB, belegen aber das Dreifache. Schuld ist die Tabellenart (`WITHOUT ROWID`): SQLite legt dort lange Werte einzeln auf eigene Seiten und lässt den Rest leer. Nicht das Suchverzeichnis ist also das Problem.
