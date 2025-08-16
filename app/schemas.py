from pydantic import BaseModel, Field
from typing import List, Optional

class JmaRequest(BaseModel):
    data: List[float] = Field(..., description="Input series")
    speed: float = Field(..., description="JMA speed parameter")
    phase: float = Field(..., description="JMA phase parameter (-100..100)")

class JmaResponse(BaseModel):
    ok: bool
    result: Optional[List[float]] = None
    code: Optional[int] = None
    message: Optional[str] = None
