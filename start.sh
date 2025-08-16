#!/usr/bin/env bash
set -euo pipefail

# Ensure Wine C:\dlls exists; copy a mounted DLL if provided at /app/app/JRS_32.dll
mkdir -p "$WINEPREFIX/drive_c/dlls"
if [ -f "/app/app/JRS_32.dll" ]; then
  cp -f "/app/app/JRS_32.dll" "$WINEPREFIX/drive_c/dlls/JRS_32.dll"
fi

# Run FastAPI under Windows Python (so it can load the 32-bit Windows DLL)
exec wine "C:\\Python311\\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000
