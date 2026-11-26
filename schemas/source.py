from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SourceType(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    CSV = "csv"
    XLSX = "xlsx"
    JSON = "json"
    XML = "xml"
    IMAGE = "image"
    TXT = "txt"
    URL = "url"
    MANUAL = "manual"


class SourceAuthority(str, Enum):
    MANUFACTURER_TECHNICAL = "manufacturer_technical"
    MANUFACTURER_WEBSITE = "manufacturer_website"
    OFFICIAL_CATALOG = "official_catalog"
    INTERNAL_DATABASE = "internal_database"
    SUPPLIER = "supplier"
    DISTRIBUTOR = "distributor"
    THIRD_PARTY = "third_party"
    UNKNOWN = "unknown"


class SourcePage(BaseModel):
    page_number: int
    text: str = ""


class SourceDocument(BaseModel):
    source_id: str
    filename: str
    source_type: SourceType
    authority: SourceAuthority = SourceAuthority.UNKNOWN

    content: str = ""

    pages: list[SourcePage] = Field(default_factory=list)

    metadata: dict[str, Any] = Field(default_factory=dict)

    extraction_status: str = "pending"

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )