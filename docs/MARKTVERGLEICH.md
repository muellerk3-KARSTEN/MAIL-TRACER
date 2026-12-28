# Marktvergleich

Stand 28.12.2026. Grundlage sind öffentlich abrufbare Seiten, **keines der Produkte wurde selbst getestet**. Wo eine Angabe fehlt, steht das da; eine Lücke heißt nicht, dass es die Funktion nicht gibt.

**Zeichen:** ● dokumentiert · ◐ mit Einschränkung dokumentiert · – laut Quelle nicht vorhanden · ? nichts Verlässliches gefunden

| Produkt | Mailbetrieb | Suche in Anhängen | Verknüpfte Bedingungen | Wortabstand | Beziehungen, Zeitachse | Linux | Quelle |
|---|---|---|---|---|---|---|---|
| Outlook | ● | ● viele Arten | ● Felder und Suchordner | ? | ? | ? | [Microsoft: Suche](https://support.microsoft.com/office/learn-to-narrow-your-search-criteria-for-better-searches-in-outlook-d824d1e9-a255-4c8a-8553-276fb895a8da), [Suchordner](https://support.microsoft.com/en-au/outlook/use-outlook-s-built-in-search-filters) |
| Thunderbird | ● | ? | ● Filter, gespeicherte Suchen | ? | ? | ● | [Mozilla: Globale Suche](https://support.mozilla.org/en-US/kb/global-search) |
| Gmail | ● | ◐ Dateiname dokumentiert | ● | ● AROUND | ? | im Browser | [Google: Suchoperatoren](https://support.google.com/mail/answer/7190) |
| eM Client | ● | ● wenn heruntergeladen | ● | ? | ? | ? | [eM Client: Suche](https://www.emclient.com/webdocumentation/en/10.0/emclient/Content/Getting%20Started/Search.htm) |
| Mailbird | ● | ? | ? | ? | ? | – | [Anbietervergleich](https://alternativeto.getmailbird.com/compare/mailbird-vs-mailspring/) |
| Mailspring | ● | ? | ◐ „Advanced search“ | ? | ? | ● | [Anbietervergleich](https://alternativeto.getmailbird.com/compare/mailbird-vs-mailspring/), Lizenz [GPLv3](https://opensource.com/business/18/1/desktop-email-clients) |
| MailStore Home | – nur Archiv | ● | ◐ | ? | ? | – | [ghacks 10.1](https://www.ghacks.net/2017/03/30/email-archiving-software-mailstore-home-10-1-is-out/), [11.0](https://www.ghacks.net/2018/04/19/mailstore-home-11-0/) |
| ePADD | – nur Archiv | ◐ Durchsicht | ● | ? | ● Personen und Begriffe im Zeitverlauf | ? | [GitHub](https://github.com/ePADD/epadd), [Stanford](https://digitalhumanities.stanford.edu/epadd-new-platform-conducting-dh-research-email-correspondence) |
| MailXaminer | – Forensik | ● mit Texterkennung | ● auch unscharf und Muster | ● | ● Verbindungen, Zeitachse | ? | [forensics.wiki](https://forensics.wiki/mailxaminer), [Übersicht](https://www.legaltechnologyhub.com/vendors/mailxaminer/) |
| Relativity | – Prüfplattform | ? | ? | ? | ● Gespräche, Namensabgleich, Fast-Duplikate | ? | [Strukturierte Analyse](https://help.relativity.com/Server2022/Content/Relativity/Analytics/Structured_analytics_set_tab.htm) |
| msgvault | ◐ Abruf und Archiv, kein Versand gefunden | ? | ● wie Gmail | ? | ◐ Personen, Auswertungen | ● | [GitHub, MIT](https://github.com/kenn-io/msgvault) |
| Fabric (fabric.so) | – | ● Dateien im Arbeitsbereich | ◐ nach Bedeutung | ? | ? | im Browser | [Mails in Fabric](https://fabric.so/for-your/emails) |
| BitSpool | ? | ? | ? | ? | ? | ? | **Nicht auffindbar** |
| Gajaro | ? | ? | ? | ? | ? | ? | **Nicht auffindbar** |

Zu BitSpool und Gajaro lieferte je eine Suche nur fremde Produkte. Falls du eine Adresse hast, prüfe ich sie nach.

## Was sich daraus ergibt

1. **Gewöhnliche Mailprogramme suchen gut, erklären aber keinen Zusammenhang.** In den gefundenen Unterlagen zu Outlook, Thunderbird, Gmail, eM Client, Mailbird und Mailspring steht nichts von Vorgängen über mehrere Gespräche hinweg.
2. **Zusammenhänge gibt es in Forensik und Aktenprüfung.** MailXaminer und Relativity zeigen, welche Bausteine sich bewährt haben: Gespräche, Namensabgleich, Fast-Duplikate, Zeitachse. Beides sind Werkzeuge für Ermittler und Kanzleien.
3. **Am nächsten kommt msgvault:** offen, lokal, mit Volltextsuche auf derselben Technik (SQLite FTS5). Es zielt auf Archivieren, Auswerten und das Befragen durch KI. Vorgangsakten mit Belegen oder ein Umgang mit ungewissen Treffern waren in den Unterlagen nicht zu finden.
4. **Fabric** arbeitet als Onlinedienst. Das scheidet für MailTrace aus, weil Mails den Rechner nicht verlassen sollen.

**Nicht behauptet wird**, dass MailTrace als Einziges etwas kann. Dafür reicht eine Durchsicht öffentlicher Seiten nicht.

## Übernommene Ideen, kein übernommener Code

| Idee | Vorbild | In MailTrace |
|---|---|---|
| Gespräche samt Lücken | Relativity | vorhanden |
| Fast-Duplikate und Fassungen | Relativity | Stufe 2 |
| Mehrere Adressen einer Person zusammenführen | Relativity, ePADD | Stufe 2, nur auf Bestätigung |
| Beziehungen und Zeitachse | MailXaminer | Stufe 2 |
| Wortabstand | Gmail, MailXaminer | vorhanden |

## Bausteine für Outlook-Dateien

| Baustein | Lizenz | Befund | Entscheidung |
|---|---|---|---|
| [libpff](https://github.com/libyal/libpff) (PST, OST) | LGPLv3+ | gepflegt, fertige Pakete für Windows und Linux; der Anbieter nennt den Stand selbst „alpha“ | verwenden, im eigenen Prozess, als „in Erprobung“ kennzeichnen |
| java-libpst | – | braucht Java | nein |
| extract-msg (MSG) | GPL | würde MailTrace auf GPL festlegen | nein |
| olefile (Behälterformat von MSG) | BSD | klein, stabil | verwenden; die MSG-Felder liest MailTrace selbst |
| python-oxmsg (MSG) | MIT | Fassung 0.0.2, noch jung | nein, olefile genügt |
