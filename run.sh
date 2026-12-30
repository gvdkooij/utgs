#!/bin/bash
# Start de UTGS-API op poort 8000.
# Eerste keer: python3 login.py (één keer inloggen, sessie wordt bewaard).
set -e
cd "$(dirname "$0")"
if [ -d .venv ]; then
  . .venv/bin/activate
fi
exec uvicorn app:app --host 0.0.0.0 --port 8000
