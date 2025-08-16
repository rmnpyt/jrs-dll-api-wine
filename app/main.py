from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .schemas import JmaRequest, JmaResponse
from .jrs import compute_jma, dll_loaded, process_bits
from .config import get_settings

app = FastAPI(title="JRS Bridge API", version="1.0")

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
    status, arr, msg = compute_jma(body.data, body.speed, body.phase)
    if status == 0:
        return JmaResponse(ok=True, result=arr)
    if status == 11:
        # Not found / cannot load → 503 Service Unavailable
        raise HTTPException(status_code=503, detail=JmaResponse(ok=False, code=11, message=msg).model_dump())
    # Other errors are from the library
    raise HTTPException(status_code=500, detail=JmaResponse(ok=False, code=status).model_dump())
