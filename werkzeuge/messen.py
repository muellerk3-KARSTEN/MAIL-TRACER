"""Misst Einlesen, Suche und Speicher mit erfundenen Mails.   python werkzeuge/messen.py 1000 10000 100000"""
import os
import platform
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("MAILTRACE_KONFIG", tempfile.mkdtemp())
from mailtrace import abfrage, akte, anzeige, arbeit, beispiel, einlesen, speicher, suche, wissen  # noqa: E402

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
    waehrend, phasen, kind = [], {}, 0
    a = time.perf_counter()
    lauf = arbeit.Fernlauf(b, {"tun": "einlesen", "quellen": [{"pfad": str(t / "q")}]}, suche.vorwaermen)
    while lauf.aktiv():                 # Bedienung während des Einlesens
        phasen.setdefault((lauf.stand["phase"] + " " + (lauf.stand["jetzt"] if lauf.stand["phase"] == "verknuepft" else "")).strip(), time.perf_counter() - a)
        try:
            kind = max(kind, int(next(z for z in open(f"/proc/{lauf.p.pid}/status") if z.startswith("VmHWM")).split()[1]) / 1024)
        except (OSError, StopIteration):
            pass
        s = time.perf_counter()
        suche.suche(b, abfrage.lies(f"{beispiel._WORT[len(waehrend) % 40]} rechnung"))
        waehrend.append((time.perf_counter() - s) * 1000)
        time.sleep(0.4)
    dauer = time.perf_counter() - a
    print(f"\n## {f'{n:,}'.replace(',', '.')} Mails ({quelle:.0f} MB, {b.wert('SELECT count(*) FROM anhang')} Anhänge)")
    print(f"Einlesen {dauer:.1f} s ({n / dauer:.0f} Mails/s), Phasen ab {({k: round(v, 1) for k, v in phasen.items()})}, Bestand {(b.root / 'bestand.db').stat().st_size / 2**20:.0f} MB, Wortschatz {b.wert('SELECT count(*) FROM wort')}, Arbeitsspeicher Fenster {ram():.0f} MB, Einlesen {kind:.0f} MB")
    assert not lauf.fehler, lauf.fehler
    if waehrend:
        print(f"Suche während des Einlesens: Mitte {statistics.median(waehrend):.0f} ms, 95 % unter {sorted(waehrend)[int(len(waehrend) * .95)]:.0f} ms, längste {max(waehrend):.0f} ms ({len(waehrend)} Suchen)")
    print("| Abfrage | Treffer | erste Suche ms | wiederholt ms |\n|---|---|---|---|")
    for q in ABFRAGEN:
        x = abfrage.lies(q)
        s = time.perf_counter()
        r = suche.suche(b, x)
        e = (time.perf_counter() - s) * 1000
        s = time.perf_counter()
        suche.suche(b, x)
        print(f"| `{q or '(alles)'}` | {r['mails']} | {e:.0f} | {(time.perf_counter() - s) * 1000:.0f} |")
    s = time.perf_counter()
    v = akte.vorgaenge(b)
    e = time.perf_counter()
    if v["zeilen"]:
        akte.akte(b, max(v["zeilen"], key=lambda z: z["mails"])["id"])
    f = time.perf_counter()
    akte.entdeckungen(b)
    g = time.perf_counter()
    wissen.verknuepfe(b)
    print(f"{v['gesamt']} Vorgänge, {b.wert('SELECT count(*) FROM aussage')} Aussagen. Liste {(e - s) * 1000:.0f} ms, größte Akte {(f - e) * 1000:.0f} ms, Entdeckungen {(g - f) * 1000:.0f} ms, neu verknüpfen {time.perf_counter() - g:.1f} s")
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
