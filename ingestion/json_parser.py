import json

from pathlib import Path
from uuid import uuid4

from schemas.source import (
    SourceDocument,
    SourceType,
    SourceAuthority,
)


def parse_json(
    file_path: str,
    authority: SourceAuthority = SourceAuthority.UNKNOWN,
) -> SourceDocument:

    path = Path(file_path)

    with open(
        file_path,
        "r",
        encoding="utf-8",
    ) as file:
        data = json.load(file)

    content = json.dumps(
        data,
        indent=2,
        ensure_ascii=False,
    )

    return SourceDocument(
        source_id=str(uuid4()),
        filename=path.name,
        source_type=SourceType.JSON,
        authority=authority,
        content=content,
        metadata={
            "root_type": type(data).__name__,
        },
        extraction_status="success",
    )