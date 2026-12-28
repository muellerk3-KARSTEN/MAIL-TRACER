"""MailTrace: E-Mails lokal einlesen, lesen, durchsuchen und Zusammenhänge belegen."""

PROGRAMMNAME = "MailTrace"
__version__ = "0.2.0"


def satz(text: str, *werte) -> str:
    """Vorlage und Werte in einer Zeichenkette, für Meldungen, die gespeichert und erst im Fenster übersetzt werden."""
    return "\x1f".join([text, *map(str, werte)])


class MailFehler(Exception):
    """Ein Fehler mit einer Meldung für Menschen: Ursache und nächster Schritt.

    text ist die deutsche Vorlage mit {0}, {1} …; das Fenster übersetzt sie und setzt danach die Werte ein.
    """

    def __init__(self, text: str, *werte):
        self.text, self.werte = text, [str(w) for w in werte]
        for i, w in enumerate(self.werte):
            text = text.replace("{%d}" % i, w)
        super().__init__(text)
        self.satz = satz(self.text, *self.werte)
