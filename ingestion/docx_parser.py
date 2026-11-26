from pathlib import Path
from uuid import uuid4

from docx import Document

from schemas.source import (
    SourceDocument,
    SourceType,
    SourceAuthority,
)


def parse_docx(
    file_path: str,
    authority: SourceAuthority = SourceAuthority.UNKNOWN,
) -> SourceDocument:

    path = Path(file_path)

    document = Document(file_path)

    paragraphs = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    tables = []

    for table in document.tables:
        for row in table.rows:
            values = [
                cell.text.strip()
                for cell in row.cells
            ]

            tables.append(" | ".join(values))

    content = "\n".join(
        paragraphs + tables
    )

    return SourceDocument(
        source_id=str(uuid4()),
        filename=path.name,
        source_type=SourceType.DOCX,
        authority=authority,
        content=content,
        metadata={
            "paragraph_count": len(paragraphs),
            "table_rows": len(tables),
        },
        extraction_status="success",
    )