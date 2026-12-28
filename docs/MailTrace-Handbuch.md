# MailTrace 0.1.0: Handbuch

MailTrace liest Mails von deinem Rechner ein und macht sie durchsuchbar, bis in PDF- und Office-Anhänge. Es ändert nichts an den Originalen, sendet nichts und verbindet sich mit keinem Server. **Senden und Empfangen kommt in einer späteren Etappe.** Bis dahin bleibt Thunderbird dein Mailprogramm.

## Erster Start

1. ZIP-Datei mit der rechten Maustaste anklicken, **Alle extrahieren**.
2. Im entpackten Ordner **MailTrace starten.bat** doppelklicken. Meldet Windows „Der Computer wurde durch Windows geschützt“, auf **Weitere Informationen** und **Trotzdem ausführen** klicken. Die Meldung kommt, weil das Programm keine gekaufte Signatur hat.
3. **Mit Beispielmails ausprobieren** anklicken. 16 erfundene Mails zeigen, was die Suche kann.

Läuft etwas nicht, **Selbsttest.bat** doppelklicken. Das prüft den Rechner mit erfundenen Mails und nennt die Stelle.

![Einstieg](bilder/01-einstieg.webp)

## Eigene Mails einlesen

1. In Thunderbird dafür sorgen, dass die Mails auf dem Rechner liegen: Rechtsklick auf das Konto, **Einstellungen**, **Synchronisation & Speicherplatz**, **Nachrichten dieses Kontos auf diesem Computer bereithalten**. Danach **Datei**, **Offline**, **Herunterladen/Synchronisieren**. Ohne diesen Schritt hat Thunderbird oft nur die Kopfzeilen.
2. In MailTrace **Mails einlesen** anklicken. Gefundene Thunderbird-Konten sind schon angehakt. **Weiter**.
3. Passwort wählen, **Anlegen und einlesen**. Das Passwort lässt sich nicht zurücksetzen.

Lesen und Suchen geht schon, während eingelesen wird. **Anhalten** ist jederzeit möglich, beim nächsten Mal geht es an derselben Stelle weiter. Später holt **Mails einlesen → Nach neuen Mails sehen** nur das Neue.

Einzelne EML- oder MBOX-Dateien lassen sich ins Fenster ziehen. **Outlook-Dateien (PST, OST, MSG) kann MailTrace noch nicht lesen.** Umweg: das Outlook-Konto in Thunderbird einrichten und von dort einlesen.

Dienstliche Mails erst einlesen, wenn dein Arbeitgeber das erlaubt hat, und dann in einen eigenen Bestand.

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

### Felder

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
| `hat:` | `hat:frist` | anhang, frage, frist, betrag, nummer, cc, bcc, label |
| `ist:` | `ist:unbeantwortet` | gelesen, ungelesen, markiert, gesendet, empfangen, rundmail, beantwortet, unbeantwortet, mehrfach, verschwunden, unlesbar, mangelhaft |

Nützlich: `ist:gesendet hat:frage ist:unbeantwortet` zeigt deine Fragen, auf die im Bestand keine Antwort liegt.

### Grafische Suche

**Grafisch** neben dem Suchfeld öffnet dieselbe Suche als Bausteine. Beide Darstellungen lassen sich mitten in der Arbeit wechseln.

![Grafische Suche](bilder/06-grafisch.webp)

### Wenn etwas ungewiss ist

Einen eingescannten Anhang kann MailTrace nicht lesen. Es behauptet dann nicht „kommt nicht vor“, sondern meldet: *Bei 1 weiteren Mail lässt es sich nicht sagen.* **Ansehen** zeigt genau diese Mails.

### Suchen aufheben

**Suche speichern** legt links einen Ordner an, der sich selbst füllt. **Als Tabelle ausgeben** schreibt die Trefferliste für Excel.

## Lesen und Zusammenhang

![Zusammenhang](bilder/05-zusammenhang.webp)

- **Spur:** alle Mails eines Gesprächs. Ein gestrichelter Punkt steht für eine Mail, die erwähnt wird, aber fehlt.
- **Könnte dazugehören:** andere Gespräche mit derselben Nummer (*belegt*) oder mit gleichem Betreff und gleichen Beteiligten (*Hinweis*).
- **Im Text gefunden:** Nummern, Beträge und Fristen. Ein Klick sucht sie überall. Gestrichelt umrandet heißt unsicher.
- **Text / Gestaltet:** Die gestaltete Ansicht lädt nichts aus dem Internet. Verweise sind absichtlich nicht anklickbar; ihr wahres Ziel steht unter der Mail.

## Oberfläche anpassen

Oben rechts stehen drei Layouts: **Klassisch**, **Recherche** und **Breit**. Trennlinien lassen sich ziehen, jedes Layout merkt sich seine Breiten. Farben, Schriftgröße, Zeilenhöhe und Sprache stehen unter **Einstellungen**.

Tasten: `/` springt in die Suche, `↑` `↓` oder `j` `k` blättern, `Esc` schließt.

## Sichern und löschen

**Einstellungen → Sicherung anlegen** schreibt eine geprüfte Kopie auf einen anderen Datenträger. Sie braucht dasselbe Passwort. Zum Wiederherstellen auf der Startseite **Einen vorhandenen Bestand oder eine Sicherung öffnen** wählen. Wer einen Bestand löschen will, schließt MailTrace und löscht dessen Ordner; er steht in den Einstellungen.
