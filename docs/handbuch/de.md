# MailTrace {FASSUNG}: Handbuch

MailTrace liest Mails von deinem Rechner ein, macht sie bis in die Anhänge durchsuchbar und stellt zusammen, was zusammengehört: Vorgänge, Zusagen, Widersprüche, Offenes. Es ändert nichts an den Originalen, sendet nichts und verbindet sich mit keinem Server. **Senden und Empfangen kommt in einer späteren Etappe.** Bis dahin bleibt Thunderbird dein Mailprogramm.

## Erster Start

**Windows 10 und 11**

1. ZIP-Datei mit der rechten Maustaste anklicken, **Alle extrahieren**.
2. Im entpackten Ordner **MailTrace starten.bat** doppelklicken. Meldet Windows „Der Computer wurde durch Windows geschützt“, auf **Weitere Informationen** und **Trotzdem ausführen** klicken. Die Meldung kommt, weil das Programm keine gekaufte Signatur hat.

**Linux** (64 Bit, glibc ab 2.28: Debian ab 10, Ubuntu ab 20.04, Mint ab 20, Fedora ab 29)

1. Die Datei `MailTrace-{FASSUNG}-Linux.tar.gz` entpacken.
2. Im Ordner **mailtrace.sh** starten. **Menüeintrag anlegen.sh** trägt MailTrace ins Anwendungsmenü ein. Am schönsten läuft es mit Chrome oder Chromium in einem eigenen Fenster; fehlt beides, öffnet sich der Standardbrowser.

Danach [[Mit Beispielmails ausprobieren]] anklicken. 16 erfundene Mails zeigen, was das Programm kann. Läuft etwas nicht, **Selbsttest** im selben Ordner starten: Er prüft den Rechner mit erfundenen Mails und nennt die Stelle.

![Einstieg](bilder/01-einstieg.webp)

## Eigene Mails einlesen

**Aus Thunderbird**

1. In Thunderbird dafür sorgen, dass die Mails auf dem Rechner liegen: Rechtsklick auf das Konto, **Einstellungen**, **Synchronisation & Speicherplatz**, **Nachrichten dieses Kontos auf diesem Computer bereithalten**. Danach **Datei**, **Offline**, **Herunterladen/Synchronisieren**. Ohne diesen Schritt hat Thunderbird oft nur die Kopfzeilen.
2. Thunderbird am besten schließen, damit es während des Einlesens nichts verschiebt.
3. In MailTrace [[Mails einlesen]] anklicken und die gewünschten Konten anhaken. **Von selbst ist nichts ausgewählt.** Dann [[Weiter]].
4. Angeben, ob die Mails privat oder dienstlich sind, Passwort wählen, [[Anlegen und einlesen]]. Das Passwort lässt sich nicht zurücksetzen.

Lesen und Suchen geht schon, während eingelesen wird. Anhalten ist jederzeit möglich, beim nächsten Mal geht es an derselben Stelle weiter. Später holt [[Nach neuen Mails sehen]] nur das Neue.

**Aus Outlook:** PST-, OST- und MSG-Dateien kann MailTrace lesen, wenn du ihren Ordner angibst. Das ist **in Erprobung**: geprüft an fremden Beispieldateien, noch nicht an einem echten Postfach. Beschädigte Ordner werden gemeldet und ausgelassen, Termine und Kontakte ebenfalls. Die Mail wird dabei nachgebaut; das Original bleibt die Outlook-Datei.

**Aus Gmail:** Bei Google unter **Google Takeout** nur Gmail auswählen und herunterladen. In der ZIP-Datei liegt eine MBOX-Datei; ihren Ordner in MailTrace angeben. Die Labels kommen mit.

**Einzelne Dateien** (EML, MBOX) lassen sich ins Fenster ziehen.

**Dienstliche Mails** erst einlesen, wenn dein Arbeitgeber das erlaubt hat. MailTrace verlangt dafür ein Passwort und einen Vermerk, wer es wann freigegeben hat, und legt einen eigenen Bestand an.

## Suchen

Wörter eintippen genügt. MailTrace sucht Wortformen mit und sagt unter dem Suchfeld, welche.

| Eingabe | Findet |
|---|---|
| `vertrag` | Vertrag, Verträge, Vertrages; ü und ue, ß und ss gelten als gleich |
| `=vertrag` | nur genau dieses Wort |
| `vertrag~` | auch mit Tippfehlern: ein Fehler ab 4 Buchstaben, zwei ab 8 |
| `vertrag*` | alles, was so beginnt |
| `*vertrag*` | auch mitten im Wort, etwa Mietvertragsentwurf |
| `"zum ersten juli"` | genau diese Wortfolge |
| `kündigung NAHE/5 frist` | beide Wörter, höchstens 5 Wörter dazwischen |
| `vertrag lind` | beides muss vorkommen |
| `vertrag ODER police` | eines von beiden |
| `vertrag NICHT entwurf` oder `vertrag -entwurf` | ohne Entwurf |
| `(rosen ODER turnier) datum:2025` | Klammern gruppieren |

**UND, ODER, NICHT, NAHE** müssen groß geschrieben sein. AND, OR, NOT, NEAR gehen auch.

### Alle Felder

| Feld | Beispiel | Bedeutung |
|---|---|---|
| `betreff:` `text:` `zitat:` `signatur:` | `text:kündigung` | nur in diesem Teil; `text:` ist das selbst Geschriebene ohne Zitat |
| `anhang:` `datei:` `typ:` | `typ:pdf anhang:gutachten` | Inhalt, Dateiname, Art |
| `von:` `an:` `cc:` `bcc:` `beteiligt:` | `von:"petra lind"` | Name oder Adresse |
| `domain:` | `domain:firma.example` | alle Adressen dieser Firma, auch Unterdomains |
| `datum:` `empfangen:` | `datum:2024-01..2024-06` | Tag, Monat, Jahr oder Bereich; auch `heute`, `gestern`, `letzte-30`, `>=2024-05` |
| `frist:` `ereignis:` | `frist:2025-07` | Fristen und Daten, die im Text stehen |
| `betrag:` | `betrag:500..900`, `betrag:>=1000usd` | Beträge in jeder Schreibweise |
| `nummer:` | `nummer:VN20241187` | Vertrags-, Rechnungs-, Kundennummern, IBAN; Trennzeichen sind egal |
| `groesse:` | `groesse:>5mb` | Größe der Mail |
| `konto:` `ordner:` `label:` | `ordner:Archiv` | Ablageort |
| `thema:` | `thema:heizung` | Gespräche, für die dieses Wort kennzeichnend ist |
| `hat:` | `hat:zusage` | anhang, frage, frist, betrag, nummer, cc, bcc, label, vorgang, zusage, bitte, entscheidung, widerruf, erledigt, offenes, widerspruch |
| `ist:` | `ist:unbeantwortet` | gelesen, ungelesen, markiert, gesendet, empfangen, rundmail, beantwortet, unbeantwortet, mehrfach, verschwunden, unlesbar, mangelhaft |
| `beleg:` | `beleg:hinweis` | wie sicher die Zuordnung zum Vorgang ist: belegt, hinweis, bestaetigt |
| `gespraech:` `vorgang:` `bezug:` | | setzt das Programm selbst ein, wenn du auf einen Zusammenhang klickst |

Nützlich: `ist:gesendet hat:frage ist:unbeantwortet` zeigt deine Fragen, auf die im Bestand keine Antwort liegt. `hat:zusage hat:offenes von:krause` zeigt Zusagen von Krause, zu denen keine Erledigung gefunden wurde.

### Grafische Suche

[[Grafisch]] neben dem Suchfeld öffnet dieselbe Suche als Bausteine. Beide Darstellungen lassen sich mitten in der Arbeit wechseln.

![Grafische Suche](bilder/06-grafisch.webp)

### Wenn etwas ungewiss ist

Einen eingescannten Anhang kann MailTrace ohne Texterkennung nicht lesen. Es behauptet dann nicht „kommt nicht vor“, sondern sagt, wie viele Mails unklar bleiben. [[Ansehen]] zeigt genau diese Mails.

**Texterkennung:** Ist auf dem Rechner das freie Programm Tesseract installiert, liest [[Einstellungen]] unter „Pflege“ die Scans nach. Mitgeliefert wird es nicht, weil das Paket sonst um ein Vielfaches größer wäre.

### Suchen aufheben und vergleichen

- [[Suche speichern]] legt links einen Ordner an, der sich selbst füllt.
- [[Vergleichen]] merkt sich eine Suche. Nach der nächsten siehst du, welche Mails neu und welche weggefallen sind.
- [[Als Tabelle ausgeben]] schreibt die Trefferliste für Excel.

## Vorgänge

Ein Vorgang fasst Mails zusammen, die zur selben Sache gehören, auch bei verschiedenem Betreff, verschiedenen Absendern und in verschiedenen Konten.

![Vorgangsakte](bilder/13-vorgang.webp)

**Belegt** heißt: Eine Antwortkennung, dieselbe Nummer oder dieselbe Datei verbindet die Mails. Zwei weniger sichere Merkmale verbinden ebenfalls, sind aber als **Hinweis** gekennzeichnet: eine Nummer, die nirgends „Vertragsnummer“ oder ähnlich heißt, und eine überarbeitete Fassung desselben Dokuments, die zwischen denselben Beteiligten hin und her ging. Alles Schwächere wird dir nur vorgeschlagen. Zu jeder Verbindung steht der Grund.

Die Akte zeigt:

- **Verlauf** mit Zusagen, Bitten, Entscheidungen und Widerrufen im Wortlaut. Ein Klick springt zur Textstelle.
- **Offen:** Zusagen und Bitten, zu denen im Bestand keine Erledigung liegt. Das heißt nicht, dass sie offen sind; vielleicht wurde telefoniert.
- **Widersprüche:** verschiedene Beträge, Termine oder Aussagen zur selben Sache, beide Stellen nebeneinander.
- **Beteiligte, Beziehungen, Nummern, Tage im Text** und Vorschläge, was noch dazugehören könnte.
- **Notizen** für das, was in keiner Mail steht.

Mit dem **Zeitregler** siehst du den Stand von damals: nur, was bis zu diesem Tag geschrieben war.

### Berichtigen

Die Erkennung arbeitet mit festen Regeln und irrt sich. [[Falsch erkannt]], [[Ist erledigt]], [[Gehört nicht dazu]], [[Zusammenführen]] und [[Gehört zusammen]] stellen es richtig. Deine Entscheidungen gehen vor und bleiben bei jedem neuen Einlesen erhalten. Unter [[Einstellungen]] stehen sie alle und lassen sich zurücknehmen.

### Bericht

[[Bericht]] schreibt die Akte als PDF, HTML, Markdown, Tabelle oder Daten. Zwei Haken:

- [[Namen und Nummern ersetzen]] macht aus Personen „Person 2“, überall gleich. Straßen, Orte, Tage und Beträge bleiben stehen. Vor der Weitergabe durchlesen.
- [[Mit Passwort]] erzeugt eine HTML-Datei, die sich in jedem Browser nur mit dem Passwort öffnet. Ohne Schutz liegt die Datei lesbar im Ordner Downloads.

![Bericht](bilder/16-bericht.webp)

## Entdeckungen, Personen, Themen

- **Entdeckungen:** mögliche Verbindungen, mögliche Widersprüche, Offenes mit Frist, vermutlich dieselbe Person unter zwei Adressen. Jeder Vorschlag nennt seinen Grund; du entscheidest.
- **Personen:** mit wem du worüber schreibst, was offen ist, welche Adressen zusammengehören.
- **Themen:** Wörter, die einzelne Gespräche kennzeichnen. Das ist gezählt, nicht verstanden.

![Entdeckungen](bilder/17-entdeckungen.webp)

## Eine Mail lesen

![Zusammenhang](bilder/05-zusammenhang.webp)

- **Gespräch** rechts: alle Mails des Wechsels. Ein gestrichelter Punkt steht für eine Mail, die erwähnt wird, aber fehlt.
- **Darin erkannt** und **Im Text gefunden:** Aussagen, Nummern, Beträge und Fristen. Ein Klick sucht sie überall. Gestrichelt umrandet heißt unsicher.
- **Gestaltet** zeigt die Mail wie vom Absender gedacht, lädt aber nichts aus dem Internet. Verweise sind absichtlich nicht anklickbar; ihr wahres Ziel steht unter der Mail.

## Oberfläche anpassen

Oben rechts stehen die Layouts **Klassisch**, **Recherche** und **Breit**. Trennlinien lassen sich ziehen, jedes Layout merkt sich seine Breiten. [[Als eigenes Layout speichern]] legt ein weiteres unter eigenem Namen an. In der Tabellenansicht wählst du die Spalten selbst. Farben, Schriftgröße, Zeilenhöhe und Sprache stehen unter [[Einstellungen]].

Tasten: `/` springt in die Suche, `↑` `↓` oder `j` `k` blättern, `Esc` schließt.

## Sichern, wiederherstellen, entfernen

- **Sichern:** Einstellungen, [[Sicherung anlegen]], am besten auf einen anderen Datenträger. Sie braucht dasselbe Passwort.
- **Wiederherstellen:** auf der Startseite [[Sicherung prüfen oder wiederherstellen]]. MailTrace vergleicht jede Mail mit ihrer Prüfsumme und legt den Bestand in einen neuen Ordner. Die Sicherung bleibt unverändert.
- **Einzelne Mails entfernen:** danach suchen, [[Treffer entfernen]]. Sie verschwinden aus MailTrace, nicht aus Thunderbird, und kommen beim nächsten Einlesen nicht wieder. Frühere Sicherungen enthalten sie weiterhin.
- **Alles löschen:** MailTrace schließen und den Ordner des Bestands löschen; er steht in den Einstellungen.

**Von 0.1.0 umsteigen:** denselben Bestand öffnen. MailTrace stellt ihn beim ersten Öffnen um und rechnet die Vorgänge aus. Vorher eine Sicherung anlegen; 0.1.0 kann den umgestellten Bestand nicht mehr öffnen.

## Praxistest

Unter **Praxistest** stehen 30 Fragen an deine eigenen Mails, etwa „Finde ein PDF über ein Wort, das nur im Dokument steht“. MailTrace misst Zeit und Klicks, du sagst, ob das Ergebnis stimmte. Die Ausgabe enthält nur Zahlen, keine Mailinhalte und keine Suchwörter. Erst dieser Test zeigt, wie gut die Erkennung bei dir ist.
