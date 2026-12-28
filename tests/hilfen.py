import datetime as dt
import os
import tempfile
from pathlib import Path

os.environ.setdefault("MAILTRACE_KONFIG", tempfile.mkdtemp())

from mailtrace import abfrage, beispiel, einlesen, speicher, suche  # noqa: E402

UTC = dt.timezone.utc


def mail(betreff="Betreff", text="Text", mid="", von=("Vera Voss", "vera@absender.example"), an=(beispiel.ICH,), wann=dt.datetime(2024, 5, 6, 10, tzinfo=UTC), **k):
    mail.nr = getattr(mail, "nr", 0) + 1
    return beispiel.mail(von, list(an), betreff, text, wann, mid or f"t{mail.nr}@probe.example", **k)


def bestand(mails=None, passwort="", ordner="INBOX", eigene=True):
    t = Path(tempfile.mkdtemp())
    b = speicher.anlegen(t / "b", "Probe", passwort)
    if eigene:
        b.setze_einstellung("eigene_adressen", [beispiel.ICH[1], beispiel.ICH2[1]])
    b.probe_ordner = t / "q"
    b.probe_ordner.mkdir()
    if mails is not None:
        (b.probe_ordner / ordner).write_bytes(beispiel.als_mbox(mails))
        lies_ein(b)
    return b


def lies_ein(b, pfad=None):
    return einlesen.Lauf(b).quelle(str(pfad or b.probe_ordner))


def finde(b, text, **k):
    r = suche.suche(b, abfrage.lies(text), anzahl=200, **k)
    return sorted(z["betreff"] for z in r["zeilen"])


def geschichte():
    t = Path(tempfile.mkdtemp())
    w = beispiel.thunderbird(t)
    b = bestand()
    for n, k in (("Privat", "post.example"), ("Büro", "werkraum.example")):
        einlesen.Lauf(b).quelle(str(w / k), n)
    return b
