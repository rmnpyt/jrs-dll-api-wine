# app/jrs.py
import ctypes
import os
import platform
from threading import Lock
from typing import Optional, Tuple, List

from .config import get_settings

_lock = Lock()
_lib = None  # cache the loaded handle


class JrsError(Exception):
    pass


def _load_library():
    """
    Load the native JRS library once based on Settings.
    On Windows, choose WinDLL for stdcall; otherwise use CDLL.
    Returns the library handle or None if not found/failed.
    """
    global _lib
    if _lib is not None:
        return _lib

    st = get_settings()
    full = st.full_path  # e.g. C:\dlls\JRS_32.dll

    if not full or not os.path.exists(full):
        # Not found on disk
        return None

    # Help Windows find any adjacent dependencies
    if platform.system() == "Windows" and hasattr(os, "add_dll_directory"):
        try:
            os.add_dll_directory(os.path.dirname(full))
        except Exception:
            # Non-fatal; continue
            pass

    try:
        if platform.system() == "Windows":
            # stdcall -> WinDLL; cdecl -> CDLL
            if st.jrs_callconv.lower() == "stdcall":
                lib = ctypes.WinDLL(full)
            else:
                lib = ctypes.CDLL(full)
        else:
            # If you ever ran this on native Linux with a .so
            lib = ctypes.CDLL(full)
    except OSError:
        return None

    # int JMA(int length, double* pInput, double speed, double phase, double* pOutput);
    lib.JMA.argtypes = [
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_double),
        ctypes.c_double,
        ctypes.c_double,
        ctypes.POINTER(ctypes.c_double),
    ]
    lib.JMA.restype = ctypes.c_int

    _lib = lib
    return _lib


def dll_loaded() -> bool:
    """True if the DLL could be found and loaded."""
    return _load_library() is not None


def process_bits() -> int:
    """Return 32 or 64 for the current Python process bitness."""
    return ctypes.sizeof(ctypes.c_void_p) * 8


def compute_jma(data: List[float], speed: float, phase: float) -> Tuple[int, Optional[List[float]], Optional[str]]:
    """
    Returns (status, result_or_none, message_or_none)

    status:
      0  -> success
      11 -> library not found / failed to load
      x!=0 -> error code returned by the library
    """
    lib = _load_library()
    if lib is None:
        st = get_settings()
        return 11, None, f"Native library not found or failed to load: {st.full_path}"

    # Prepare input/output as ctypes arrays of double (no NumPy needed)
    n = int(len(data))
    InArray = ctypes.c_double * n
    OutArray = ctypes.c_double * n

    in_buf = InArray(*[float(x) for x in data])
    out_buf = OutArray()

    with _lock:
        rc = lib.JMA(
            ctypes.c_int(n),
            ctypes.cast(in_buf, ctypes.POINTER(ctypes.c_double)),
            ctypes.c_double(float(speed)),
            ctypes.c_double(float(phase)),
            ctypes.cast(out_buf, ctypes.POINTER(ctypes.c_double)),
        )

    if rc != 0:
        # Library-specific error code
        return int(rc), None, None

    # Convert back to plain Python list for your Pydantic model
    return 0, [out_buf[i] for i in range(n)], None
