"""Der Bestand: eine Datenbankdatei mit allem, auch den unveränderten Originalen.

  bestand.json   Fassung, Kennung, Name und Hülle des Schlüssels (nie der Schlüssel selbst)
  bestand.db     SQLite; mit Passwort vollständig mit SQLCipher verschlüsselt, samt Suchverzeichnis

Getrennte Bestände (privat, beruflich) sind getrennte Ordner mit eigenem Schlüssel. Es gibt keine
Funktion, die zwei Bestände gemeinsam öffnet.

Muster aus MEIN-AKTENSCHRANK, aktenkern/speicher.py, Commit 0fbd678 (Vorgang, Sperre, Zwischenspeicher am
Bestand). Anders: Originale liegen in der Datenbank, weil 100.000 Einzeldateien Sicherung und Umzug lähmen.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import json
import os
import shutil
import threading
import time
import uuid
import zlib
from pathlib import Path

from sqlcipher3 import dbapi2 as sql

from . import MailFehler, krypto, woerter

FASSUNG = 1

SCHEMA = """
CREATE TABLE einstellung(id TEXT PRIMARY KEY, wert TEXT NOT NULL);
CREATE TABLE quelle(id INTEGER PRIMARY KEY, name TEXT NOT NULL, art TEXT NOT NULL, pfad TEXT NOT NULL UNIQUE, angelegt TEXT, zuletzt TEXT DEFAULT '');
CREATE TABLE ordner(id INTEGER PRIMARY KEY, quelle INTEGER NOT NULL, pfad TEXT NOT NULL, rolle TEXT DEFAULT '', UNIQUE(quelle, pfad));
CREATE TABLE datei(id INTEGER PRIMARY KEY, quelle INTEGER NOT NULL, ordner INTEGER NOT NULL, pfad TEXT NOT NULL UNIQUE, art TEXT, groesse INTEGER DEFAULT 0,
  zeit REAL DEFAULT 0, stelle INTEGER DEFAULT 0, lauf TEXT DEFAULT '', fertig INTEGER DEFAULT 0, fehler TEXT DEFAULT '');
CREATE TABLE original(sha TEXT PRIMARY KEY, groesse INTEGER, daten BLOB NOT NULL) WITHOUT ROWID;
CREATE TABLE mail(id INTEGER PRIMARY KEY, abdruck TEXT NOT NULL UNIQUE, sha TEXT NOT NULL, mid TEXT DEFAULT '', antwort_auf TEXT DEFAULT '', bezuege TEXT DEFAULT '[]',
  betreff TEXT DEFAULT '', thema TEXT DEFAULT '', von_name TEXT DEFAULT '', von TEXT DEFAULT '', domain TEXT DEFAULT '', gesendet TEXT DEFAULT '', zone TEXT DEFAULT '',
  empfangen TEXT DEFAULT '', groesse INTEGER, richtung TEXT DEFAULT '', gelesen INTEGER, markiert INTEGER, liste INTEGER DEFAULT 0, frage INTEGER DEFAULT 0, beantwortet INTEGER DEFAULT 0,
  anhaenge INTEGER DEFAULT 0, offen INTEGER DEFAULT 0, gespraech INTEGER DEFAULT 0, vorschau TEXT DEFAULT '', maengel TEXT DEFAULT '[]', importiert TEXT);
CREATE INDEX mail_mid ON mail(mid);
CREATE INDEX mail_sha ON mail(sha);
CREATE INDEX mail_gespraech ON mail(gespraech);
CREATE TABLE inhalt(mail INTEGER PRIMARY KEY, eigen TEXT, zitat TEXT, signatur TEXT, teile TEXT);
CREATE TABLE adresse(mail INTEGER NOT NULL, rolle TEXT NOT NULL, name TEXT, adresse TEXT, domain TEXT);
CREATE INDEX adresse_mail ON adresse(mail);
CREATE INDEX adresse_adr ON adresse(adresse);
CREATE TABLE fundort(id INTEGER PRIMARY KEY, mail INTEGER NOT NULL, ordner INTEGER NOT NULL, datei INTEGER NOT NULL, stelle INTEGER, sha TEXT, zusatz TEXT DEFAULT '', labels TEXT DEFAULT '[]', gelesen INTEGER, markiert INTEGER, lauf TEXT);
CREATE INDEX fundort_mail ON fundort(mail);
CREATE INDEX fundort_datei ON fundort(datei);
CREATE INDEX fundort_sha ON fundort(sha);
CREATE INDEX fundort_ordner ON fundort(ordner);
CREATE TABLE anhang(id INTEGER PRIMARY KEY, mail INTEGER NOT NULL, nr INTEGER, name TEXT, typ TEXT, endung TEXT, groesse INTEGER, sha TEXT, eingebettet INTEGER DEFAULT 0,
  zustand TEXT DEFAULT 'offen', hinweis TEXT DEFAULT '', text TEXT DEFAULT '');
CREATE INDEX anhang_mail ON anhang(mail);
CREATE INDEX anhang_sha ON anhang(sha);
CREATE TABLE fund(id INTEGER PRIMARY KEY, mail INTEGER NOT NULL, art TEXT NOT NULL, wert TEXT NOT NULL, norm TEXT NOT NULL, zahl INTEGER, waehrung TEXT DEFAULT '', feld TEXT, anhang INTEGER DEFAULT 0,
  von INTEGER, bis INTEGER, methode TEXT, sicher INTEGER DEFAULT 1);
CREATE INDEX fund_mail ON fund(mail);
CREATE INDEX fund_norm ON fund(art, norm);
CREATE INDEX fund_zahl ON fund(art, zahl);
CREATE TABLE fehlend(mid TEXT PRIMARY KEY, gespraech INTEGER);
CREATE TABLE suche(id TEXT PRIMARY KEY, name TEXT, abfrage TEXT NOT NULL, art TEXT NOT NULL, zeit TEXT, anzahl INTEGER DEFAULT 0);
CREATE TABLE problem(id INTEGER PRIMARY KEY, zeit TEXT, datei TEXT, stelle INTEGER, art TEXT, text TEXT);
CREATE VIRTUAL TABLE volltext USING fts5(betreff, eigen, zitat, signatur, personen, dateiname, anhang, content='', contentless_delete=1, tokenize="unicode61 remove_diacritics 0");
CREATE VIRTUAL TABLE wortschatz USING fts5vocab(volltext, 'row');
CREATE TABLE wort(wort TEXT PRIMARY KEY, norm TEXT, stamm TEXT) WITHOUT ROWID;
CREATE INDEX wort_norm ON wort(norm);
CREATE INDEX wort_stamm ON wort(stamm);
"""


def jetzt() -> str:
    return dt.datetime.now().replace(microsecond=0).isoformat()


def konfig_ordner() -> Path:
    if eigen := os.environ.get("MAILTRACE_KONFIG"):
        return Path(eigen)
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "MailTrace"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "mailtrace"


def schreibe_json(pfad: Path, daten) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    neu = pfad.with_name(pfad.name + ".neu")
    with open(neu, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(neu, pfad)


def lies_json(pfad: Path, standard=None):
    try:
        return json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return standard


def geraet() -> dict:
    return lies_json(konfig_ordner() / "geraet.json", {}) or {}


def geraet_aendern(**werte) -> dict:
    g = {**geraet(), **werte}
    schreibe_json(konfig_ordner() / "geraet.json", g)
    return g


def ist_bestand(root: Path) -> bool:
    return (Path(root) / "bestand.json").is_file()


def anlegen(root: Path, name: str, passwort: str = "") -> "Bestand":
    root = Path(root)
    if ist_bestand(root):
        raise MailFehler("In diesem Ordner liegt schon ein Bestand. Bitte öffnen oder einen anderen Ordner wählen.")
    if root.exists() and any(root.iterdir()):
        raise MailFehler("Der Ordner ist nicht leer. Bitte einen leeren oder neuen Ordner wählen.")
    if passwort and len(passwort) < 8:
        raise MailFehler("Das Passwort braucht mindestens 8 Zeichen.")
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError as f:
        raise MailFehler(f"Der Ordner lässt sich nicht anlegen: {f.strerror or type(f).__name__}.") from f
    schluessel = krypto.neuer_schluessel() if passwort else None
    info = {"programm": "mailtrace", "fassung": FASSUNG, "id": uuid.uuid4().hex, "name": name.strip() or "Meine Mails", "angelegt": jetzt(),
            "huelle": krypto.huelle(passwort, schluessel) if schluessel else None}
    # Erst die Datenbank, dann bestand.json: Bricht es dazwischen ab, gilt der Ordner nicht als Bestand.
    db = _verbinde(root / "bestand.db", schluessel)
    db.executescript(SCHEMA)
    db.close()
    schreibe_json(root / "bestand.json", info)
    return Bestand(root, info, schluessel)


def oeffne(root: Path, passwort: str | None = None) -> "Bestand":
    root = Path(root)
    info = lies_json(root / "bestand.json")
    if not info or info.get("programm") != "mailtrace":
        raise MailFehler("In diesem Ordner liegt kein Bestand von MailTrace.")
    if info["fassung"] > FASSUNG:
        raise MailFehler("Dieser Bestand stammt aus einer neueren Fassung von MailTrace. Bitte das Programm aktualisieren.")
    schluessel = None
    if info.get("huelle"):
        if not passwort:
            raise krypto.FalschesPasswort("Dieser Bestand ist geschützt. Bitte das Passwort eingeben.")
        schluessel = krypto.oeffne_huelle(passwort, info["huelle"])
    return Bestand(root, info, schluessel)


def _verbinde(pfad: Path, schluessel: bytes | None):
    db = sql.connect(str(pfad), check_same_thread=False, isolation_level=None, timeout=30)
    db.row_factory = sql.Row
    try:
        if schluessel:
            db.execute(f"PRAGMA key = \"x'{krypto.ableiten(schluessel, 'datenbank').hex()}'\"")
        db.execute("SELECT count(*) FROM sqlite_master").fetchone()
    except sql.DatabaseError as f:
        db.close()
        raise MailFehler("Der Bestand lässt sich nicht öffnen: Die Datenbank ist beschädigt. Bitte eine Sicherung verwenden.") from f
    for p in ("journal_mode=WAL", "synchronous=NORMAL", "temp_store=MEMORY", "cache_size=-65536", "secure_delete=ON"):
        db.execute("PRAGMA " + p)
    db.create_function("f_norm", 1, woerter.norm, deterministic=True)
    db.create_function("f_stamm", 1, woerter.stamm, deterministic=True)
    return db


class Bestand:
    """Zwei Verbindungen: eine schreibt (Import), eine liest (Oberfläche). So blockiert der Import das Lesen nicht."""

    def __init__(self, root: Path, info: dict, schluessel: bytes | None):
        self.root, self.info, self.schluessel = Path(root), info, schluessel
        self.schreibsperre, self.lesesperre, self.lagersperre = threading.RLock(), threading.RLock(), threading.RLock()
        self.db = _verbinde(self.root / "bestand.db", schluessel)
        self.leser = _verbinde(self.root / "bestand.db", schluessel)
        self.leser.execute("PRAGMA query_only=ON")
        self.tiefe, self.stand, self.lager = 0, 0, {}
        self.im_lauf = False          # während des Einlesens dürfen Suchergebnisse kurz veralten

    # ---------------------------------------- Lesen
    def alle(self, frage: str, *werte) -> list[dict]:
        with self.lesesperre:
            return [dict(z) for z in self._lies(frage, werte)]

    def zeilen(self, frage: str, *werte) -> list[tuple]:
        """Schneller als alle(), für große Mengen."""
        with self.lesesperre:
            return [tuple(z) for z in self._lies(frage, werte)]

    def _lies(self, frage, werte):
        # Innerhalb eines Vorgangs muss die schreibende Verbindung lesen, sonst fehlt das eben Geschriebene.
        eigen = self.tiefe and self.schreibsperre._is_owned()
        return (self.db if eigen else self.leser).execute(frage, werte).fetchall()

    def eins(self, frage: str, *werte) -> dict | None:
        z = self.alle(frage, *werte)
        return z[0] if z else None

    def wert(self, frage: str, *werte):
        z = self.zeilen(frage, *werte)
        return z[0][0] if z else None

    # ---------------------------------------- Schreiben
    @contextlib.contextmanager
    def vorgang(self, still: bool = False):
        """Alles oder nichts. Verschachtelt gehört es zum äußeren Vorgang. still: ändert nichts, wovon Suchergebnisse abhängen."""
        with self.schreibsperre:
            self.tiefe += 1
            if self.tiefe == 1:
                self.db.execute("BEGIN IMMEDIATE")
            try:
                yield self.db
            except BaseException:
                self.tiefe -= 1
                if self.tiefe == 0:
                    self.db.execute("ROLLBACK")
                raise
            self.tiefe -= 1
            if self.tiefe == 0:
                self.db.execute("COMMIT")
                self.stand += not still

    def tue(self, frage: str, *werte, still: bool = False) -> int:
        with self.vorgang(still) as db:
            return db.execute(frage, werte).lastrowid

    def gemerkt(self, name, hole):
        """Ergebnis von hole(), bis sich am Bestand etwas ändert; während des Einlesens höchstens einige Sekunden alt."""
        with self.lagersperre:
            veraltet = self.lager.get("stand") != self.stand
            # Beim Einlesen ändert sich der Bestand alle zwei Sekunden. Ihn jedes Mal neu zu ordnen, würde die Suche lähmen.
            if veraltet and not (self.im_lauf and time.monotonic() - self.lager.get("zeit", -1e9) < max(8, 12 * self.lager.get("dauer", 0))):
                self.lager = {"stand": self.stand, "zeit": time.monotonic(), "dauer": 0}
            if name not in self.lager:
                a = time.monotonic()
                self.lager[name] = hole()
                self.lager["dauer"] = max(self.lager.get("dauer", 0), time.monotonic() - a)
            return self.lager[name]

    def einstellung(self, name: str, standard=None):
        z = self.wert("SELECT wert FROM einstellung WHERE id=?", name)
        return standard if z is None else json.loads(z)

    def setze_einstellung(self, name: str, wert) -> None:
        self.tue("INSERT INTO einstellung VALUES(?,?) ON CONFLICT(id) DO UPDATE SET wert=excluded.wert", name, json.dumps(wert, ensure_ascii=False), still=True)

    # ---------------------------------------- Originale
    def lege_original_ab(self, sha: str, roh: bytes) -> None:
        self.db.execute("INSERT OR IGNORE INTO original VALUES(?,?,?)", (sha, len(roh), zlib.compress(roh, 5)))

    def original(self, sha: str) -> bytes:
        z = self.zeilen("SELECT groesse, daten FROM original WHERE sha=?", sha)
        if not z:
            raise MailFehler("Das Original dieser Nachricht fehlt im Bestand.")
        return zlib.decompress(z[0][1])

    # ---------------------------------------- Sicherung und Ende
    def sichere(self, ziel: Path) -> Path:
        """Kopie des Bestands in einen neuen Unterordner. Verschlüsseltes bleibt verschlüsselt."""
        ziel = Path(ziel)
        if not ziel.is_dir():
            raise MailFehler("Den Zielordner gibt es nicht.")
        if ziel.resolve().is_relative_to(self.root.resolve()):
            raise MailFehler("Die Sicherung muss außerhalb des Bestands liegen.")
        o = ziel / f"MailTrace-Sicherung_{dt.datetime.now():%Y-%m-%d_%H%M%S}"
        with self.schreibsperre, self.lesesperre:
            if self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0]:
                raise MailFehler("Der Bestand ist gerade beschäftigt. Bitte gleich noch einmal versuchen.")
            if shutil.disk_usage(ziel).free < (self.root / "bestand.db").stat().st_size * 1.05:
                raise MailFehler("Auf dem Ziel ist nicht genug Platz.")
            o.mkdir()
            shutil.copy2(self.root / "bestand.db", o / "bestand.db")
        shutil.copy2(self.root / "bestand.json", o / "bestand.json")   # zuletzt: erst damit gilt der Ordner als Bestand
        probe = _verbinde(o / "bestand.db", self.schluessel)
        try:
            if probe.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise MailFehler("Die Sicherung ist fehlerhaft. Bitte ein anderes Ziel nehmen.")
        finally:
            probe.close()
        for rest in o.glob("bestand.db-*"):
            rest.unlink(missing_ok=True)
        return o

    def schliessen(self) -> None:
        with self.schreibsperre, self.lesesperre:
            self.leser.close()
            self.db.close()
        self.lager.clear()
