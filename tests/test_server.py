"""Zugang zur örtlichen Schnittstelle."""
import http.client
import json
import threading

import pytest
from hilfen import geschichte

from mailtrace import schnittstelle, server


@pytest.fixture(scope="module")
def port():
    server.APP.b = geschichte()
    s = server.Server(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s.server_address[1]
    s.shutdown()


def ruf(port, weg, daten=None, **kopf):
    v = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    k = {"Cookie": f"mailtrace={server.APP.schluessel}", "X-MailTrace": "1", **{a.replace("_", "-"): b for a, b in kopf.items()}}
    k = {a: b for a, b in k.items() if b is not None}
    v.request("POST" if daten is not None else "GET", weg, json.dumps(daten) if daten is not None else None, k)
    a = v.getresponse()
    return a.status, a.read(), dict(a.getheaders())


@pytest.mark.parametrize("kopf", [{"Cookie": None}, {"Cookie": "mailtrace=falsch"}, {"X_MailTrace": None}, {"Origin": "https://boese.example"}, {"Host": "boese.example"}, {"Sec_Fetch_Site": "cross-site"}])
def test_fremde_kommen_nicht_hinein(port, kopf):
    c, d, _ = ruf(port, "/api/suchen", {"text": ""}, **kopf)
    assert c == 403 and b"Berg" not in d
    if kopf != {"X_MailTrace": None}:
        assert ruf(port, "/html/1", **kopf)[0] == 403 and ruf(port, "/anhang/1", **kopf)[0] == 403


def test_mit_schluessel_geht_es(port):
    c, d, h = ruf(port, "/api/suchen", {"text": "ziegel"})
    assert c == 200 and json.loads(d)["mails"] == 4 and "default-src 'none'" in h["Content-Security-Policy"]
    c, _, h = ruf(port, "/html/1")
    assert c == 200 and h["Content-Security-Policy"].endswith("sandbox") and "script-src" not in h["Content-Security-Policy"]
    c, _, h = ruf(port, "/anhang/1")
    assert c == 200 and h["Content-Disposition"].startswith("attachment") and h["Content-Type"] == "application/octet-stream"


def test_keine_dateien_ausserhalb(port):
    for w in ("/ui/../server.py", "/ui/%2e%2e%2fserver.py", "/ui/..%5cserver.py", "/../../etc/passwd", "/ui/"):
        assert ruf(port, w)[0] in (403, 404)


def test_kaputte_anfragen(port):
    for n in schnittstelle.FUNKTIONEN:
        if n in ("schliessen", "beispiel", "anhalten", "auffrischen", "neu_auswerten", "scans_lesen", "wieder_zulassen"):
            continue
        for d in ({}, {"id": "x"}, {"pfad": 5}, {"baum": {"art": "?"}}, {"text": 7}, {"werte": []}):
            c, r, _ = ruf(port, "/api/" + n, d)
            assert c in (200, 400), (n, d, c, r)
    assert ruf(port, "/api/gibtsnicht", {})[0] == 404 and ruf(port, "/api/suchen", [1])[0] == 400


def test_tabelle_ohne_formeln(port):
    b = server.APP.b
    b.tue("UPDATE mail SET betreff='=HYPERLINK(1)' WHERE betreff='Gutachten'")
    d = ruf(port, "/api/ausgabe_csv", {"text": "betreff:gutachten"})[1].decode("utf-8-sig")
    assert ";'=HYPERLINK" in d
