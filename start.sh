#!/usr/bin/env bash
set -euo pipefail

: "${WINEPREFIX:?WINEPREFIX must be set (exported in Dockerfile)}"

# Copy the mounted DLL into Wine's C:\dlls\ at container start
mkdir -p "$WINEPREFIX/drive_c/dlls"

if [ -f "/app/app/JRS_32.dll" ]; then
  echo "[start.sh] Found /app/app/JRS_32.dll, installing to C:\\dlls\\"
  cp -f "/app/app/JRS_32.dll" "$WINEPREFIX/drive_c/dlls/JRS_32.dll"
else
  echo "[start.sh] ERROR: /app/app/JRS_32.dll not found. Mount it via docker-compose."
  exit 1
fi

# Run uvicorn via Windows Python, with WindowsSelector loop (stable under Wine)
exec wine "C:\\Python311\\python.exe" - <<'PY'
import os, asyncio, uvicorn
try:
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
except Exception as e:
    print("[start.sh] Could not set WindowsSelectorEventLoopPolicy:", e)

uvicorn.run(
    "app.main:app",
    host="0.0.0.0",
    port=int(os.getenv("PORT", "8000")),
    log_level=os.getenv("LOG_LEVEL", "info"),
)
PY
