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
- The DLL is **never baked into the image** — it is mounted at runtime via a Docker volume.
- On startup, `start.sh` copies the mounted DLL into the Wine drive at `C:\dlls\JRS_32.dll`.
- Your app resolves the DLL path from environment variables via `pydantic-settings`.

---

## Prerequisites

| Requirement | Notes |
|---|---|
| Docker Engine ≥ 20.10 | With `docker compose` (v2) or `docker-compose` (v1) |
| Linux host (or WSL2 on Windows) | Wine runs only on Linux; the image will **not** work on Docker Desktop for Mac/Windows without a Linux VM |
| `JRS_32.dll` | Your licensed 32-bit Windows DLL — **you must provide this file** |

---

## Quick Start

### 1. Clone / copy this directory

```
jrs-dll-api-wine/
├── docker-compose.yml
├── Dockerfile.wine
├── start.sh
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── jrs.py
│   ├── main.py
│   └── schemas.py
└── dll/            <-- YOU MUST CREATE THIS
    └── JRS_32.dll  <-- PUT YOUR DLL HERE
```

### 2. Place your DLL file

> **This is the most important step.** The DLL is not included in the image for licensing reasons.

Create a `dll/` directory **next to `docker-compose.yml`** and copy your `JRS_32.dll` into it:

```bash
mkdir dll
cp /path/to/your/JRS_32.dll ./dll/JRS_32.dll
```

The `docker-compose.yml` mounts this file read-only into the container:

```yaml
volumes:
  - ./dll/JRS_32.dll:/app/app/JRS_32.dll:ro
```

At container startup, `start.sh` automatically copies it from `/app/app/JRS_32.dll`
into the Wine prefix at `C:\dlls\JRS_32.dll`, where Windows Python can load it.

If the file is **missing**, the container will exit immediately with:
```
[start.sh] ERROR: /app/app/JRS_32.dll not found. Mount it via docker-compose.
```

### 3. Start the container

```bash
docker compose up -d
```

Or with the legacy CLI:

```bash
docker-compose up -d
```

The container pulls the pre-built image `rmnpyt/jrs-api-wine:1.4` from Docker Hub — no local build required.

### 4. Verify it is running

```bash
# Health endpoint
curl http://localhost:8000/healthz

# Interactive API docs
open http://localhost:8000/docs
```

A healthy response looks like:
```json
{ "ok": true, "result": null, "code": null, "message": null }
```

---

## API Reference

### `GET /healthz`
Returns whether the DLL was loaded successfully.

| Field | Type | Description |
|---|---|---|
| `ok` | bool | `true` if DLL is loaded |
| `message` | string or null | Error details when `ok` is `false` |

---

### `POST /api/jma`
Calls the `JMA` function inside the DLL to compute a JMA (Jurik Moving Average) over a numeric series.

**Request body:**

```json
{
  "data": [1.0, 2.5, null, 4.0, 5.0],
  "speed": 3.0,
  "phase": 0.0
}
```

| Field | Type | Description |
|---|---|---|
| `data` | `float[]` (nullable items) | Input series. `null` gaps are preserved in the output at the same positions. |
| `speed` | float | JMA speed parameter |
| `phase` | float | JMA phase parameter (range: `-100` to `100`) |

**Response:**

```json
{
  "ok": true,
  "result": [1.0, 1.8, null, 3.2, 4.1]
}
```

**Error codes:**

| HTTP | `code` | Meaning |
|---|---|---|
| 503 | 11 | DLL could not be loaded (check volume mount) |
| 500 | other | DLL call returned a non-zero status code |

---

## Configuration (Environment Variables)

All settings use the `JRS_` prefix and can be overridden in `docker-compose.yml` under `environment:` or via a `.env` file placed in `/app`.

| Variable | Default | Description |
|---|---|---|
| `JRS_LIB_DIR` | `C:\dlls` | Directory inside Wine where the DLL is expected |
| `JRS_LIB_NAME` | `JRS_32.dll` | DLL filename |
| `JRS_CALLCONV` | `stdcall` | Calling convention (`stdcall` or `cdecl`) |
| `PORT` | `8000` | Port uvicorn listens on |
| `LOG_LEVEL` | `info` | uvicorn log level (`debug`, `info`, `warning`, `error`) |

Example override in `docker-compose.yml`:

```yaml
environment:
  - LOG_LEVEL=debug
  - JRS_CALLCONV=cdecl
```

---

## Building the Image Yourself

If you need to customise the image:

```bash
docker build -f Dockerfile.wine -t my-jrs-api:local .
```

Then update `docker-compose.yml` to use `image: my-jrs-api:local`.

---

## Troubleshooting

**Container exits immediately**
- Confirm `./dll/JRS_32.dll` exists on the host before running `docker compose up`.
- Run `docker compose logs jrs` to read the startup error.

**`/healthz` returns `ok: false`**
- The DLL was found on disk but failed to load (wrong architecture, missing dependency, etc.).
- Make sure you are providing the **32-bit** version of the DLL (`JRS_32.dll`).

**Wine stderr noise in logs**
- `WINEDEBUG=-all` is already set in the image to suppress Wine debug output. If you still see it, add `WINEDEBUG=-all` under `environment:` in `docker-compose.yml`.

**Port already in use**
- Change the host port in `docker-compose.yml`: `"8080:8000"` to use port 8080 on the host instead.
