#!/bin/sh
# Startet MailTrace. Es öffnet sich in einem eigenen Fenster (Chrome, Chromium, Edge) oder im Standardbrowser.
O=$(dirname "$(readlink -f "$0")")
cd "$O/programm" && exec "$O/python/bin/python3" -m mailtrace "$@"
