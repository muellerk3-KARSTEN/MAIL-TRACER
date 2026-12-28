#!/bin/sh
# Legt MailTrace ins Anwendungsmenü des angemeldeten Benutzers. Entfernen: die unten genannte Datei löschen.
O=$(dirname "$(readlink -f "$0")")
Z="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$Z"
cat > "$Z/mailtrace.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=MailTrace
Comment=Mails lokal durchsuchen und Zusammenhänge belegen
Exec="$O/mailtrace.sh"
Icon=$O/programm/mailtrace/ui/zeichen.svg
Terminal=false
Categories=Office;Email;
EOF
echo "Eingetragen: $Z/mailtrace.desktop"
