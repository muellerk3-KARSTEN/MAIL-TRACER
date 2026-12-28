# Stand 0.2.0 gegenüber der Master-Anweisung V3

**geprüft** = von einem ausgeführten Test belegt · **gebaut** = vorhanden, nicht eigens geprüft · **offen beim Nutzer** = braucht echte Mails oder deinen Rechner · **fehlt** = nicht vorhanden

Alle Tests liefen mit erfundenen Mails.

## Stufe 1: Einlesen und Suchen

| Forderung | Stand | Einzelheiten |
|---|---|---|
| Thunderbird, MBOX, EML, Maildir, Gmail Takeout | geprüft | **echtes Thunderbird-Profil: offen beim Nutzer** |
| Outlook PST, OST, MSG | in Erprobung | 19 PST/OST und 47 MSG aus öffentlichen Beispielen erprobt; kein echtes Postfach |
| Keine Vorauswahl der Konten | geprüft | |
| Suche als Text und Bausteine, unbekannt getrennt von nicht vorhanden | geprüft | |
| Zwei Suchen vergleichen | geprüft | neu, weggefallen, andere Trefferzahl je Gespräch |
| Tempo beim Einlesen | geprüft | siehe PRUEFBERICHT |
| Einzelne Mails, Suchtreffer oder Quellen entfernen | geprüft | kommen nicht wieder, frühere Sicherungen bleiben |
| Ausgaben mit Hinweis und Passwortschutz | geprüft | |
| Oberfläche und Meldungen in drei Sprachen | geprüft auf Vollständigkeit | Die Übersetzungen hat kein Muttersprachler gelesen. |
| Handbuch in drei Sprachen mit Suchreferenz | geprüft | jede Beispielabfrage wird beim Bau ausgeführt |
| Sicherung und Wiederherstellung | geprüft | auch über die Oberfläche, jede Mail mit Prüfsumme |
| Marktvergleich | erledigt | nur nach öffentlichen Angaben der Hersteller, nichts selbst erprobt |
| Paket Windows | geprüft | Selbsttest auf Windows Server; **Doppelklick auf Windows 10/11: offen beim Nutzer** |
| Paket Linux | geprüft | Selbsttest auf Ubuntu und Debian 11; **Start auf einem Schreibtisch, etwa Mint: offen beim Nutzer** |
| Praxistest mit 30 Fragen | gebaut | **Durchführung: offen beim Nutzer** |

## Stufe 2: Wissensengine

| Forderung | Stand | Einzelheiten |
|---|---|---|
| Vorgänge über Gespräche, Betreffe, Konten hinweg | geprüft | |
| Verborgene Nummern, gleiche Dateien, Fassungen, mögliche Folgen | geprüft | |
| Zusagen, Bitten, Entscheidungen, Widerrufe, Erledigungen | geprüft | feste Regeln in drei Sprachen; ungewöhnliche Formulierungen werden übersehen |
| Offenes und Widersprüche | geprüft | als Hinweis; Präzision in `ERKENNUNGSGUETE.md` |
| Zeitachse und Stand zu einem Stichtag | geprüft | |
| Begründung und Textstelle zu jedem Fund | geprüft | |
| Korrekturen, die Neuberechnung und neues Einlesen überstehen | geprüft | |
| Personen, vermutlich gleiche Personen, Themen | geprüft | Themen sind gezählte Wörter, kein Verständnis |
| Beziehungen als Bild und Tabelle, Notizen | geprüft | Bild zeigt höchstens 40 Mails, die Tabelle alle |
| Berichte: PDF, HTML, Markdown, CSV, JSON, Namen ersetzt | geprüft | Ersetzt werden Namen, Adressen, Nummern. Orte und Straßen bleiben. |
| Texterkennung | geprüft | nur mit installiertem Tesseract |
| Suche nach Bedeutung | fehlt | bräuchte ein Sprachmodell, laut V3 erst auf Freigabe |
| **Güte an echten Mails** | **offen beim Nutzer** | Es gibt keine Zahl dazu. |

## Stufen 3 bis 5

| Stufe | Stand |
|---|---|
| 3: Konten verbinden, empfangen, nur lesend | fehlt; Grenze zum Rest ist festgelegt (ARCHITEKTUR) |
| 4: Schreiben, Senden, Aktionen auf dem Server | fehlt |
| 5: freiwilliger Modellbetrieb | fehlt, nur auf Freigabe |

## Bekannte Grenzen

- **Wortformen** entstehen durch Regeln. `mull` findet deshalb auch Müller; unregelmäßige Formen (gehen, ging) findet es nicht.
- **„Offen“** heißt nur: im Bestand liegt kein Beleg für die Erledigung.
- **Nummern ohne Beschriftung** werden als Kennzeichen erkannt, wenn sie wie eines aussehen. Reine Ziffernfolgen ohne Beschriftung bleiben unberücksichtigt.
- **Verschlüsselte Mails** (S/MIME, PGP) werden erkannt, aber nicht entschlüsselt.
- **Auslagerungsdatei:** Der entsperrte Schlüssel liegt im Arbeitsspeicher; das Betriebssystem kann ihn auf die Platte auslagern. Schutz bietet nur eine verschlüsselte Festplatte.
- **Ausgaben ohne Passwort** liegen lesbar im Ordner Downloads. Das Programm sagt das jedes Mal dazu.
- **Linux nur für 64-Bit-Intel/AMD**, Windows ebenso. Kein ARM.

## Nächste Schritte

1. Probelauf mit einer Kopie echter privater Mails und Praxistest. Das ist der einzige Weg zu einer belastbaren Zahl.
2. Stufe 3: Abruf über IMAP, nur lesend, zuerst gegen einen lokalen Testserver. Ein echtes Konto erst nach deiner ausdrücklichen Freigabe.
