# MailTrace

Ein eigenständiges E-Mail-Programm mit starker Suche und Wissensengine, in Entwicklung. **Fassung 0.2.0 liest ein, durchsucht und stellt Vorgänge zusammen; sie sendet und empfängt noch nicht.** Bis dahin bleibt Thunderbird das Mailprogramm im Alltag.

- Handbuch: [Deutsch](docs/MailTrace-Handbuch.md), [English](docs/MailTrace-Manual-EN.md), [Español](docs/MailTrace-Manual-ES.md)
- Verbindliche Vorgabe: [docs/MASTERANWEISUNG_V3.md](docs/MASTERANWEISUNG_V3.md)
- Was fertig, geprüft und offen ist: [docs/STAND.md](docs/STAND.md)
- Aufbau und Datenmodell: [docs/ARCHITEKTUR.md](docs/ARCHITEKTUR.md)
- Prüfbericht mit Messwerten: [docs/PRUEFBERICHT.md](docs/PRUEFBERICHT.md)
- Güte der Erkennung: [docs/ERKENNUNGSGUETE.md](docs/ERKENNUNGSGUETE.md)
- Marktvergleich: [docs/MARKTVERGLEICH.md](docs/MARKTVERGLEICH.md), Lizenzen: [docs/LIZENZEN.md](docs/LIZENZEN.md)
- Entscheidungen und Verlauf: [docs/LOGBUCH.md](docs/LOGBUCH.md)

## Starten

**Windows:** ZIP entpacken, `MailTrace starten.bat` doppelklicken. Nichts wird installiert.

**Linux** (64 Bit, glibc ab 2.28): `tar.gz` entpacken, `mailtrace.sh` starten.

**Aus dem Quelltext** (Python 3.13):

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m mailtrace
```

## Entwickeln

```sh
pip install pytest playwright openpyxl pypdf && playwright install chromium
python -m pytest tests                          # Einlesen, Suche, Wissensengine, Server
python tests/referenz/bestand.py                # Güte der Erkennung
python tests/browserlauf.py bilder              # Bedienung im Browser
python werkzeuge/messen.py 1000 10000 100000    # Messung
python werkzeuge/woerter.py                     # fehlende Übersetzungen
python werkzeuge/handbuch_bauen.py              # Handbücher und Unterlagen (braucht markdown)
python werkzeuge/bauteile_holen.py bauteile windows && python werkzeuge/paket_bauen.py bauteile dist windows
python werkzeuge/bauteile_holen.py teile-l linux && python werkzeuge/paket_bauen.py teile-l dist-l linux
```

Keine echten Mails, Adressen oder Pfade in dieses Repository.
