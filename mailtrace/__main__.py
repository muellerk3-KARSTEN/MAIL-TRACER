"""Aufruf: python -m mailtrace   (ohne Befehl: Programm mit Fenster)"""
import sys


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["auslesen"]:
        from .auslesen import hilfsprozess
        return hilfsprozess()
    if argv[:1] == ["selbsttest"]:
        from .diagnose import selbsttest
        return selbsttest()
    from .server import starten
    return starten(argv)


if __name__ == "__main__":
    sys.exit(main())
