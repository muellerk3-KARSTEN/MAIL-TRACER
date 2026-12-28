# Stand 0.1.0 gegenüber der Master-Anweisung

Grundlage ist die V2 (`MASTERANWEISUNG_V2.md`). Die V3 lag bei der Entwicklung nicht vor; die Etappen unten sind nach ihrem Eintreffen abzugleichen.

**geprüft** = von einem ausgeführten Test belegt · **gebaut** = vorhanden, aber nicht eigens geprüft · **fehlt** = nicht vorhanden

| Abschnitt der V2 | Stand | Einzelheiten |
|---|---|---|
| 2 Marktvergleich mit Funktionsmatrix | fehlt | Die 14 genannten Produkte sind noch nicht untersucht. |
| 2 Software-Atlas und Repositories | erledigt | siehe LOGBUCH, Übernahmematrix |
| 3 Konten, Empfangen, Senden, Entwürfe, Regeln | fehlt | eigene Etappe |
| 3 Einheitlicher Posteingang, Kontoansichten, Mehrfachlabels | geprüft | für eingelesene Mails; Gmail-Labels aus Google Takeout |
| 4 Thunderbird, MBOX, EML, Maildir | geprüft | mit erfundenen Dateien, noch nicht mit einem echten Thunderbird-Profil |
| 4 MSG, PST | fehlt | werden erkannt und als nicht lesbar gemeldet |
| 4 Wiederaufnahme, Duplikate, Herkunft, Original | geprüft | |
| 5 Schnellsuche, grafische Suche, Abfrageeditor, Facetten, gespeicherte Suchen | geprüft | |
| 5 Unbekannt getrennt von nicht vorhanden | geprüft | 400 Zufallsabfragen gegen unabhängige Nachrechnung |
| 5 Semantische Suche | fehlt | braucht ein Sprachmodell |
| 5 Filter nach Person, Firma, Thema, Vorgang, Verpflichtung, Belegstatus | teilweise | Person als Beteiligte, Firma als Domain; der Rest fehlt |
| 6 Gespräche, Zitat, Signatur, fehlende Mails | geprüft | |
| 6 Nummern, Beträge, Daten, Fristen | geprüft | an Beispielen; Trefferquote an echten Mails unbekannt |
| 6 Vorgänge über Betreff und Postfach hinweg | teilweise | Vorschläge über gleiche Nummern, noch keine Vorgangsakte |
| 6 Zusagen, Widersprüche, Themen, Wissensgraph, Stichtag | fehlt | |
| 6 Texterkennung (OCR) | fehlt | Baustein im OCR-Aufbereiter vorhanden |
| 7 Quelle, Methode und Status je Fund | teilweise | ja für Nummern, Beträge, Fristen und Zusammenhänge; Korrigieren fehlt |
| 8 Layouts, Dunkel, Schriftgröße, Tastatur, drei Sprachen | geprüft | drei feste Layouts mit eigenen Breiten; eigene Layoutnamen fehlen |
| 8 Mehrere Monitore, Vorleseprogramm | nicht geprüft | |
| 9 Verschlüsselung, HTML-Schutz, Parser im eigenen Prozess | geprüft | |
| 9 Selektives Löschen | fehlt | |
| 10 EML, CSV | geprüft | Berichte, PDF und JSON fehlen |
| 11 Messung bis 100.000 Mails | geprüft | siehe PRUEFBERICHT |

## Bekannte Grenzen

- **Fehlermeldungen des Programms** erscheinen auch bei englischer und spanischer Oberfläche teils auf Deutsch.
- **Wortformen** entstehen durch Regeln, nicht durch ein Wörterbuch. `mull` findet deshalb auch Müller, unregelmäßige Formen (gehen, ging) findet es nicht.
- **Eingebettete Bilder** (Logos) zählen nicht als ungelesener Anhang.
- **Verschlüsselte Mails** (S/MIME, PGP) werden erkannt, aber nicht entschlüsselt.
- **Auslagerungsdatei:** Der entsperrte Schlüssel liegt im Arbeitsspeicher; Windows kann ihn auf die Platte auslagern. Schutz bietet nur eine verschlüsselte Festplatte.
- **Gespeicherte Anhänge** und die CSV-Liste liegen unverschlüsselt im Downloads-Ordner.

## Vorschlag für die nächsten Etappen

1. Probelauf mit einer Kopie echter Mails, Fehler beheben. Dazu rund 30 echte Fragen mit bekannter Antwort.
2. Texterkennung für Scans aus dem OCR-Aufbereiter übernehmen.
3. Vorgangsakten mit bestätigen, trennen, zusammenführen.
4. Empfangen über IMAP, nur lesend, neben Thunderbird.
5. Schreiben und Senden.
