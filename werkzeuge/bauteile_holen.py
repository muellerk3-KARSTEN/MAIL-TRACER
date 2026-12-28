"""Holt die Bauteile des Windows-Pakets nach requirements.lock.   python werkzeuge/bauteile_holen.py <Ordner>"""
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
ziel = Path(sys.argv[1])
(ziel / "rad").mkdir(parents=True, exist_ok=True)
namen = re.findall(r"^(\S+) --hash", (WURZEL / "requirements.lock").read_text(encoding="utf-8"), re.M)
py = next(n for n in namen if n.endswith(".tar.gz"))
tag = re.search(r"\+(\d{8})-", py).group(1)
if not (ziel / py).exists():
    urllib.request.urlretrieve(f"https://github.com/astral-sh/python-build-standalone/releases/download/{tag}/{urllib.parse.quote(py)}", ziel / py)
for n in namen:
    if n.endswith(".whl") and not (ziel / "rad" / n).exists():
        paket, fassung = n.split("-")[:2]
        subprocess.run([sys.executable, "-m", "pip", "download", "-q", "--no-deps", "--only-binary=:all:", "--platform", "win_amd64", "--python-version", "3.13", "-d", str(ziel / "rad"), f"{paket}=={fassung}"], check=True)
