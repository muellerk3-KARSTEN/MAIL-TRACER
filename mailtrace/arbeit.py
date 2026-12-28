"""Lange Arbeiten in einem eigenen Prozess: einlesen, entfernen, neu aufbauen, auswerten.

Der Hauptprozess bleibt dadurch frei für die Suche. Der Auftrag kommt samt Schlüssel über die Standardeingabe
(nie über die Befehlszeile, die andere Programme sehen könnten), der Fortschritt geht zeilenweise zurück.
Schließt sich die Standardeingabe, hält der Hilfsprozess nach dem laufenden Bündel an.
"""
from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import MailFehler, satz
from .speicher import Bestand, lies_json

log = logging.getLogger("mailtrace")


def erledige(lauf, auftrag: dict) -> dict:
    """Führt einen Auftrag aus. Auch ohne eigenen Prozess benutzbar, etwa in Tests."""
    from . import einlesen
    b, tun = lauf.b, auftrag["tun"]
    if tun == "einlesen":
        for q in auftrag["quellen"]:
            if not lauf.halt:
                lauf.quelle(q["pfad"], q.get("name", ""), abschliessen=False)
        return lauf.abschluss()
    if tun == "auffrischen":
        fehlt = []
        for name, pfad in b.zeilen("SELECT name, pfad FROM quelle WHERE art='ordner' ORDER BY id"):
            if not Path(pfad).exists():
                fehlt.append(name)
            elif not lauf.halt:
                lauf.quelle(pfad, name, abschliessen=False)
        return {**lauf.abschluss(), "nicht_erreichbar": fehlt}
    if tun == "entfernen":
        return einlesen.entferne(lauf, auftrag.get("quelle"), auftrag.get("mails"))
    if tun == "neuaufbau":
        return einlesen.baue_neu(lauf)
    if tun == "scans":
        with b.vorgang() as db:
            db.execute("UPDATE anhang SET zustand='offen' WHERE " + einlesen.SCANS)
            db.execute("DELETE FROM dokument WHERE sha IN (SELECT sha FROM anhang WHERE zustand='offen')")
        lauf.ocr = True
        return lauf.abschluss()
    if tun == "verknuepfen":
        from . import wissen
        lauf.phase = "verknuepft"
        wissen.verknuepfe(b)
        return {**lauf.zahl, "abgebrochen": False}
    if tun == "auswerten":
        return lauf.abschluss()
    raise ValueError(tun)


def hilfsprozess() -> int:
    from .einlesen import Lauf
    a = json.loads(sys.stdin.readline())
    aus, sperre = os.fdopen(os.dup(1), "w", encoding="utf-8"), threading.Lock()
    os.dup2(2, 1)
    b = Bestand(Path(a["root"]), lies_json(Path(a["root"]) / "bestand.json"), bytes.fromhex(a["schluessel"]) if a["schluessel"] else None)
    lauf, fertig = Lauf(b), threading.Event()

    def sende(d):
        with sperre:
            aus.write(json.dumps(d) + "\n")
            aus.flush()

    def horche():
        while (z := sys.stdin.readline()) and z.strip() != "halt":
            pass
        lauf.abbrechen()

    def melde():
        while not fertig.wait(0.3):
            sende(lauf.zustand())
    threading.Thread(target=horche, daemon=True).start()
    m = threading.Thread(target=melde, daemon=True)
    m.start()
    try:
        ende = {"ergebnis": erledige(lauf, a["auftrag"])}
    except MailFehler as f:
        ende = {"fehler": f.satz}
    except Exception as f:
        lauf._buendel_verwerfen(f)
        import traceback
        # Nur Art und Programmstelle, keine Inhalte
        stelle = traceback.extract_tb(f.__traceback__)[-1]
        ende = {"fehler": satz("Unerwarteter Fehler ({0}). Bereits Gelesenes ist gesichert.", type(f).__name__), "technik": f"{type(f).__name__} {Path(stelle.filename).name}:{stelle.lineno}"}
    fertig.set()
    m.join()
    sende({**lauf.zustand(), **ende})
    b.schliessen()
    aus.flush()
    os._exit(0)       # der horchende Faden wartet sonst auf die Standardeingabe


class Fernlauf:
    """Gegenstück im Hauptprozess, mit denselben Angaben wie ein Lauf."""

    def __init__(self, b: Bestand, auftrag: dict, waerme=None):
        self.b, self.halt, self.auftrag, self.waerme = b, False, auftrag, waerme
        self.stand = {"phase": "sucht", "menge": 0, "von": 0, "jetzt": "", "zahl": {}}
        self.ergebnis = self.fehler = None
        b.im_lauf = True
        self.p = subprocess.Popen([sys.executable, "-m", "mailtrace", "arbeiten"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                                  cwd=str(Path(__file__).resolve().parent.parent), **({"creationflags": 0x08000000 | 0x00004000} if os.name == "nt" else {}))     # ohne Fenster, etwas geringerer Vorrang
        self.p.stdin.write(json.dumps({"root": str(b.root), "schluessel": b.schluessel.hex() if b.schluessel else "", "auftrag": auftrag}) + "\n")
        self.p.stdin.flush()
        self.faden = threading.Thread(target=self._folge, daemon=True)
        self.faden.start()
        self.frisch = threading.Thread(target=self._halte_frisch, daemon=True)
        self.frisch.start()

    def aktiv(self) -> bool:
        return self.faden.is_alive()

    def abbrechen(self) -> None:
        self.halt = True
        try:
            self.p.stdin.write("halt\n")
            self.p.stdin.flush()
        except (OSError, ValueError):
            pass

    def _folge(self) -> None:
        grundstand, letzte = self.b.stand, {}
        try:
            for z in self.p.stdout:
                letzte = json.loads(z)
                self.stand = {k: letzte[k] for k in ("phase", "menge", "von", "jetzt", "zahl")}
                if grundstand + letzte["stand"] > self.b.stand:
                    self.b.stand = grundstand + letzte["stand"]
        except (OSError, ValueError):
            pass
        self.p.wait()
        if letzte.get("technik"):
            log.error("Hilfsprozess: %s", letzte["technik"])
        self.fehler = letzte.get("fehler") or (None if "ergebnis" in letzte else "Der Vorgang ist unerwartet abgebrochen. Bereits Gelesenes ist gesichert, bitte noch einmal starten.")
        self.frisch.join()
        self.b.im_lauf = False
        self.b.verwirf()
        self.ergebnis = letzte.get("ergebnis")
        for s in (self.p.stdin, self.p.stdout):
            try:
                s.close()
            except OSError:
                pass

    def _halte_frisch(self) -> None:
        """Erneuert die Grundlagen der Suche im Hintergrund, mit Pausen nach ihrem eigenen Aufwand."""
        dauer = 0.0
        while self.p.poll() is None:
            time.sleep(max(1.5, 6 * dauer))
            if self.b.lager.get("stand") == self.b.stand or self.p.poll() is not None:
                continue
            a = time.monotonic()
            try:
                self.b.auffrischen(self.waerme or (lambda b: None))
            except Exception as f:
                log.warning("Auffrischen: %s", type(f).__name__)
            dauer = time.monotonic() - a
