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
import hashlib
import json
import os
import shutil
import threading
import uuid
import zlib
from pathlib import Path

from sqlcipher3 import dbapi2 as sql

from . import MailFehler, krypto, woerter

FASSUNG = 2

# Was die Wissensengine ableitet, lässt sich jederzeit neu berechnen. Was der Mensch entscheidet oder schreibt,
# steht nur in korrektur und notiz, gebunden an den Abdruck der Mail, und übersteht jede Neuberechnung.
WISSEN = """
CREATE TABLE gesperrt(sha TEXT PRIMARY KEY, zeit TEXT) WITHOUT ROWID;
CREATE TABLE dokument(sha TEXT PRIMARY KEY, worte INTEGER, signatur BLOB) WITHOUT ROWID;
CREATE TABLE beziehung(id INTEGER PRIMARY KEY, a INTEGER NOT NULL, b INTEGER NOT NULL, art TEXT NOT NULL, wert TEXT DEFAULT '', status TEXT NOT NULL, gewicht INTEGER DEFAULT 0, mehr TEXT DEFAULT '{}');
CREATE INDEX beziehung_a ON beziehung(a);
CREATE INDEX beziehung_b ON beziehung(b);
CREATE TABLE aussage(id INTEGER PRIMARY KEY, mail INTEGER NOT NULL, art TEXT NOT NULL, text TEXT NOT NULL, von INTEGER, bis INTEGER, regel TEXT, frist TEXT DEFAULT '', wer TEXT DEFAULT '', status TEXT DEFAULT 'hinweis', stand TEXT DEFAULT '', durch INTEGER DEFAULT 0, grund TEXT DEFAULT '');
CREATE INDEX aussage_mail ON aussage(mail);
CREATE TABLE vorgang(id INTEGER PRIMARY KEY, titel TEXT NOT NULL, worte TEXT DEFAULT '[]', erste TEXT, letzte TEXT, mails INTEGER, offen INTEGER DEFAULT 0, widersprueche INTEGER DEFAULT 0, hand INTEGER DEFAULT 0);
CREATE TABLE vorgang_mail(vorgang INTEGER NOT NULL, mail INTEGER NOT NULL, status TEXT, PRIMARY KEY(vorgang, mail)) WITHOUT ROWID;
CREATE INDEX vorgang_mail_mail ON vorgang_mail(mail);
CREATE TABLE widerspruch(id INTEGER PRIMARY KEY, vorgang INTEGER NOT NULL, a INTEGER NOT NULL, b INTEGER NOT NULL, art TEXT, text_a TEXT, text_b TEXT, thema TEXT DEFAULT '', status TEXT DEFAULT 'hinweis');
CREATE TABLE schlagwort(gespraech INTEGER NOT NULL, stamm TEXT NOT NULL, wort TEXT, gewicht REAL, PRIMARY KEY(gespraech, stamm)) WITHOUT ROWID;
CREATE INDEX schlagwort_stamm ON schlagwort(stamm);
CREATE TABLE korrektur(id INTEGER PRIMARY KEY, art TEXT NOT NULL, a TEXT NOT NULL, b TEXT DEFAULT '', wert TEXT DEFAULT '', zeit TEXT, UNIQUE(art, a, b));
CREATE TABLE notiz(id TEXT PRIMARY KEY, ziel TEXT NOT NULL, text TEXT NOT NULL, zeit TEXT);
"""

SCHEMA = """
CREATE TABLE einstellung(id TEXT PRIMARY KEY, wert TEXT NOT NULL);
CREATE TABLE quelle(id INTEGER PRIMARY KEY, name TEXT NOT NULL, art TEXT NOT NULL, pfad TEXT NOT NULL UNIQUE, angelegt TEXT, zuletzt TEXT DEFAULT '');
CREATE TABLE ordner(id INTEGER PRIMARY KEY, quelle INTEGER NOT NULL, pfad TEXT NOT NULL, rolle TEXT DEFAULT '', UNIQUE(quelle, pfad));
CREATE TABLE datei(id INTEGER PRIMARY KEY, quelle INTEGER NOT NULL, ordner INTEGER NOT NULL, pfad TEXT NOT NULL UNIQUE, art TEXT, groesse INTEGER DEFAULT 0,
  zeit REAL DEFAULT 0, stelle INTEGER DEFAULT 0, lauf TEXT DEFAULT '', fertig INTEGER DEFAULT 0, fehler TEXT DEFAULT '');
CREATE TABLE original(id INTEGER PRIMARY KEY, sha TEXT NOT NULL UNIQUE, groesse INTEGER, daten BLOB NOT NULL);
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
""" + WISSEN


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


def anlegen(root: Path, name: str, passwort: str = "", zweck: str = "", freigabe: str = "") -> "Bestand":
    """zweck: privat, dienstlich oder probe. Dienstliches braucht ein Passwort und einen Vermerk zur betrieblichen Freigabe."""
    root = Path(root)
    if zweck == "dienstlich" and (not passwort or len(freigabe.strip()) < 8):
        raise MailFehler("Für dienstliche Mails braucht es ein Passwort und die Angabe, wer die Verarbeitung wann freigegeben hat.")
    if ist_bestand(root):
        raise MailFehler("In diesem Ordner liegt schon ein Bestand. Bitte öffnen oder einen anderen Ordner wählen.")
    if root.exists() and any(root.iterdir()):
        raise MailFehler("Der Ordner ist nicht leer. Bitte einen leeren oder neuen Ordner wählen.")
    if passwort and len(passwort) < 8:
        raise MailFehler("Das Passwort braucht mindestens 8 Zeichen.")
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError as f:
        raise MailFehler("Der Ordner lässt sich nicht anlegen: {0}.", f.strerror or type(f).__name__) from f
    schluessel = krypto.neuer_schluessel() if passwort else None
    info = {"programm": "mailtrace", "fassung": FASSUNG, "id": uuid.uuid4().hex, "name": name.strip() or "Meine Mails", "angelegt": jetzt(), "zweck": zweck,
            "huelle": krypto.huelle(passwort, schluessel) if schluessel else None}
    # Erst die Datenbank, dann bestand.json: Bricht es dazwischen ab, gilt der Ordner nicht als Bestand.
    db = _verbinde(root / "bestand.db", schluessel)
    db.executescript(SCHEMA + f"PRAGMA user_version={FASSUNG};")
    db.close()
    schreibe_json(root / "bestand.json", info)
    b = Bestand(root, info, schluessel)
    if freigabe.strip():
        b.setze_einstellung("freigabe", {"text": freigabe.strip()[:1000], "zeit": jetzt()})     # im geschützten Teil
    return b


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
    if info["fassung"] < FASSUNG:
        info = _erneuere(root, info, schluessel)
    return Bestand(root, info, schluessel)


def packe(text: str | None):
    """Längere Texte liegen gepackt in der Datenbank. entpacke() versteht beides."""
    return text if not text or len(text) < 300 else zlib.compress(text.encode("utf-8", "surrogatepass"), 6)


def entpacke(wert):
    return zlib.decompress(wert).decode("utf-8", "surrogatepass") if isinstance(wert, bytes) else wert


def _erneuere(root: Path, info: dict, schluessel: bytes | None) -> dict:
    """Bestände der Fassung 1 umbauen. Alles in einem Vorgang: Bricht es ab, bleibt der alte Zustand."""
    pfad = root / "bestand.db"
    db = _verbinde(pfad, schluessel)
    try:
        if db.execute("PRAGMA user_version").fetchone()[0] < 2:
            if shutil.disk_usage(root).free < pfad.stat().st_size * 1.3:
                raise MailFehler("Der Bestand muss für diese Fassung umgebaut werden. Dafür ist auf dem Datenträger zu wenig Platz frei: nötig sind {0} MB.", round(pfad.stat().st_size * 1.3 / 2**20))
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute("CREATE TABLE original2(id INTEGER PRIMARY KEY, sha TEXT NOT NULL UNIQUE, groesse INTEGER, daten BLOB NOT NULL)")
                db.execute("INSERT INTO original2(sha, groesse, daten) SELECT sha, groesse, daten FROM original")
                db.execute("DROP TABLE original")
                db.execute("ALTER TABLE original2 RENAME TO original")
                db.execute("UPDATE inhalt SET eigen=f_packe(eigen), zitat=f_packe(zitat), signatur=f_packe(signatur)")
                db.execute("UPDATE anhang SET text=f_packe(text)")
                for b in filter(str.strip, WISSEN.split(";\n")):
                    db.execute(b)
                db.execute("PRAGMA user_version=2")
                db.execute("COMMIT")
            except BaseException:
                db.execute("ROLLBACK")
                raise
            db.execute("VACUUM")
    finally:
        db.close()
    info = {**info, "fassung": FASSUNG}
    schreibe_json(root / "bestand.json", info)
    return info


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
    for p in ("journal_mode=WAL", "synchronous=NORMAL", "temp_store=MEMORY", "cache_size=-49152", "secure_delete=ON"):
        db.execute("PRAGMA " + p)
    db.create_function("f_norm", 1, woerter.norm, deterministic=True)
    db.create_function("f_stamm", 1, woerter.stamm, deterministic=True)
    db.create_function("f_packe", 1, packe, deterministic=True)
    db.create_function("f_text", 1, entpacke, deterministic=True)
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
        self.hier = threading.local()  # eigene Verbindung und eigener Zwischenspeicher beim Auffrischen im Hintergrund
        self.dritter = None

    # ---------------------------------------- Lesen
    def alle(self, frage: str, *werte) -> list[dict]:
        return [dict(z) for z in self._lies(frage, werte)]

    def zeilen(self, frage: str, *werte) -> list[tuple]:
        """Schneller als alle(), für große Mengen."""
        return [tuple(z) for z in self._lies(frage, werte)]

    def _lies(self, frage, werte):
        # Innerhalb eines Vorgangs muss die schreibende Verbindung lesen, sonst fehlt das eben Geschriebene.
        if self.tiefe and self.schreibsperre._is_owned():
            return self.db.execute(frage, werte).fetchall()
        if db := getattr(self.hier, "db", None):
            return db.execute(frage, werte).fetchall()
        with self.lesesperre:
            return self.leser.execute(frage, werte).fetchall()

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
        """Ergebnis von hole(), bis sich am Bestand etwas ändert. Während des Einlesens gilt der letzte Stand weiter,
        bis auffrischen() im Hintergrund einen neuen fertig hat: So wartet keine Suche auf das Ordnen."""
        if (eigen := getattr(self.hier, "lager", None)) is not None:
            if name not in eigen:
                eigen[name] = hole()
            return eigen[name]
        with self.lagersperre:
            if self.lager.get("stand") != self.stand and not (self.im_lauf and self.lager):
                self.lager = {"stand": self.stand}
            if name not in self.lager:
                self.lager[name] = hole()
            return self.lager[name]

    def auffrischen(self, waerme) -> None:
        """Baut den Zwischenspeicher neben dem laufenden Betrieb neu auf und tauscht ihn am Ende aus."""
        if self.dritter is None:
            self.dritter = _verbinde(self.root / "bestand.db", self.schluessel)
            self.dritter.execute("PRAGMA query_only=ON")
        self.hier.db, self.hier.lager = self.dritter, {"stand": self.stand}
        try:
            waerme(self)
            neu = self.hier.lager
        finally:
            self.hier.db = self.hier.lager = None
        with self.lagersperre:
            self.lager = neu

    def verwirf(self) -> None:
        """Nach dem Löschen: Der alte Stand darf nicht weiter gelten."""
        with self.lagersperre:
            self.stand += 1
            self.lager = {}

    def einstellung(self, name: str, standard=None):
        z = self.wert("SELECT wert FROM einstellung WHERE id=?", name)
        return standard if z is None else json.loads(z)

    def setze_einstellung(self, name: str, wert) -> None:
        self.tue("INSERT INTO einstellung VALUES(?,?) ON CONFLICT(id) DO UPDATE SET wert=excluded.wert", name, json.dumps(wert, ensure_ascii=False), still=True)

    # ---------------------------------------- Originale
    def lege_original_ab(self, sha: str, roh: bytes) -> None:
        self.db.execute("INSERT OR IGNORE INTO original(sha, groesse, daten) VALUES(?,?,?)", (sha, len(roh), zlib.compress(roh, 5)))

    def original(self, sha: str) -> bytes:
        z = self.zeilen("SELECT groesse, daten FROM original WHERE sha=?", sha)
        if not z:
            raise MailFehler("Das Original dieser Nachricht fehlt im Bestand.")
        return zlib.decompress(z[0][1])

    # ---------------------------------------- Texte
    def inhalt(self, mail: int) -> dict:
        return self.eins("SELECT mail, f_text(eigen) eigen, f_text(zitat) zitat, f_text(signatur) signatur, teile FROM inhalt WHERE mail=?", mail) or {"eigen": "", "zitat": "", "signatur": "", "teile": "[]"}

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
        try:
            pruefe_dateien(o, self.schluessel, gruendlich=False)
        except MailFehler:
            raise MailFehler("Die Sicherung ist fehlerhaft. Bitte ein anderes Ziel nehmen.") from None
        return o

    def schliessen(self) -> None:
        with self.schreibsperre, self.lesesperre:
            for v in (self.leser, self.dritter, self.db):
                if v:
                    v.close()
        self.lager = {}


def pruefe_dateien(root: Path, schluessel: bytes | None, gruendlich: bool = True) -> dict:
    """Prüft eine Sicherung: Aufbau der Datenbank und, gründlich, jedes Original gegen seine Prüfsumme."""
    db = _verbinde(root / "bestand.db", schluessel)
    try:
        try:
            if db.execute("PRAGMA integrity_check(1)" if gruendlich else "PRAGMA quick_check(1)").fetchone()[0] != "ok":
                raise MailFehler("Diese Sicherung ist beschädigt. Bitte eine andere nehmen.")
            schlecht = 0
            if gruendlich:
                for sha, daten in db.execute("SELECT sha, daten FROM original"):
                    try:
                        schlecht += hashlib.sha256(zlib.decompress(daten)).hexdigest() != sha
                    except zlib.error:
                        schlecht += 1
                schlecht += db.execute("SELECT count(*) FROM mail WHERE sha NOT IN (SELECT sha FROM original)").fetchone()[0]
            z = db.execute("SELECT count(*), max(gesendet) FROM mail").fetchone()
        except sql.DatabaseError as f:
            raise MailFehler("Diese Sicherung ist beschädigt. Bitte eine andere nehmen.") from f
        if schlecht:
            raise MailFehler("In dieser Sicherung sind {0} Originale beschädigt. Bitte eine andere nehmen.", schlecht)
        return {"mails": z[0], "juengste": z[1] or "", "originale": db.execute("SELECT count(*) FROM original").fetchone()[0]}
    finally:
        db.close()
        for rest in root.glob("bestand.db-*"):
            rest.unlink(missing_ok=True)


def oeffne_schluessel(root: Path, passwort: str | None) -> tuple[dict, bytes | None]:
    info = lies_json(Path(root) / "bestand.json")
    if not info or info.get("programm") != "mailtrace":
        raise MailFehler("In diesem Ordner liegt kein Bestand von MailTrace.")
    if not info.get("huelle"):
        return info, None
    if not passwort:
        raise krypto.FalschesPasswort("Dieser Bestand ist geschützt. Bitte das Passwort eingeben.")
    return info, krypto.oeffne_huelle(passwort, info["huelle"])


def wiederherstellen(sicherung: Path, ziel: Path, passwort: str | None = None) -> dict:
    """Prüft eine Sicherung gründlich und kopiert sie an einen neuen Ort. Die Sicherung selbst bleibt unberührt."""
    sicherung, ziel = Path(sicherung), Path(ziel)
    _, schluessel = oeffne_schluessel(sicherung, passwort)
    if ziel.exists() and any(ziel.iterdir()):
        raise MailFehler("Der Ordner ist nicht leer. Bitte einen leeren oder neuen Ordner wählen.")
    ziel.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(ziel).free < (sicherung / "bestand.db").stat().st_size * 1.05:
        raise MailFehler("Auf dem Ziel ist nicht genug Platz.")
    shutil.copy2(sicherung / "bestand.db", ziel / "bestand.db")
    try:
        aus = pruefe_dateien(ziel, schluessel)
    except MailFehler:
        (ziel / "bestand.db").unlink(missing_ok=True)
        raise
    shutil.copy2(sicherung / "bestand.json", ziel / "bestand.json")
    return aus
