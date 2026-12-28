"""Misst Einlesen, Suche und Speicher mit erfundenen Mails.   python werkzeuge/messen.py 1000 10000 100000"""
import os
import platform
import statistics
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("MAILTRACE_KONFIG", tempfile.mkdtemp())
from mailtrace import abfrage, anzeige, beispiel, einlesen, speicher, suche  # noqa: E402

ABFRAGEN = ["", "vertrag", "*vertrag*", "rechnugn~", '"offene frage"', "rechnung zahlung NICHT entwurf", "vertrag NAHE/5 rechnung", "von:adler datum:2020", "betrag:1000..2000", "typ:pdf anhang:lieferung", "ist:gesendet hat:frage ist:unbeantwortet", "NICHT anhang:lieferung"]


def ram():
    try:
        return int(next(z for z in open("/proc/self/status") if z.startswith("VmHWM")).split()[1]) / 1024
    except OSError:
        return 0


def messe(n):
    t = Path(tempfile.mkdtemp())
    (t / "q").mkdir()
    with open(t / "q" / "INBOX", "wb") as f:
        for m in beispiel.massenmails(n):
            f.write(b"From - Mon Jan 01 00:00:00 2024\n" + m.rstrip(b"\n") + b"\n\n")
    quelle = (t / "q" / "INBOX").stat().st_size / 2**20
    b = speicher.anlegen(t / "b", "Messung", "messen-messen")
    b.setze_einstellung("eigene_adressen", [beispiel.ICH[1]])
    lauf, waehrend, phasen = einlesen.Lauf(b), [], {}
    a = time.perf_counter()
    faden = threading.Thread(target=lauf.quelle, args=(str(t / "q"),))
    faden.start()
    while faden.is_alive():                 # Bedienung während des Einlesens
        phasen.setdefault(lauf.phase, time.perf_counter() - a)
        s = time.perf_counter()
        suche.suche(b, abfrage.lies(f"{beispiel._WORT[len(waehrend) % 40]} rechnung"))
        waehrend.append((time.perf_counter() - s) * 1000)
        time.sleep(0.4)
    dauer = time.perf_counter() - a
    print(f"\n## {f'{n:,}'.replace(',', '.')} Mails ({quelle:.0f} MB, {b.wert('SELECT count(*) FROM anhang')} Anhänge)")
    print(f"Einlesen {dauer:.1f} s ({n / dauer:.0f} Mails/s), Phasen ab {({k: round(v, 1) for k, v in phasen.items()})}, Bestand {(b.root / 'bestand.db').stat().st_size / 2**20:.0f} MB, Wortschatz {b.wert('SELECT count(*) FROM wort')}, höchster Speicherbedarf {ram():.0f} MB")
    if waehrend:
        print(f"Suche während des Einlesens: Mitte {statistics.median(waehrend):.0f} ms, längste {max(waehrend):.0f} ms")
    print("| Abfrage | Treffer | erste Suche ms | wiederholt ms |\n|---|---|---|---|")
    for q in ABFRAGEN:
        x = abfrage.lies(q)
        s = time.perf_counter()
        r = suche.suche(b, x)
        e = (time.perf_counter() - s) * 1000
        s = time.perf_counter()
        suche.suche(b, x)
        print(f"| `{q or '(alles)'}` | {r['mails']} | {e:.0f} | {(time.perf_counter() - s) * 1000:.0f} |")
    zeiten = []
    for z in suche.suche(b, None, anzahl=30)["zeilen"]:
        s = time.perf_counter()
        anzeige.nachricht_fuers_fenster(b, z["id"])
        zeiten.append((time.perf_counter() - s) * 1000)
    s = time.perf_counter()
    einlesen.Lauf(b).quelle(str(t / "q"))
    print(f"Mail öffnen: Mitte {statistics.median(zeiten):.0f} ms, längste {max(zeiten):.0f} ms. Erneut nachsehen ohne Änderung: {time.perf_counter() - s:.1f} s")
    b.schliessen()


if __name__ == "__main__":
    print(f"{platform.platform()}, Python {platform.python_version()}, {os.cpu_count()} Kerne")
    for n in map(int, sys.argv[1:] or ["1000"]):
        messe(n)
