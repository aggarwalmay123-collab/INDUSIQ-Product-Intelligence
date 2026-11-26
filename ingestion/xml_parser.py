from pathlib import Path
from uuid import uuid4
import xml.etree.ElementTree as ET

from schemas.source import (
    SourceDocument,
    SourceType,
    SourceAuthority,
)


def parse_xml(
    file_path: str,
    authority: SourceAuthority = SourceAuthority.UNKNOWN,
) -> SourceDocument:

    path = Path(file_path)

    tree = ET.parse(file_path)
    root = tree.getroot()

    lines = []

    for element in root.iter():
        text = (
            element.text.strip()
            if element.text
            else ""
        )

        if text:
            lines.append(
                f"{element.tag}: {text}"
            )

    content = "\n".join(lines)

    return SourceDocument(
        source_id=str(uuid4()),
        filename=path.name,
        source_type=SourceType.XML,
        authority=authority,
        content=content,
        metadata={
            "root_tag": root.tag,
        },
        extraction_status="success",
    )