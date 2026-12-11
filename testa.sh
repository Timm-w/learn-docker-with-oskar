#!/bin/sh
# Kör samma kontroller som Kursappen och autorättningen på GitHub (macOS/Linux).
#   ./testa.sh 05     en övning
#   ./testa.sh        alla övningar
cd "$(dirname "$0")" || exit 1
exec python3 verktyg/kursappen/app.py --testa "$@"
