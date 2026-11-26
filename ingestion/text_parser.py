from pathlib import Path
from uuid import uuid4

from schemas.source import (
    SourceDocument,
    SourceType,
    SourceAuthority,
)


def parse_text(
    file_path: str,
    authority: SourceAuthority = SourceAuthority.UNKNOWN,
) -> SourceDocument:

    path = Path(file_path)

    with open(
        file_path,
        "r",
        encoding="utf-8",
    ) as file:
        content = file.read()

    return SourceDocument(
        source_id=str(uuid4()),
        filename=path.name,
        source_type=SourceType.TXT,
        authority=authority,
        content=content,
        extraction_status="success",
    )