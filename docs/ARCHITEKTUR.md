# Architektur

```
Fenster (Chrome, Chromium oder Edge ohne Adresszeile, eigenes Profil)   ui/*.js, ohne Framework und Bauschritt
   │  HTTP nur 127.0.0.1, Schlüssel je Programmstart
server.py ── schnittstelle.py            ein Aufruf = eine Funktion
   ├─ suche.py ── abfrage.py ── woerter.py         Text ⇄ Baum → Mengen → Liste, Filter, Begründung
   ├─ akte.py                                      Vorgangsakte, Stichtag, Entdeckungen, Personen, Themen, Korrekturen
   ├─ bericht.py                                   Ausgabe als PDF, HTML, Markdown, CSV, JSON; Schutz mit Passwort
   ├─ anzeige.py                                   geprüftes HTML, Zusammenhang
   └─ arbeit.Fernlauf ─────── eigener Prozess ───► arbeit.py
                                                    ├─ einlesen.py ── quellen.py, outlook.py    Quelle → Nachricht → Bestand
                                                    │     ├─ nachricht.py    Kopf, Text, Zitat, Signatur, Anhänge
                                                    │     ├─ erkennung.py    Nummern, Beträge, Daten, Fristen, Kennzeichen
                                                    │     └─ auslesen.py     Anhangstext in einem dritten Prozess mit Zeitgrenze
                                                    └─ wissen.py ── aussagen.py                 Vorgänge, Aussagen, Widersprüche, Themen
   beide Prozesse ── speicher.py ── krypto.py      eine Datei, SQLite mit SQLCipher
```

**Warum ein eigener Prozess:** Einlesen und Auswerten rechnen viel. Im selben Python-Prozess bremsten sie jede Suche bis auf Sekunden aus. Auftrag und Schlüssel gehen über die Standardeingabe, nie über die Befehlszeile. Fortschritt kommt zeilenweise als JSON zurück. Stürzt der Hilfsprozess ab, bleibt das Fenster bedienbar, und der nächste Lauf macht an der gespeicherten Stelle weiter.

## Entscheidungen

| Entscheidung | Grund | Verworfen |
|---|---|---|
| Python und SQLite, Oberfläche im App-Fenster des Browsers | Dieselbe Technik wie Aktenkern: Verschlüsselung, Server und Paketbau waren vorhanden und geprüft. Läuft unter Windows und Linux ohne Bauschritt. | Tauri: kleineres eigenes Fenster, aber Rust für Mailparser, PDF und Verschlüsselung neu. Die Oberfläche spricht nur über die Schnittstelle, eine Tauri-Hülle bleibt also möglich. |
| Originale in der Datenbank, gepackt | 100.000 Einzeldateien machen Sicherung und Umzug langsam | Einzeldateien wie im Aktenkern |
| Suchverzeichnis hält Wörter, wie sie dastehen; Lockerung erst beim Suchen über den Wortschatz | Die genaue Suche bleibt genau, das Programm kann zeigen, was es mitgesucht hat | zweites Verzeichnis mit Stammformen |
| Trefferlisten als Bitmengen, dreiwertige Logik | UND, ODER, NICHT kosten auch bei 100.000 Mails fast nichts; „ungewiss“ rechnet richtig mit | alles in einer SQL-Abfrage |
| Regeln und Zählen statt Sprachmodell | jeder Fund nennt seine Stelle und Regel, läuft auf jedem Rechner, kostet nichts | Sprachmodell: laut V3 nur auf Freigabe |
| Vorgang = zusammenhängende Teile eines Netzes, in dem nur starke Beziehungen verbinden | Eine schwache Ähnlichkeit darf nie zwei Sachen verschmelzen | Gruppieren nach Ähnlichkeit |
| Korrekturen hängen am Abdruck der Mail, nicht an Nummern der Datenbank | Alles Abgeleitete darf jederzeit weggeworfen und neu berechnet werden | Korrektur am Ergebnis |
| Passwortgeschützte Ausgabe als HTML mit Web Crypto (PBKDF2, AES-256-GCM) | öffnet sich ohne Zusatzprogramm, geprüfte Verfahren | ZIP-Verschlüsselung: Windows öffnet nur die unsichere alte Art |

## Wissensengine

1. **Aussagen** (`aussagen.py`): Text in Sätze zerlegen, je Satz höchstens eine Aussage: Zusage, Bitte, Entscheidung, Widerruf, Erledigung. Bedingtes („würden“), Berichtetes („angeblich“) und Floskeln fallen heraus. Gespeichert werden Wortlaut, Stelle und Regelname.
2. **Beziehungen** (`wissen.py`), jede mit Art, Wert, Gewicht und Status:

| Art | Grund | Gewicht | verbindet von selbst | Status |
|---|---|---|---|---|
| Antwort | Kennung im Kopf der Mail; bildet das Gespräch | – | ja | belegt |
| Nummer, beschriftet | gleiche Vertrags-, Rechnungs-, Vorgangsnummer; Kundennummern nie | 200 | ja | belegt |
| Kennzeichen ohne Beschriftung | gleiche Zeichenfolge mit Buchstaben und Ziffern; kurze oder fortlaufende nur unter denselben Beteiligten | 150 | ja | belegt, sonst Hinweis |
| Datei | bytegleicher Anhang, von verschiedenen Absendern | 180 | ja | belegt |
| Fassung | Dokument ab 45 % gleich, hin- und hergeschickt zwischen denselben Beteiligten | 110 | ja | ab 90 % belegt, sonst Hinweis |
| Fassung, sonst | vom selben Absender oder ohne gemeinsamen Beteiligten | 40 bis 60 | nein | wie oben |
| Betreff | gleicher Betreff, gleiche Beteiligte | 50 | nein | Hinweis |
| Folge | höchstens 30 Tage auseinander, gemeinsame seltene Wörter | 35 bis 45 | nein | Hinweis |

Die Grenze liegt bei 100. Was in mehr als 40 Gesprächen steht, kennzeichnet nichts.

3. **Vorgänge**: Gespräche, die über Beziehungen ab der Grenze zusammenhängen. Mails, die nur über einen Hinweis dazukamen, sind so gekennzeichnet. Handentscheidungen gehen vor, auch trennende.
4. **Bewertung**: Zusage oder Bitte gilt als erledigt, wenn eine spätere Mail die passende Tat zeigt (gesendete Datei, Zahlung, ausdrückliche Erledigung). Sonst „offen“, was nur heißt: im Bestand nicht belegt.
5. **Widersprüche**: verschiedene Beträge oder Tage zur selben Sache, widerrufene Zusagen, geänderte Werte zwischen Dokumentfassungen. Immer „Hinweis“, bis ein Mensch entscheidet.

Gemessene Güte: `ERKENNUNGSGUETE.md`.

## Datenmodell (Fassung 2)

| Tabelle | Inhalt |
|---|---|
| `quelle`, `ordner`, `datei` | Herkunft; `datei.stelle` ist der Punkt für die Wiederaufnahme |
| `original` | unveränderte Mail, gepackt, mit SHA-256 |
| `mail`, `inhalt`, `adresse` | Kopfdaten; Text getrennt nach eigen, Zitat, Signatur (gepackt) |
| `fundort` | jede Stelle, an der eine Mail liegt, mit Labels und Lesestatus |
| `anhang` | Name, Art, Prüfsumme, Text, Lesezustand mit Grund |
| `fund` | Nummer, Betrag, Datum, Frist mit Stelle, Methode und sicher ja/nein |
| `fehlend` | Kennungen erwähnter, nicht vorhandener Mails |
| `gesperrt` | Prüfsummen entfernter Mails, damit sie nicht wiederkommen |
| `volltext`, `wort` | Suchverzeichnis und Wortschatz |
| `aussage`, `beziehung`, `dokument`, `vorgang`, `vorgang_mail`, `widerspruch`, `schlagwort` | abgeleitet, jederzeit neu berechenbar |
| `korrektur`, `notiz` | vom Menschen, wird nie neu berechnet |
| `suche`, `einstellung`, `problem` | gespeicherte Suchen, Einstellungen, Auffälligkeiten |

**Umstieg von Fassung 1:** beim ersten Öffnen in einem Vorgang; bricht er ab, bleibt die alte Fassung stehen. Danach werden die Vorgänge berechnet. Ein Weg zurück besteht nur über die Sicherung.

**Was „Original unverändert“ heißt:** Thunderbird schreibt eigene Verwaltungszeilen (`X-Mozilla-Status` und ähnliche) in den Kopf und ändert sie beim Lesen. Sie werden abgetrennt und am Fundort aufbewahrt, alles andere bleibt bytegenau. **Ausnahme Outlook:** PST, OST und MSG enthalten keine fertige Mail. MailTrace baut sie nach und kennzeichnet sie als umgewandelt.

**Wann zwei Mails eine sind:** gleiche Kennung, gleiches Datum, gleicher Absender, Betreff, Text und gleiche Anhänge. Unterscheidet sich etwas davon, bleiben beide, mit Hinweis.

## Mailtransport (Stufen 3 und 4, noch nicht gebaut)

Der Transport wird eine weitere Quelle neben `quellen.py`. Festgelegt ist die Grenze, damit nichts umgebaut werden muss:

- **Lesen:** Ein Adapter liefert Ordner und zu jedem Ordner `(Stelle, Rohdaten, Kennzeichen, Labels)`. Mehr braucht `einlesen.py` nicht. Die Stelle ist bei MBOX der Byte-Versatz, bei IMAP `UIDVALIDITY` und `UID`.
- **Nachricht und Ablageort sind getrennt** (`mail` gegen `fundort`). Serverkennungen gehören an den Fundort, nie an die Mail.
- **Schreiben ist ein eigenes Modul** mit eigenem Auftragsspeicher. Suche, Wissensengine und Einlesen bekommen keinen Zugriff darauf und damit technisch keine Möglichkeit, auf dem Server etwas zu ändern.
- **Zugangsdaten** kommen in den Tresor des Betriebssystems, nie in den Bestand.

## Anschluss anderer Programme

- **JSON-Bericht** eines Vorgangs mit Mails, Aussagen, Beziehungen, Gründen und Status; für IncidentTrace oder Aktenkern gedacht.
- **CSV** der Trefferliste und der Akte, **EML** jeder Mail.
- Eine dauerhaft offene Schnittstelle nach außen gibt es bewusst nicht: Sie wäre ein zweiter Zugang zu allen Mails.

## Sicherheit

- Bindung an 127.0.0.1, Prüfung von Host und Herkunft, Schlüssel je Start als Cookie, eigene Kopfzeile für jeden Aufruf.
- Mails als HTML: Freigabeliste (nh3), dann ein Rahmen mit `sandbox` ohne Rechte und einer Inhaltsrichtlinie, die jede Verbindung verbietet.
- Anhänge und Outlook-Dateien: eigener Prozess, Zeitgrenze (40 und 120 Sekunden), begrenztes Entpacken, kein DOCTYPE. Unter Linux zusätzlich höchstens 1,5 GB Speicher für Anhänge; unter Windows fehlt diese Grenze.
- Dienstliche Bestände verlangen Passwort und Freigabevermerk; der Vermerk liegt im verschlüsselten Teil.
- Netzverbindungen des Programms: keine. Das Fenster ist ein Browserprozess, dessen Hintergrunddienste per Startoption abgeschaltet sind.
