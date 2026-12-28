# Lizenzen der Bausteine

Die vollständigen Texte liegen im Paket im Ordner `Lizenzen`. Genaue Fassungen und Prüfsummen: `requirements.lock` (Windows), `requirements-linux.lock`.

| Baustein | Wozu | Lizenz | Im Paket |
|---|---|---|---|
| Python 3.13 (python-build-standalone) | Laufzeit | PSF-2.0, dazu Lizenzen mitgelieferter Bibliotheken | ja |
| sqlcipher3, darin SQLCipher, SQLite, OpenSSL | verschlüsselte Datenbank | zlib-Art; BSD-3-Clause; gemeinfrei; Apache-2.0 | ja |
| cryptography | Schlüssel, geschützte Ausgabe | Apache-2.0 oder BSD-3-Clause | ja |
| cffi, pycparser | Unterbau von cryptography | MIT-0; BSD-3-Clause | ja |
| nh3 | fremdes HTML entschärfen | MIT | ja |
| pypdfium2, PDFium | PDF lesen und schreiben | BSD-3-Clause, Apache-2.0, dazu Bestandteile von PDFium | ja |
| libpff-python | PST und OST lesen | **LGPL-3.0-or-later** | ja |
| olefile | MSG lesen | BSD-2-Clause | ja |
| Atkinson Hyperlegible Next, Source Sans 3 | Schriften | OFL-1.1 | ja |
| Tesseract | Texterkennung | Apache-2.0 | nein, freiwillig vom Nutzer installiert |

**LGPL bei libpff:** Der Baustein liegt als eigene, austauschbare Datei im Paket und ist unverändert. Wer MailTrace weitergibt, muss den Lizenztext und den Bezug zum Quelltext (github.com/libyal/libpff) mitgeben. MailTrace selbst wird dadurch nicht zur LGPL. Das ist eine technische Einordnung, keine Rechtsberatung.

**MailTrace selbst** hat noch keine Lizenz. Vor einer Weitergabe an andere ist das festzulegen.
