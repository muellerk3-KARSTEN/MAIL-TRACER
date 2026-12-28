# MailTrace

Ein eigenständiges E-Mail-Programm mit starker Suche und Wissensengine, in Entwicklung. **Fassung 0.1.0 liest und durchsucht; sie sendet und empfängt noch nicht.** Bis dahin bleibt Thunderbird das Mailprogramm im Alltag.

- Handbuch: [docs/MailTrace-Handbuch.md](docs/MailTrace-Handbuch.md)
- Was fertig, geprüft und offen ist: [docs/STAND.md](docs/STAND.md)
- Aufbau und Datenmodell: [docs/ARCHITEKTUR.md](docs/ARCHITEKTUR.md)
- Prüfbericht mit Messwerten: [docs/PRUEFBERICHT.md](docs/PRUEFBERICHT.md)
- Entscheidungen und Verlauf: [docs/LOGBUCH.md](docs/LOGBUCH.md)

## Starten

**Windows:** ZIP entpacken, `MailTrace starten.bat` doppelklicken. Nichts wird installiert.

**Linux oder aus dem Quelltext** (Python 3.13):

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m mailtrace
```

## Entwickeln

```sh
pip install pytest playwright openpyxl pypdf && playwright install chromium
python -m pytest tests                          # Einlesen, Suche, Server
python tests/browserlauf.py bilder              # Bedienung im Browser
python werkzeuge/messen.py 1000 10000 100000    # Messung
python werkzeuge/woerter.py                     # fehlende Übersetzungen
python werkzeuge/bauteile_holen.py bauteile && python werkzeuge/paket_bauen.py bauteile dist
```

Keine echten Mails, Adressen oder Pfade in dieses Repository.
