import sys
if sys.platform.startswith("win"):
    import asyncio
    try:
        # Avoid Proactor (IOCP) under Wine, switch to Selector loop which is stable
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:
        pass
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .schemas import JmaRequest, JmaResponse
from .jrs import compute_jma, dll_loaded, process_bits
from .config import get_settings

app = FastAPI(title="JRS Bridge API", version="1.4")

# CORS: allow your frontend later (tighten this in prod)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/healthz", response_model=JmaResponse)
def healthz():
    st = get_settings()
    ok = dll_loaded()
    return JmaResponse(
        ok=ok,
        result=None,
        code=None if ok else 11,
        message=None if ok else f"Library not loaded. Expected at: {st.full_path} (process {process_bits()}-bit)"
    )

@app.post("/api/jma", response_model=JmaResponse)
def api_jma(body: JmaRequest):
    """
    Calls the Windows DLL (via Wine) to compute JMA(1.4) over numeric segments.
    None values in the input are preserved in the same positions in the output.
    Processing strategy:
      1. Split input list into contiguous runs of numeric (non-None) values.
      2. For each run, invoke compute_jma once.
      3. Reassemble a result list inserting None where the input had None.
    Errors:
      - 503 if the native library can't be loaded (first encountered)
      - 500 if DLL call returns non-zero for a segment
    """
    data = body.data
    speed = body.speed
    phase = body.phase

    # Build output template filled with None first
    output = [None] * len(data)

    # Identify contiguous numeric segments
    segments = []  # list of (start_index, end_index_exclusive)
    start = None
    for idx, val in enumerate(data):
        if val is None:
            if start is not None:
                segments.append((start, idx))
                start = None
        else:
            if start is None:
                start = idx
    if start is not None:
        segments.append((start, len(data)))

    # If there are no numeric segments just return as-is (all None)
    if not segments:
        return JmaResponse(ok=True, result=output)

    # Process each segment independently
    for (s, e) in segments:
        slice_vals = data[s:e]  # all non-None by construction
        status, arr, msg = compute_jma(slice_vals, speed, phase)
        if status == 0:
            # Place results back
            for i, v in enumerate(arr):
                output[s + i] = v
        elif status == 11:
            # DLL not loaded -> 503
            raise HTTPException(status_code=503, detail=JmaResponse(ok=False, code=11, message=msg).model_dump())
        else:
            # Library-specific error -> 500
            raise HTTPException(status_code=500, detail=JmaResponse(ok=False, code=status).model_dump())

    return JmaResponse(ok=True, result=output)
