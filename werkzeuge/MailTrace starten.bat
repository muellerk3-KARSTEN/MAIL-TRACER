@echo off
rem Startet MailTrace. Es oeffnet sich in einem eigenen Fenster.
if not exist "%~dp0python\pythonw.exe" (
  echo.
  echo  Bitte zuerst die ZIP-Datei entpacken:
  echo  Rechtsklick auf die ZIP-Datei, "Alle extrahieren".
  echo  Danach diese Datei im entpackten Ordner starten.
  echo.
  pause
  exit /b 1
)
cd /d "%~dp0programm"
start "" "%~dp0python\pythonw.exe" -m mailtrace
