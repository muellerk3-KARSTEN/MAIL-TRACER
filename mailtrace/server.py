"""Das Programm: örtlicher Server nur auf 127.0.0.1 und ein eigenes Fenster davor.

Übernommen aus MEIN-AKTENSCHRANK, aktenkern/server.py, Commit 0fbd678, und für MailTrace gekürzt:
Bindung an 127.0.0.1, Host- und Herkunftsprüfung, Sitzungsschlüssel als Cookie, eigene Kopfzeile für
schreibende Aufrufe, strenge Inhaltsrichtlinie, Fenster über Edge oder Chrome ohne Adresszeile.
"""
from __future__ import annotations

import contextlib
import http.client
import json
import logging
import logging.handlers
import os
import secrets
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

from . import MailFehler, __version__, anzeige, einlesen, krypto, schnittstelle, speicher

log = logging.getLogger("mailtrace")
KENNUNG, WINDOWS = "mailtrace", os.name == "nt"
UI = Path(__file__).resolve().parent / "ui"
MAX_JSON, MAX_DATEI = 4 * 2**20, 400 * 2**20
CSP = "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; font-src 'self'; frame-src 'self'; form-action 'none'; frame-ancestors 'none'; base-uri 'none'"
TYPEN = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".woff2": "font/woff2"}


class App:
    def __init__(self):
        self.schluessel = secrets.token_urlsafe(24)
        self.b: speicher.Bestand | None = None
        self.gesperrt = self.meldung = ""
        self.lauf: einlesen.Lauf | None = None
        self.faden = None
        self.ergebnis = self.lauffehler = None
        self.fehlversuche: list[float] = []
        self.riegel = None
        self.zuletzt = time.monotonic()
        self.wechsel = threading.RLock()

    def bestand(self) -> speicher.Bestand:
        if not self.b:
            raise MailFehler("Es ist kein Bestand geöffnet.")
        return self.b

    def uebernimm(self, b: speicher.Bestand, merken: bool = True) -> None:
        with self.wechsel:
            try:
                riegel = _verriegle(b.root / "offen")
            except OSError:
                b.schliessen()
                raise MailFehler("Dieser Bestand ist gerade schon geöffnet. Bitte das andere Fenster benutzen.") from None
            self.schliesse()
            self.b, self.riegel, self.gesperrt, self.meldung = b, riegel, "", ""
            if merken:
                g = speicher.geraet()
                bekannt = [{"pfad": str(b.root), "name": b.info["name"]}, *(x for x in g.get("bekannt", []) if x["pfad"] != str(b.root))]
                speicher.geraet_aendern(bestand=str(b.root), bekannt=bekannt[:8])

    def oeffne(self, root: Path, passwort: str | None = None) -> None:
        if passwort is not None:
            jetzt = time.monotonic()
            self.fehlversuche = [t for t in self.fehlversuche if jetzt - t < 60]
            if len(self.fehlversuche) >= 8:
                raise MailFehler("Zu viele Versuche. Bitte eine Minute warten.")
        try:
            self.uebernimm(speicher.oeffne(root, passwort))
        except krypto.FalschesPasswort:
            self.gesperrt = str(root)
            if passwort is not None:
                self.fehlversuche.append(time.monotonic())
                raise

    def schliesse(self) -> None:
        with self.wechsel:
            if self.lauf_aktiv():
                self.lauf.abbrechen()
                self.faden.join(60)
            if self.b:
                self.b.schliessen()
            if self.riegel:
                self.riegel.close()
            self.b = self.riegel = self.lauf = self.faden = self.ergebnis = self.lauffehler = None

    # ------------------------------------------------ Einlesen im Hintergrund
    def lauf_aktiv(self) -> bool:
        return bool(self.faden and self.faden.is_alive())

    def starte_lauf(self, arbeit) -> None:
        self.lauf, self.ergebnis, self.lauffehler = einlesen.Lauf(self.bestand()), None, None
        lauf = self.lauf

        def los():
            try:
                self.ergebnis = arbeit(lauf)
            except MailFehler as f:
                self.lauffehler = str(f)
            except Exception as f:
                log.error("Einlesen: %s", type(f).__name__, exc_info=True)
                lauf._buendel_verwerfen(f)
                self.lauffehler = f"Unerwarteter Fehler beim Einlesen ({type(f).__name__}). Bereits Gelesenes ist gesichert."
            finally:
                lauf.b.im_lauf = False
        self.faden = threading.Thread(target=los, daemon=True)
        self.faden.start()

    def laufstand(self) -> dict | None:
        x = self.lauf
        if not x:
            return None
        return {"aktiv": self.lauf_aktiv(), "phase": x.phase, "menge": x.menge, "von": x.von, "jetzt": x.jetzt, "zahl": x.zahl, "haelt": x.halt, "ergebnis": self.ergebnis, "fehler": self.lauffehler}


def _verriegle(pfad: Path):
    """Ein Bestand, ein Programm. Die Sperre gibt das Betriebssystem beim Beenden selbst frei, auch nach einem Absturz."""
    f = open(pfad, "a+b")
    try:
        if WINDOWS:
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        raise
    return f


APP = App()


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = not WINDOWS

    def server_bind(self):
        if WINDOWS:
            import socket
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def handle_error(self, request, client_address):
        log.info("Verbindung abgebrochen")


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version, protocol_version = "MailTrace", "", "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _sende(self, code: int, daten: bytes, typ: str, csp: str = CSP, **kopf) -> None:
        self.send_response(code)
        for n, w in {"Content-Type": typ, "Content-Length": str(len(daten)), "Cache-Control": "no-store", "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff", "Content-Security-Policy": csp,
                     "Cross-Origin-Resource-Policy": "same-origin", "Permissions-Policy": "camera=(), geolocation=(), microphone=()", **{k.replace("_", "-"): v for k, v in kopf.items()}}.items():
            self.send_header(n, w)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(daten)

    def _json(self, code: int, daten) -> None:
        self._sende(code, json.dumps(daten, ensure_ascii=False).encode("utf-8", "replace"), "application/json")

    def _text(self, code, t):
        self._sende(code, t.encode("utf-8"), "text/plain; charset=utf-8")

    def _erlaubt(self) -> bool:
        name = (self.headers.get("Host") or "").rsplit(":", 1)[0].lower()
        herkunft = self.headers.get("Origin")
        if name not in ("127.0.0.1", "localhost") or self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site"):
            return False
        return not herkunft or urlparse(herkunft).netloc == self.headers.get("Host")

    def _angemeldet(self) -> bool:
        kekse = dict(k.strip().split("=", 1) for k in (self.headers.get("Cookie") or "").split(";") if "=" in k)
        return secrets.compare_digest(kekse.get("mailtrace", "").encode(), APP.schluessel.encode())

    def do_GET(self):
        url = urlparse(self.path)
        try:
            if url.path == "/kennung":
                return self._json(200, {"programm": KENNUNG, "version": __version__})
            frage = {k: v[0] for k, v in parse_qs(url.query).items()}
            if not self._erlaubt() and not (url.path == "/" and frage.get("s")):
                return self._text(403, "Nicht erlaubt.")
            if url.path == "/" and frage.get("s") and secrets.compare_digest(frage["s"].encode(), APP.schluessel.encode()):
                return self._sende(303, b"", "text/plain", Location="/", Set_Cookie=f"mailtrace={APP.schluessel}; HttpOnly; SameSite=Strict; Path=/")
            if not self._angemeldet():
                return self._text(403, "Dieses Fenster gehört zu einem früheren Programmstart. Bitte MailTrace neu starten.")
            APP.zuletzt = time.monotonic()
            if url.path == "/":
                return self._sende(200, (UI / "index.html").read_bytes(), TYPEN[".html"])
            teile = url.path.strip("/").split("/")
            if teile[0] == "ui" and len(teile) == 2:
                datei = UI / Path(unquote(teile[1])).name
                if datei.is_file() and datei.suffix in TYPEN:
                    return self._sende(200, datei.read_bytes(), TYPEN[datei.suffix])
            if teile[0] == "html" and len(teile) == 2:
                return self._sende(200, anzeige.html_seite(APP.bestand(), int(teile[1])), TYPEN[".html"], csp=anzeige.HTML_CSP)
            if teile[0] == "anhang" and len(teile) == 2 and (a := anzeige.anhang(APP.bestand(), int(teile[1]))):
                return self._sende(200, a[1], "application/octet-stream", Content_Disposition=f"attachment; filename*=UTF-8''{quote(a[0])}")
            return self._text(404, "Nicht gefunden.")
        except (ConnectionError, BrokenPipeError):
            return None
        except (MailFehler, ValueError) as f:
            return self._text(404, str(f))
        except Exception as f:
            log.error("GET %s: %s", url.path.split("/")[1:2], type(f).__name__, exc_info=True)
            return self._text(500, "Unerwarteter Fehler.")

    do_HEAD = do_GET

    def do_POST(self):
        url = urlparse(self.path)
        name = url.path.removeprefix("/api/").strip("/")
        try:
            laenge = self.headers.get("Content-Length", "")
            if not laenge.isdigit() or int(laenge) > (MAX_DATEI if name == "ablegen" else MAX_JSON):
                self.close_connection = True
                return self._json(413, {"fehler": "Diese Datei ist zu groß zum Hineinziehen. Bitte über „Mails einlesen“ den Ordner wählen."})
            if not self._erlaubt() or not self._angemeldet() or self.headers.get("X-MailTrace") != "1":
                self.close_connection = True
                return self._json(403, {"fehler": "Dieses Fenster gehört zu einem früheren Programmstart. Bitte MailTrace neu starten."})
            rumpf = self.rfile.read(int(laenge))
            APP.zuletzt = time.monotonic()
            if name == "ablegen":
                daten = {**{k: v[0] for k, v in parse_qs(url.query).items()}, "_rumpf": rumpf}
            else:
                daten = json.loads(rumpf or b"{}")
                if not isinstance(daten, dict):
                    raise ValueError
            f = schnittstelle.FUNKTIONEN.get(name)
            if not f:
                return self._json(404, {"fehler": "Diese Funktion gibt es nicht."})
            r = f(APP, daten)
            if isinstance(r, schnittstelle.Datei):
                return self._sende(200, r.daten, r.typ, Content_Disposition=f"attachment; filename*=UTF-8''{quote(r.name)}")
            return self._json(200, r if r is not None else {"ok": True})
        except (ConnectionError, BrokenPipeError):
            return None
        except krypto.FalschesPasswort as f:
            return self._json(400, {"fehler": str(f), "passwort": True})
        except MailFehler as f:
            return self._json(400, {"fehler": str(f), **({"stelle": f.stelle, "laenge": f.laenge} if hasattr(f, "stelle") else {})})
        except (ValueError, KeyError, TypeError, AttributeError) as f:
            log.warning("Ungültige Anfrage %s: %s", name, type(f).__name__, exc_info=True)
            return self._json(400, {"fehler": "Die Eingabe ist unvollständig oder ungültig."})
        except Exception as f:
            log.error("POST %s: %s", name, type(f).__name__, exc_info=True)
            return self._json(500, {"fehler": f"Unerwarteter Fehler ({type(f).__name__}). Einzelheiten stehen im Technikprotokoll."})


# ---------------------------------------------------------------- Start und Ende
def _laeuft(port: int) -> bool:
    try:
        v = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        v.request("GET", "/kennung")
        return json.loads(v.getresponse().read(500)).get("programm") == KENNUNG
    except (OSError, ValueError, http.client.HTTPException, AttributeError):
        return False


def _browser() -> str:
    if WINDOWS:
        for basis in filter(None, (os.environ.get(v) for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"))):
            for teil in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
                if (Path(basis) / teil).is_file():
                    return str(Path(basis) / teil)
        return ""
    return next((p for n in ("microsoft-edge", "google-chrome", "chromium", "chromium-browser") if (p := shutil.which(n))), "")


def oeffne_fenster(adresse: str) -> None:
    if os.environ.get("MAILTRACE_OHNE_FENSTER"):
        return
    if b := _browser():
        profil = speicher.konfig_ordner() / "fenster"
        with contextlib.suppress(OSError):
            subprocess.Popen([b, f"--app={adresse}", f"--user-data-dir={profil}", "--window-size=1500,950", "--no-first-run", "--no-default-browser-check", "--disable-sync", "--disable-background-networking", "--disable-extensions",
                              "--disable-features=Translate,EdgeCollections,msEdgeShoppingAssistant,OptimizationHints"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
    webbrowser.open(adresse)


def _waechter(server) -> None:
    """Beendet das Programm, wenn das Fenster zu ist. Solange eingelesen wird, läuft es weiter."""
    grenze, runde = float(os.environ.get("MAILTRACE_LEERLAUF", "120")), time.monotonic()
    while True:
        time.sleep(5)
        if time.monotonic() - runde > 30:      # der Rechner hat geschlafen
            APP.zuletzt = time.monotonic()
        runde = time.monotonic()
        if grenze and runde - APP.zuletzt > grenze and not APP.lauf_aktiv():
            return server.shutdown()


def starten(argv=()) -> int:
    ordner = speicher.konfig_ordner()
    ordner.mkdir(parents=True, exist_ok=True)
    # Nur Technik, keine Mailinhalte: Fehlerarten und Programmstellen.
    h = logging.handlers.RotatingFileHandler(ordner / "technik.log", maxBytes=500_000, backupCount=1, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(h)
    log.setLevel(logging.WARNING)
    merker = ordner / "laeuft.json"
    alt = speicher.lies_json(merker) or {}
    if alt.get("port") and _laeuft(alt["port"]):
        oeffne_fenster(f"http://127.0.0.1:{alt['port']}/?s={alt['schluessel']}")
        return 0
    try:
        server = Server(("127.0.0.1", int(os.environ.get("MAILTRACE_PORT", "47831"))), Handler)
    except OSError:
        server = Server(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    with os.fdopen(os.open(merker, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump({"port": port, "schluessel": APP.schluessel}, f)
    letzter = speicher.geraet().get("bestand")
    if letzter and speicher.ist_bestand(Path(letzter)):
        try:
            APP.oeffne(Path(letzter))
        except MailFehler as f:
            APP.meldung = str(f)
    adresse = f"http://127.0.0.1:{port}/?s={APP.schluessel}"
    if os.environ.get("MAILTRACE_ZEIGE_ADRESSE"):
        print(adresse, flush=True)
    threading.Thread(target=_waechter, args=(server,), daemon=True).start()
    threading.Timer(0.3, oeffne_fenster, (adresse,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        with contextlib.suppress(Exception):
            APP.schliesse()
        with contextlib.suppress(OSError):
            merker.unlink()
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(starten())
