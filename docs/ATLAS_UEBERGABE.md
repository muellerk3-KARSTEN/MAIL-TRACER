# Übergabe an den Software-Atlas

### 2026-12-28 – siehe Commit – MailTrace 0.1.0: Einlesen, Suche, Oberfläche

- **Stand:** Zweig main, Version 0.1.0, neues Repository MAIL-TRACER
- **Neu:**
  - `mailtrace/quellen.py` – `mbox`, `thunderbird`, `untersuche` – MBOX blockweise mit Wiederaufnahmestelle lesen, Thunderbird-Konten finden – läuft ohne dieses Projekt: ja – direct_transfer (Aktenkern: Mails als Unterlagen aufnehmen)
  - `mailtrace/nachricht.py` – `lies`, `zerlege`, `html_zu_text` – E-Mail in Kopf, eigenen Text, Zitat, Signatur, Anhänge zerlegen (Deutsch, Englisch, Spanisch) – ja – direct_transfer (IncidentTrace: Mailverläufe)
  - `mailtrace/abfrage.py` – `lies`, `schreibe`, `pruefe` – Abfragesprache mit verlustfreiem Wechsel zwischen Text und Baum – ja – adapted_transfer (Aktenkern, WWW Research)
  - `mailtrace/suche.py` – `Auswertung`, `menge`, `facetten` – dreiwertige Suche über Bitmengen mit Trefferzahlen und Fundstellen – adapted_transfer
  - `mailtrace/woerter.py` – `norm`, `stamm`, `abstand_hoechstens` – Schreibweisen, Wortformen, Tippfehler ohne Wörterbuch – ja – direct_transfer
  - `mailtrace/erkennung.py` – `finde` – Nummern, Beträge, Daten, Fristen mit Stelle in drei Sprachen – ja – direct_transfer
  - `mailtrace/auslesen.py` – `Leser` – dauerhafter Hilfsprozess für PDF- und Office-Text mit Zeitgrenze – ja – direct_transfer
  - `mailtrace/anzeige.py` – `html_seite` – fremdes HTML entschärft anzeigen – ja – direct_transfer
  - `mailtrace/ui/liste.js` – Liste, die nur den sichtbaren Teil zeichnet – adapted_transfer
- **Bedienung:** Suche als Text und als Bausteine auf demselben Baum; Meldung „lässt sich nicht sagen“ statt eines falschen Nein; Spur mit gestricheltem Punkt für Fehlendes
- **Übernommen:** MEIN-AKTENSCHRANK `krypto.py`, `speicher.py`, `server.py`, `werkzeuge/paket_bauen.py` @0fbd678 (gekürzt, angepasst); IBAN-Prüfziffer aus familienarchiv-tool
- **Abhängigkeiten:** cryptography, nh3 (neu im Bestand), pypdfium2, sqlcipher3
- **Schnittstellen und Datenformate:** Bestand Fassung 1 (docs/ARCHITEKTUR.md)
- **Tests:** `python -m pytest tests` 131 bestanden; `python tests/browserlauf.py` 50 bestanden; beides auf Linux und Windows Server
- **Bekannte Fehler und Grenzen:** docs/STAND.md
- **Übernahme in den Atlas:** ausstehend

```text
ATLAS-ABSCHLUSSMELDUNG
Software-Atlas konsultiert:            Ja
Vorhandene Komponenten geprüft:        Ja (Suchworte: siehe LOGBUCH)
Komponenten übernommen:                cmp-persistence-zwischenspeicher-am-bestand, cmp-ui-lokale-browseroberflaeche-mit-formular-token (über MEIN-AKTENSCHRANK)
Referenzimplementierungen im Code gelesen: MEIN-AKTENSCHRANK krypto, speicher, server, suche (Anfang), paket_bauen; INCIDENT-TOOL 73-suche.js
Neue Fähigkeiten entwickelt:           Mailformate lesen, Abfragesprache, dreiwertige Suche, Mailtext zerlegen
Neuentwicklung trotz Bestand:          Volltextsuche und Arbeitsfläche, Gründe im LOGBUCH
Software-Datenblatt aktualisiert:      steht in der Übergabenotiz
Fähigkeitenkatalog aktualisiert:       steht in der Übergabenotiz
Rechnerregister aktualisiert:          nicht betroffen
Engine-Katalog aktualisiert:           Nein, Übernahme im Vault
Interaktionskatalog aktualisiert:      Nein, Übernahme im Vault
Anti-Pattern-Register aktualisiert:    nicht betroffen
Übernahmekarten aktualisiert:          Nein, Übernahme im Vault
Kombinationsregister aktualisiert:     Nein, Übernahme im Vault
UX-Standard eingehalten:               Ja, soweit prüfbar
Testnachweise ergänzt:                 steht in der Übergabenotiz
Übergabenotiz:                         docs/ATLAS_UEBERGABE.md, siehe Commit
Atlas-Commit:                          ausstehend
Offene Dokumentationspunkte:           V3 der Master-Anweisung liegt nicht vor
```
