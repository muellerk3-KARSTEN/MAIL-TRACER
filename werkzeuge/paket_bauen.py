"""Baut das Windows- oder Linux-Paket mit eigenem Python. Nichts wird installiert, nichts nachgeladen.

  python werkzeuge/paket_bauen.py <Bauteile> <Ausgabe> [windows|linux]

Bauteile: das Python-Archiv und rad/ mit den Rädern, beides nach requirements.lock oder requirements-linux.lock.
Verfahren aus MEIN-AKTENSCHRANK, werkzeuge/paket_bauen.py, Commit 0fbd678, ohne Texterkennung und Sprache.
"""
import hashlib
import re
import shutil
import sys
import tarfile
import zipfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
UNNOETIG = ("include", "libs", "tcl", "Scripts", "Lib/test", "Lib/idlelib", "Lib/tkinter", "Lib/ensurepip", "Lib/turtledemo", "Lib/site-packages", "DLLs/_tkinter.pyd", "DLLs/tcl86t.dll", "DLLs/tk86t.dll")
UNNOETIG_LINUX = ("include", "share", "lib/pkgconfig", *(f"lib/python3.13/{x}" for x in ("test", "idlelib", "tkinter", "ensurepip", "turtledemo", "site-packages")))


def main(teile: Path, aus: Path, linux: bool = False) -> None:
    version = re.search(r'__version__ = "([^"]+)"', (WURZEL / "mailtrace" / "__init__.py").read_text(encoding="utf-8")).group(1)
    soll = dict(re.findall(r"^(\S+) --hash=sha256:(\w+)$", (WURZEL / ("requirements-linux.lock" if linux else "requirements.lock")).read_text(encoding="utf-8"), re.M))
    da = {f.name: f for f in [*teile.glob("*.tar.gz"), *(teile / "rad").glob("*.whl")]}
    for n, s in soll.items():
        if n not in da:
            sys.exit(f"Es fehlt: {n}")
        if hashlib.sha256(da[n].read_bytes()).hexdigest() != s:
            sys.exit(f"Prüfsumme stimmt nicht: {n}")
    ziel = aus / "MailTrace"
    shutil.rmtree(ziel, ignore_errors=True)
    ziel.mkdir(parents=True)
    with tarfile.open(da[next(n for n in soll if n.endswith(".tar.gz"))]) as t:
        t.extractall(ziel, filter="data")                      # ergibt MailTrace/python
    for u in UNNOETIG_LINUX if linux else UNNOETIG:
        p = ziel / "python" / u
        shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)
    for f in [*ziel.rglob("*.pdb"), *(f for m in ("*tcl*", "*tk*", "thread*") if linux for f in (ziel / "python" / "lib").glob(m))]:   # nur Linux: unter Windows träfe „thread*“ Lib/threading.py
        shutil.rmtree(f) if f.is_dir() else f.unlink(missing_ok=True)
    pakete = ziel / "python" / ("lib/python3.13/site-packages" if linux else "Lib/site-packages")
    pakete.mkdir()
    for n in soll:
        if n.endswith(".whl"):
            with zipfile.ZipFile(da[n]) as z:
                z.extractall(pakete)
    for d in pakete.glob("*.data"):
        for q in (d / "purelib", d / "platlib"):
            if q.is_dir():
                shutil.copytree(q, pakete, dirs_exist_ok=True)
        shutil.rmtree(d)
    liz = ziel / "Lizenzen"
    shutil.copytree(WURZEL / "lizenzen", liz)
    shutil.copy2(ziel / "python" / ("lib/python3.13/LICENSE.txt" if linux else "LICENSE.txt"), liz / "Python.txt")
    for f in pakete.glob("*.dist-info/**/*"):
        if f.is_file() and re.search(r"licen[sc]e|copying|notice", str(f.relative_to(pakete)), re.I):
            paket = next(x for x in f.parts if x.endswith(".dist-info")).split("-")[0]
            shutil.copy2(f, liz / re.sub(r"[^\w.-]", "_", f"{paket}_{f.name}"))
    shutil.copytree(WURZEL / "mailtrace", ziel / "programm" / "mailtrace", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for n in ("mailtrace.sh", "Menüeintrag anlegen.sh", "selbsttest.sh") if linux else ("MailTrace starten.bat", "Selbsttest.bat"):
        shutil.copy2(WURZEL / "werkzeuge" / n, ziel / n)
        if linux:
            (ziel / n).chmod(0o755)
    for h in sorted((WURZEL / "docs").glob("MailTrace-*.html")):
        shutil.copy2(h, ziel / h.name.replace("MailTrace-", ""))
    if linux:
        paket = aus / f"MailTrace-{version}-Linux.tar.gz"
        with tarfile.open(paket, "w:gz", compresslevel=9) as t:
            t.add(ziel, "MailTrace", filter=lambda i: (setattr(i, "uid", 0), setattr(i, "gid", 0), setattr(i, "uname", ""), setattr(i, "gname", ""), i)[-1])
        print(f"{paket.name}: {paket.stat().st_size / 2**20:.0f} MB, SHA-256 {hashlib.sha256(paket.read_bytes()).hexdigest()}")
        return
    paket = aus / f"MailTrace-{version}-Windows.zip"
    paket.unlink(missing_ok=True)
    with zipfile.ZipFile(paket, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(ziel.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(aus))
    print(f"{paket.name}: {paket.stat().st_size / 2**20:.0f} MB, SHA-256 {hashlib.sha256(paket.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3:] == ["linux"])
