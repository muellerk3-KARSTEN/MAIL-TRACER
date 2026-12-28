#!/bin/sh
O=$(dirname "$(readlink -f "$0")")
cd "$O/programm" && "$O/python/bin/python3" -m mailtrace selbsttest
printf '\nMit der Eingabetaste schließen. '; read -r _
