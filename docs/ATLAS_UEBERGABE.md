# Übergabe an den Software-Atlas

### 2026-12-28 – MailTrace 0.2.0: Wissensengine, Outlook, Berichte, Linux-Paket

- **Stand:** Zweig main, Version 0.2.0
- **Neu:**
  - `mailtrace/aussagen.py` – `saetze`, `finde` – Zusagen, Bitten, Entscheidungen, Widerrufe, Erledigungen satzweise mit Stelle, Regel und Frist (Deutsch, Englisch, Spanisch) – ohne dieses Projekt nutzbar: fast (braucht `woerter.stamm`) – direct_transfer (IncidentTrace: Zusagen in Chatverläufen)
  - `mailtrace/wissen.py` – `berechne`, `_nummern`, `_fassungen`, `_schreibe`, `_Verband`, `bewerte`, `_widersprueche` – Vorgänge aus begründeten Beziehungen, Korrekturen gehen vor – adapted_transfer (Aktenkern: Akten vorschlagen)
  - `mailtrace/wissen.py` – `signatur`, `aehnlich`, `geaendert` – Dokumentfassungen mit MinHash finden und geänderte Werte nennen – direct_transfer
  - `mailtrace/akte.py` – `akte`, `entdeckungen`, `entscheide` – Akte mit Stichtag, Vorschläge, zurücknehmbare Entscheidungen – adapted_transfer
  - `mailtrace/bericht.py` – `Pseudonym`, `pdf`, `schuetze` – Bericht in fünf Formaten, Namen ersetzen, Datei, die sich im Browser mit Passwort öffnet – `schuetze` direct_transfer
  - `mailtrace/outlook.py` – `msg`, `pst`, `zu_mail` – Outlook-Dateien in gewöhnliche Mails umwandeln, im eigenen Prozess – direct_transfer
  - `mailtrace/arbeit.py` – `Fernlauf`, `hilfsprozess` – lange Arbeit an einem verschlüsselten Bestand im eigenen Prozess, Schlüssel über die Standardeingabe – adapted_transfer (Aktenkern)
  - `werkzeuge/paket_bauen.py`, `mailtrace.sh` – ein Paketbau für Windows und Linux – adapted_transfer
  - `werkzeuge/handbuch_bauen.py` – Handbuch, dessen Beschriftungen aus der Oberfläche kommen und dessen Beispiele beim Bau ausgeführt werden – adapted_transfer
- **Geändert:** `speicher.py` (Fassung 2, Umstieg, Wiederherstellen mit Prüfsummen), `einlesen.py` (Entfernen, Neuaufbau), `erkennung.py` (Kennzeichen ohne Beschriftung), `suche.py`, `abfrage.py` (neue Felder), gesamte Oberfläche
- **Entfernt:** nichts
- **Bedienung:** Vorgangsakte mit Zeitregler; „belegt“ gegen „Hinweis“; jede Aussage springt zur Textstelle; Praxistest mit Zeitmessung im Programm, dessen Ausgabe keine Inhalte enthält
- **Anti-Patterns:** Aufräumregel mit Platzhalter trifft unter Windows andere Dateien, weil Groß- und Kleinschreibung gleich gilt (`thread*` löschte `threading.py`); lange Werte in einer SQLite-Tabelle `WITHOUT ROWID` verdreifachen den Platzbedarf; Rechenlast im selben Python-Prozess macht die Oberfläche zäh
- **Übernommen:** Grundsatz aus `cmp-data-verknuepfung-mit-grund`; im Übrigen siehe LOGBUCH
- **Abhängigkeiten:** neu libpff-python (LGPL-3.0-or-later), olefile (BSD); freiwillig Tesseract
- **Tests:** `python -m pytest tests` 185 bestanden; `python tests/browserlauf.py` 77 bestanden; Selbsttest der fertigen Pakete; Windows Server, Ubuntu, Debian 11
- **Bekannte Fehler und Grenzen:** docs/STAND.md

### 2026-12-28 – MailTrace 0.1.0: Einlesen, Suche, Oberfläche

- **Neu:** `quellen.py` (MBOX mit Wiederaufnahme, Thunderbird-Konten finden), `nachricht.py` (Mail in Kopf, eigenen Text, Zitat, Signatur, Anhänge zerlegen), `abfrage.py` (Abfragesprache, Text ⇄ Baum), `suche.py` (dreiwertige Suche über Bitmengen), `woerter.py` (Wortformen, Tippfehler), `erkennung.py` (Nummern, Beträge, Daten, Fristen), `auslesen.py` (PDF- und Office-Text im Hilfsprozess), `anzeige.py` (fremdes HTML entschärfen), `ui/liste.js` (Liste, die nur den sichtbaren Teil zeichnet)
- **Übernommen:** MEIN-AKTENSCHRANK `krypto.py`, `speicher.py`, `server.py`, `werkzeuge/paket_bauen.py` @0fbd678 (gekürzt, angepasst); IBAN-Prüfziffer aus familienarchiv-tool

**Aufnahme in den Atlas:** Der Betreiber hat sie in diesem Auftrag ausdrücklich verlangt. Sie steht im Vault unter `Software-Atlas/06-Protokolle/aenderungslog.md`.
