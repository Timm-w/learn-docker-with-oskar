#!/bin/sh
# Startar Kursappen (macOS/Linux). Kräver Python 3.10+ och Docker.
cd "$(dirname "$0")" || exit 1
exec python3 verktyg/kursappen/app.py "$@"
