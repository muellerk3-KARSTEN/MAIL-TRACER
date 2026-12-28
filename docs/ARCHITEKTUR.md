# Architektur

```
Fenster (Edge oder Chrome ohne Adresszeile, eigenes Profil)   ui/*.js, ohne Framework und Bauschritt
   │  HTTP nur 127.0.0.1, Schlüssel je Programmstart
server.py ── schnittstelle.py      ein Aufruf = eine Funktion
   ├─ suche.py ── abfrage.py ── woerter.py     Text ⇄ Baum → Mengen → Liste, Filter, Begründung
   ├─ anzeige.py                                geprüftes HTML, Zusammenhang
   ├─ einlesen.py ── quellen.py                 Quelle → Nachricht → Bestand
   │     ├─ nachricht.py   Kopf, Text, Zitat, Signatur, Anhänge
   │     ├─ erkennung.py   Nummern, Beträge, Daten, Fristen
   │     └─ auslesen.py    Anhangstext im Hilfsprozess mit Zeitgrenze
   └─ speicher.py ── krypto.py                  eine Datei, SQLite mit SQLCipher
```

Der spätere Mailtransport (IMAP, SMTP) wird eine weitere Quelle neben `quellen.py` und schreibt über denselben Weg in den Bestand. Analyse und Suche wissen nicht, woher eine Mail kam.

## Entscheidungen

| Entscheidung | Grund | Verworfen |
|---|---|---|
| Python und SQLite, Oberfläche im App-Fenster des Browsers | Dieselbe Technik wie Aktenkern: Verschlüsselung, Server und Paketbau waren vorhanden und geprüft. Läuft unter Windows und Linux ohne Bauschritt. | Tauri: kleineres eigenes Fenster, aber Rust für Mailparser, PDF und Verschlüsselung neu. Die Oberfläche spricht nur über die Schnittstelle, eine Tauri-Hülle bleibt also möglich. |
| Originale in der Datenbank, gepackt | 100.000 Einzeldateien machen Sicherung und Umzug langsam | Einzeldateien wie im Aktenkern |
| Suchverzeichnis hält Wörter, wie sie dastehen; Lockerung erst beim Suchen über den Wortschatz | Die genaue Suche bleibt genau, das Programm kann zeigen, was es mitgesucht hat, und es braucht nur ein Verzeichnis | zweites Verzeichnis mit Stammformen |
| Trefferlisten als Bitmengen, dreiwertige Logik | UND, ODER, NICHT kosten auch bei 100.000 Mails fast nichts; „ungewiss“ rechnet richtig mit | alles in einer SQL-Abfrage |
| Zwei Datenbankverbindungen | Einlesen blockiert das Lesen nicht | eine Verbindung mit Sperre |
| Regeln statt Sprachmodell | jeder Fund nennt seine Stelle, läuft auf jedem Rechner | – |

## Datenmodell

| Tabelle | Inhalt |
|---|---|
| `quelle`, `ordner`, `datei` | Herkunft; `datei.stelle` ist der Punkt für die Wiederaufnahme |
| `original` | unveränderte Mail, gepackt, Schlüssel ist der SHA-256 |
| `mail`, `inhalt`, `adresse` | Kopfdaten; Text getrennt nach eigen, Zitat, Signatur |
| `fundort` | jede Stelle, an der eine Mail liegt, mit Labels und Lesestatus |
| `anhang` | Name, Art, Prüfsumme, Text, Lesezustand mit Grund |
| `fund` | Nummer, Betrag, Datum, Frist mit Stelle, Methode und sicher ja/nein |
| `fehlend` | Kennungen erwähnter, nicht vorhandener Mails |
| `volltext`, `wort` | Suchverzeichnis und Wortschatz, jederzeit neu erzeugbar |
| `suche`, `einstellung`, `problem` | gespeicherte Suchen, Einstellungen, Auffälligkeiten |

**Was „Original unverändert“ heißt:** Thunderbird schreibt eigene Verwaltungszeilen (`X-Mozilla-Status` und ähnliche) in den Kopf und ändert sie beim Lesen. Sie werden abgetrennt und am Fundort aufbewahrt, alles andere bleibt bytegenau.

**Wann zwei Mails eine sind:** gleiche Kennung, gleiches Datum, gleicher Absender, Betreff, Text und gleiche Anhänge. Unterscheidet sich etwas davon, bleiben beide, mit Hinweis.

## Sicherheit

- Bindung an 127.0.0.1, Prüfung von Host und Herkunft, Schlüssel je Start als Cookie, eigene Kopfzeile für jeden Aufruf.
- Mails als HTML: Freigabeliste (nh3), dann ein Rahmen mit `sandbox` ohne Rechte und einer Inhaltsrichtlinie, die jede Verbindung verbietet.
- Anhänge: eigener Prozess, 40 Sekunden, begrenztes Entpacken, kein DOCTYPE. Unter Linux zusätzlich höchstens 1,5 GB Speicher; unter Windows fehlt diese Grenze.
- Netzverbindungen des Programms: keine. Das Fenster ist ein Edge- oder Chrome-Prozess, dessen Hintergrunddienste per Startoption abgeschaltet sind.
