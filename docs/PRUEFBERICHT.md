# Prüfbericht 0.2.0

Stand 28.12.2026. Alle Mails in den automatischen Prüfungen sind erfunden. **Mit echten Mails und einem echten Thunderbird-Profil wurde noch nicht geprüft.**

## Ergebnis

| Prüfung | Linux | Windows (GitHub, Windows Server) |
|---|---|---|
| Einlesen, Suche, Wissensengine, Bestand, Server: 185 Tests | bestanden | bestanden |
| Bedienung im Browser: 77 Prüfungen | bestanden (Chromium, Chrome) | bestanden (Edge) |
| Selbsttest des fertigen Pakets mit eigenem Python: 15 Punkte | bestanden (Ubuntu, dazu Debian 11 ohne Browser) | bestanden |
| Übersetzungen vollständig: 867 Texte in zwei Sprachen | bestanden | – |
| Suchbeispiele der drei Handbücher ausgeführt | bestanden | – |
| Doppelklick auf die Startdatei, Fenster ohne Adresszeile | **nicht geprüft** | **nicht geprüft** |
| Windows 10/11 und Linux Mint auf einem eigenen Rechner | **nicht geprüft** | **nicht geprüft** |

## Was die wichtigsten Prüfungen zeigen

- **Suche:** 400 zufällige, verschachtelte Abfragen, verglichen mit einer zweiten, schlichten Berechnung. Beide stammen vom selben Entwickler; ein Denkfehler, der in beiden steckt, bliebe unbemerkt.
- **Wissensengine:** Reihenfolge der Mails, Einlesen in Teilen und vollständiger Neuaufbau führen zum selben Ergebnis. Kundennummern, Signaturen und Vordrucke verbinden nichts. Korrekturen überstehen Neuaufbau und neue Mails. Zur Güte: `ERKENNUNGSGUETE.md`.
- **Umstieg:** Ein Bestand aus 0.1.0 wird umgestellt; ein Abbruch mittendrin lässt den alten Stand unversehrt.
- **Entfernen:** Entfernte Mails hinterlassen in der Datenbank keine Spur im Klartext und kommen beim nächsten Einlesen nicht wieder.
- **Sicherung:** Eine beschädigte Sicherung und ein vertauschtes Original fallen auf. Die Wiederherstellung wurde auch über die Oberfläche ausgeführt.
- **Eigener Prozess:** Anhalten, Fortsetzen und Absturz des Hilfsprozesses geprüft, nichts doppelt, nichts verloren.
- **Quellen:** Nach dem Einlesen bytegenau unverändert.
- **Feindliches:** Zip-Bombe, nachladendes XML, kaputte PDF- und Outlook-Dateien, Skripte und Zählpixel, Pfade in Dateinamen, Formeln in Tabellen, 1.500 zufällige Eingaben ins Suchfeld.
- **Netz:** Im ganzen Browserlauf keine Verbindung nach außen.

## Outlook, von Hand erprobt

19 PST- und OST-Dateien und 47 MSG-Dateien aus öffentlichen Beispielsammlungen. Gewöhnliche Mails waren lesbar. Beschädigte Dateien und Ordner wurden gemeldet und übersprungen. Das ist kein Beleg für ein gewachsenes Postfach mit mehreren Gigabyte.

## Nicht geprüft

Echte Mails, sehr große Postfächer mit vielen Anhängen, Vorleseprogramme, mehrere Monitore, ARM. Die englischen und spanischen Texte hat kein Muttersprachler gelesen.

## Messung

Linux, 2 Prozessorkerne, Python 3.13. Erfundene Textmails mit wenigen kleinen Anhängen, verschlüsselter Bestand.

| 100.000 Mails (247 MB) | 0.1.0 | 0.2.0 |
|---|---|---|
| Bestand | 795 MB | 623 MB, einschließlich der neuen Auswertungen |
| Einlesen | 246 s | 436 s, davon rund 190 s für Aussagen, Vorgänge und Themen |
| Suche während des Einlesens, längste | 5,3 s | 1,3 s; in einem zweiten Lauf 0,45 s; 95 von 100 unter 0,2 s |
| Arbeitsspeicher | 482 MB | Fenster 262 MB, während des Einlesens zusätzlich 492 MB |
| Mail öffnen, Mitte | 55 ms | 1 ms |

**Langsamer geworden** ist das Einlesen, weil die Wissensengine dazukam. Lesen und Suchen geht währenddessen. Eine Korrektur an einem Vorgang rechnet die Zusammenhänge vollständig neu: bei 10.000 Mails 5 Sekunden, bei 100.000 rund 50 Sekunden im Hintergrund. Die erfundenen Mails enthalten mit gut sechs Aussagen je Mail vermutlich mehr als echte.

### 1.000 Mails (2 MB, 47 Anhänge)
Einlesen 4.9 s (204 Mails/s), Phasen ab {'sucht': 0.0, 'liest': 0.4, 'anhaenge': 2.4, 'verknuepft aussagen': 2.8, 'verknuepft vorgaenge': 3.7, 'fertig': 4.1}, Bestand 7 MB, Wortschatz 7266, Arbeitsspeicher Fenster 102 MB, Einlesen 62 MB

Suche während des Einlesens: Mitte 10 ms, 95 % unter 15 ms, längste 15 ms (12 Suchen)

| Abfrage | Treffer | erste Suche ms | wiederholt ms |
|---|---|---|---|
| `(alles)` | 1000 | 10 | 0 |
| `vertrag` | 395 | 6 | 4 |
| `*vertrag*` | 588 | 7 | 5 |
| `rechnugn~` | 392 | 17 | 4 |
| `"offene frage"` | 855 | 8 | 6 |
| `rechnung zahlung NICHT entwurf` | 101 | 9 | 5 |
| `vertrag NAHE/5 rechnung` | 5 | 3 | 0 |
| `von:adler datum:2020` | 0 | 3 | 0 |
| `betrag:1000..2000` | 208 | 2 | 0 |
| `typ:pdf anhang:lieferung` | 16 | 3 | 1 |
| `ist:gesendet hat:frage ist:unbeantwortet` | 143 | 2 | 0 |
| `NICHT anhang:lieferung` | 984 | 1 | 1 |

153 Vorgänge, 6189 Aussagen. Liste 2 ms, größte Akte 3 ms, Entdeckungen 12 ms, neu verknüpfen 0.4 s

Mail öffnen: Mitte 0 ms, längste 3 ms. Erneut nachsehen ohne Änderung: 0.0 s

### 10.000 Mails (25 MB, 408 Anhänge)
Einlesen 39.1 s (256 Mails/s), Phasen ab {'sucht': 0.0, 'liest': 0.4, 'ordnet': 20.1, 'anhaenge': 20.5, 'verknuepft aussagen': 22.7, 'verknuepft dokumente': 31.0, 'verknuepft vorgaenge': 31.4, 'verknuepft schlagwoerter': 35.7, 'fertig': 37.8}, Bestand 64 MB, Wortschatz 41658, Arbeitsspeicher Fenster 126 MB, Einlesen 180 MB

Suche während des Einlesens: Mitte 1 ms, 95 % unter 46 ms, längste 55 ms (94 Suchen)

| Abfrage | Treffer | erste Suche ms | wiederholt ms |
|---|---|---|---|
| `(alles)` | 10000 | 111 | 1 |
| `vertrag` | 3771 | 16 | 5 |
| `*vertrag*` | 5967 | 18 | 5 |
| `rechnugn~` | 3815 | 83 | 5 |
| `"offene frage"` | 8563 | 18 | 6 |
| `rechnung zahlung NICHT entwurf` | 898 | 22 | 5 |
| `vertrag NAHE/5 rechnung` | 73 | 16 | 5 |
| `von:adler datum:2020` | 0 | 21 | 0 |
| `betrag:1000..2000` | 2166 | 17 | 0 |
| `typ:pdf anhang:lieferung` | 150 | 12 | 4 |
| `ist:gesendet hat:frage ist:unbeantwortet` | 1440 | 21 | 1 |
| `NICHT anhang:lieferung` | 9850 | 7 | 1 |

1488 Vorgänge, 63278 Aussagen. Liste 6 ms, größte Akte 11 ms, Entdeckungen 139 ms, neu verknüpfen 4.7 s

Mail öffnen: Mitte 0 ms, längste 1 ms. Erneut nachsehen ohne Änderung: 0.2 s

### 100.000 Mails (247 MB, 4060 Anhänge)
Einlesen 435.7 s (230 Mails/s), Phasen ab {'sucht': 0.0, 'liest': 0.4, 'ordnet': 230.1, 'anhaenge': 234.7, 'verknuepft aussagen': 253.9, 'verknuepft dokumente': 342.8, 'verknuepft beziehungen': 344.4, 'verknuepft vorgaenge': 353.4, 'verknuepft schlagwoerter': 405.6, 'fertig': 424.5}, Bestand 623 MB, Wortschatz 142698, Arbeitsspeicher Fenster 262 MB, Einlesen 492 MB

Suche während des Einlesens: Mitte 4 ms, 95 % unter 154 ms, längste 1348 ms (1031 Suchen)

| Abfrage | Treffer | erste Suche ms | wiederholt ms |
|---|---|---|---|
| `(alles)` | 100000 | 382 | 1 |
| `vertrag` | 38092 | 105 | 5 |
| `*vertrag*` | 60215 | 111 | 5 |
| `rechnugn~` | 38717 | 301 | 4 |
| `"offene frage"` | 85722 | 123 | 6 |
| `rechnung zahlung NICHT entwurf` | 8831 | 127 | 5 |
| `vertrag NAHE/5 rechnung` | 896 | 43 | 6 |
| `von:adler datum:2020` | 186 | 488 | 3 |
| `betrag:1000..2000` | 21775 | 136 | 1 |
| `typ:pdf anhang:lieferung` | 1457 | 45 | 3 |
| `ist:gesendet hat:frage ist:unbeantwortet` | 14574 | 781 | 1 |
| `NICHT anhang:lieferung` | 98543 | 48 | 1 |

14677 Vorgänge, 632789 Aussagen. Liste 40 ms, größte Akte 184 ms, Entdeckungen 1664 ms, neu verknüpfen 48.7 s

Mail öffnen: Mitte 1 ms, längste 4 ms. Erneut nachsehen ohne Änderung: 1.4 s
