# Prüfbericht 0.1.0

Stand 28.12.2026. Alle Mails in den Prüfungen sind erfunden. **Mit echten Mails und einem echten Thunderbird-Profil wurde noch nicht geprüft.**

## Ergebnis

| Prüfung | Linux | Windows (GitHub, Windows Server) |
|---|---|---|
| Einlesen, Suche, Server: 131 Tests | bestanden | bestanden |
| Bedienung im Browser: 50 Prüfungen | bestanden (Chromium) | bestanden (Edge) |
| Selbsttest des fertigen Pakets mit eigenem Python | – | bestanden |
| Doppelklick auf die Startdatei, Fenster ohne Adresszeile | – | **nicht geprüft** |
| Windows 10 und 11 auf einem eigenen Rechner | – | **nicht geprüft** |

## Was die wichtigsten Prüfungen zeigen

- **Suche:** 45 festgelegte Abfragen gegen bekannte Treffer. Dazu 400 zufällige, verschachtelte Abfragen an 160 Mails, verglichen mit einer zweiten, schlichten Berechnung. Treffer und ungewisse Mails stimmten jedes Mal überein. Beide Berechnungen stammen vom selben Entwickler; ein Denkfehler, der in beiden steckt, bliebe unbemerkt.
- **Abbruch:** Einlesen an drei Stellen hart unterbrochen und fortgesetzt. Nichts doppelt, nichts verloren.
- **Quellen:** Nach dem Einlesen bytegenau unverändert.
- **Feindliches:** Zip-Bombe, nachladendes XML, kaputte PDFs, Skripte und Zählpixel in HTML, Pfade in Dateinamen, Formeln in der CSV-Liste, 1.500 zufällige Eingaben ins Suchfeld.
- **Verschlüsselung:** Weder im Bestand noch in der Sicherung steht ein lesbares Wort.
- **Netz:** Im ganzen Browserlauf keine Verbindung nach außen.

## Nicht geprüft

Echte Mails, sehr große Postfächer mit vielen Anhängen, Vorleseprogramme, mehrere Monitore, Windows auf ARM. Zur Trefferquote der Erkennung von Nummern, Beträgen und Fristen gibt es keine Zahl; sie braucht einen echten Bestand.

## Messung

Linux, 2 Prozessorkerne, Python 3.13. Erfundene Textmails mit wenigen kleinen Anhängen, verschlüsselter Bestand. Die erste Suche nach dem Einlesen dauert länger, weil das Programm dabei seine Listen aufbaut.

**Auffällig:** Der Bestand ist bei reinen Textmails rund dreimal so groß wie die Quelle. Den Großteil macht das Suchverzeichnis mit den erkannten Angaben aus. Während des Einlesens von 100.000 Mails sind einzelne Suchen bis zu 5 Sekunden langsam, die meisten sofort da.

### 1.000 Mails (2 MB, 47 Anhänge)
Einlesen 2.0 s (495 Mails/s), Bestand 9 MB, Wortschatz 7266, höchster Speicherbedarf 102 MB
Suche während des Einlesens: Mitte 4 ms, längste 5 ms
| Abfrage | Treffer | erste Suche ms | wiederholt ms |
|---|---|---|---|
| `(alles)` | 1000 | 11 | 1 |
| `vertrag` | 395 | 7 | 3 |
| `*vertrag*` | 588 | 6 | 3 |
| `rechnugn~` | 392 | 19 | 3 |
| `"offene frage"` | 855 | 6 | 5 |
| `rechnung zahlung NICHT entwurf` | 101 | 8 | 4 |
| `vertrag NAHE/5 rechnung` | 5 | 3 | 0 |
| `von:adler datum:2020` | 0 | 4 | 0 |
| `betrag:1000..2000` | 208 | 2 | 0 |
| `typ:pdf anhang:lieferung` | 16 | 2 | 1 |
| `ist:gesendet hat:frage ist:unbeantwortet` | 143 | 2 | 0 |
| `NICHT anhang:lieferung` | 984 | 1 | 0 |
Mail öffnen: Mitte 1 ms, längste 3 ms. Erneut nachsehen ohne Änderung: 0.0 s

### 10.000 Mails (25 MB, 408 Anhänge)
Einlesen 19.8 s (505 Mails/s), Bestand 82 MB, Wortschatz 41658, höchster Speicherbedarf 162 MB
Suche während des Einlesens: Mitte 3 ms, längste 596 ms
| Abfrage | Treffer | erste Suche ms | wiederholt ms |
|---|---|---|---|
| `(alles)` | 10000 | 112 | 0 |
| `vertrag` | 3771 | 30 | 3 |
| `*vertrag*` | 5967 | 16 | 3 |
| `rechnugn~` | 3815 | 73 | 3 |
| `"offene frage"` | 8563 | 15 | 4 |
| `rechnung zahlung NICHT entwurf` | 898 | 20 | 3 |
| `vertrag NAHE/5 rechnung` | 73 | 13 | 3 |
| `von:adler datum:2020` | 0 | 20 | 0 |
| `betrag:1000..2000` | 2166 | 15 | 1 |
| `typ:pdf anhang:lieferung` | 150 | 9 | 2 |
| `ist:gesendet hat:frage ist:unbeantwortet` | 1440 | 17 | 0 |
| `NICHT anhang:lieferung` | 9850 | 5 | 0 |
Mail öffnen: Mitte 7 ms, längste 9 ms. Erneut nachsehen ohne Änderung: 0.3 s

### 100.000 Mails (247 MB, 4060 Anhänge)
Einlesen 246.0 s (406 Mails/s), Bestand 795 MB, Wortschatz 142698, höchster Speicherbedarf 482 MB
Suche während des Einlesens: Mitte 2 ms, längste 5333 ms
| Abfrage | Treffer | erste Suche ms | wiederholt ms |
|---|---|---|---|
| `(alles)` | 100000 | 1424 | 1 |
| `vertrag` | 38092 | 301 | 3 |
| `*vertrag*` | 60215 | 123 | 3 |
| `rechnugn~` | 38717 | 290 | 3 |
| `"offene frage"` | 85722 | 125 | 4 |
| `rechnung zahlung NICHT entwurf` | 8831 | 126 | 4 |
| `vertrag NAHE/5 rechnung` | 896 | 40 | 4 |
| `von:adler datum:2020` | 186 | 597 | 2 |
| `betrag:1000..2000` | 21775 | 278 | 1 |
| `typ:pdf anhang:lieferung` | 1457 | 55 | 3 |
| `ist:gesendet hat:frage ist:unbeantwortet` | 14574 | 917 | 1 |
| `NICHT anhang:lieferung` | 98543 | 52 | 1 |
Mail öffnen: Mitte 55 ms, längste 211 ms. Erneut nachsehen ohne Änderung: 4.7 s

