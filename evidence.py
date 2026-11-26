from enum import Enum
from pydantic import BaseModel, Field


class EvidenceStatus(str, Enum):
    VERIFIED = "VERIFIED"
    INFERRED = "INFERRED"
    UNKNOWN = "UNKNOWN"
    REVIEW = "REVIEW"
    CONFLICT = "CONFLICT"


class Evidence(BaseModel):
    source_id: str
    source_name: str
    page: int | None = None
    location: str | None = None
    text: str = ""
    status: EvidenceStatus = EvidenceStatus.VERIFIED
    confidence: float = 0.0
    extraction_method: str = "structured"
    authority: str = "unknown"
    source_reliability: float = 0.30
