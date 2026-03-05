from pydantic import BaseModel, Field
from typing import List, Optional

class JmaRequest(BaseModel):
    # Allow None gaps; they will be preserved in output
    data: List[Optional[float]] = Field(..., description="Input series (None entries are allowed and preserved)")
    speed: float = Field(..., description="JMA speed parameter")
    phase: float = Field(..., description="JMA phase parameter (-100..100)")

class JmaResponse(BaseModel):
    ok: bool
    result: Optional[List[Optional[float]]] = None
    code: Optional[int] = None
    message: Optional[str] = None
