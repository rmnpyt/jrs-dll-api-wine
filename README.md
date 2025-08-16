# JRS DLL API (FastAPI + Wine on Linux)

A minimal production-ready API that calls a **32-bit Windows DLL** from a **Linux** container by running **Windows Python** under **Wine**, while serving a **FastAPI** app with Linux Python.

> Why? Sometimes you only have a vendor DLL built for 32-bit Windows. This repo shows how to keep your Linux infra while calling that DLL.

## Features
- ✅ FastAPI with OpenAPI docs at `/docs`
- ✅ Windows Python 3.11 (32-bit) inside Wine to call `JRS_32.dll`
- ✅ Linux Python for the web API (clean, fast, tiny)
- ✅ Simple, reproducible Docker build
- ✅ Works on any Linux host (Hetzner, AWS EC2/ECS, etc.)

---

## Architecture (TL;DR)
- The container has **two Pythons**:
  - **Linux Python** (runs FastAPI + uvicorn)
  - **Windows Python** (in Wine) to load `JRS_32.dll` via `ctypes`
- The DLL is copied into the Wine drive at `C:\dlls\JRS_32.dll`.
- Your app loads the DLL path from env via `pydantic-settings`.

