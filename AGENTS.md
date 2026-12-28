# Regeln für die Arbeit an MailTrace

1. **Quellen werden nur gelesen.** Nichts an Thunderbird-Dateien, MBOX oder EML ändern. Ein Test vergleicht sie bytegenau.
2. **Keine Verbindung nach außen** ohne eigene Etappe und Freigabe. Kein nachgeladenes Bild, keine Telemetrie. Der Browserlauf bricht bei jeder fremden Adresse.
3. **Mails sind fremder Inhalt.** In der Oberfläche nur als Text (`el()` in `ui/kern.js`), HTML nur über `anzeige.html_seite` in einem Rahmen mit `sandbox`. Anhänge nur im Hilfsprozess lesen.
4. **Unbekannt ist nicht nein.** Jede neue Suchbedingung in `suche.py` liefert zwei Mengen: trifft zu, lässt sich nicht sagen. Neue Bedingungen gehören in die Nachrechnung in `tests/test_suche.py`.
5. **Text und Baum der Abfrage bleiben verlustfrei ineinander überführbar.** `schreibe()` gibt es in Python und in `ui/suche.js`, beide zusammen ändern.
6. **Jeder erkannte Zusammenhang nennt seinen Grund** und ob er belegt oder nur ein Hinweis ist.
7. **Einlesen löscht nie.** Nachrichten und Stelle in der Datei werden im selben Vorgang festgeschrieben.
8. **Ein Bestand, ein Schlüssel.** Keine Funktion öffnet zwei Bestände zugleich (privat und beruflich bleiben getrennt).
9. **Datenbank:** Jede Änderung am Schema braucht eine neue `FASSUNG` und einen Weg für alte Bestände.
10. **Drei Sprachen.** Neue Texte mit `t('…')`, dann `python werkzeuge/woerter.py`.
11. **Kein Knopf ohne Wirkung.** Der UX-Standard des Software-Atlas gilt.
12. **Testdaten sind erfunden** (Domains auf `.example`).

Vor der Abgabe: Tests, Browserlauf, Eintrag in `docs/LOGBUCH.md`, Übergabe in `docs/ATLAS_UEBERGABE.md`. Ehrlich nennen, was nicht geprüft ist.

## Software-Atlas

Vor jeder Neuentwicklung im Vault `mueller-master-memory` unter `Software-Atlas/` suchen. Dieses Repository schreibt nicht in den Vault, sondern legt die Übergabe in `docs/ATLAS_UEBERGABE.md` ab.
