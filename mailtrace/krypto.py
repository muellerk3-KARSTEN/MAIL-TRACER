"""Verschlüsselung an einer Stelle: AES-256-GCM, Passwortableitung mit scrypt.

Aufbau: Ein zufälliger Hauptschlüssel verschlüsselt den Bestand. Das Passwort
verschlüsselt nur diesen Hauptschlüssel („Hülle“). Ein neues Passwort braucht deshalb nur eine
neue Hülle. Ohne Passwort kommt niemand an die Daten, auch wir nicht.

Herkunft: MEIN-AKTENSCHRANK, aktenkern/krypto.py, Commit 0fbd678. Übernommen: Schlüssel, Hülle, Ableitung.
"""
from __future__ import annotations

import base64
import os
import unicodedata

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from . import MailFehler

N, R, P = 2**16, 8, 1          # 64 MB Arbeitsspeicher je Versuch


class FalschesPasswort(MailFehler):
    pass


def b64(b: bytes) -> str:
    return base64.b64encode(b).decode("ascii")


def ub64(s: str) -> bytes:
    return base64.b64decode(s)


def neuer_schluessel() -> bytes:
    return os.urandom(32)


def _aus_passwort(passwort: str, salz: bytes, n: int, r: int, p: int) -> bytes:
    if n > 2**20 or r > 32 or p > 16:  # fremde Datei darf den Rechner nicht lahmlegen
        raise MailFehler("Die Angaben zur Verschlüsselung in dieser Datei sind ungültig.")
    return Scrypt(salt=salz, length=32, n=n, r=r, p=p).derive(unicodedata.normalize("NFC", passwort).encode("utf-8"))


def huelle(passwort: str, schluessel: bytes) -> dict:
    salz, nonce = os.urandom(16), os.urandom(12)
    ct = AESGCM(_aus_passwort(passwort, salz, N, R, P)).encrypt(nonce, schluessel, b"huelle")
    return {"verfahren": "scrypt+aes-256-gcm", "n": N, "r": R, "p": P, "salz": b64(salz), "nonce": b64(nonce), "schluessel": b64(ct)}


def oeffne_huelle(passwort: str, h: dict) -> bytes:
    try:
        return AESGCM(_aus_passwort(passwort, ub64(h["salz"]), int(h["n"]), int(h["r"]), int(h["p"]))).decrypt(
            ub64(h["nonce"]), ub64(h["schluessel"]), b"huelle")
    except InvalidTag:
        raise FalschesPasswort("Das Passwort stimmt nicht.") from None
    except (KeyError, ValueError, TypeError) as fehler:
        raise MailFehler("Die Angaben zur Verschlüsselung sind beschädigt.") from fehler


def ableiten(schluessel: bytes, zweck: str, salz: bytes = b"") -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=salz or None, info=b"mailtrace:" + zweck.encode()).derive(schluessel)
