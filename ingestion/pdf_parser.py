from pathlib import Path
from uuid import uuid4

import pymupdf

from schemas.source import (
    SourceDocument,
    SourcePage,
    SourceType,
    SourceAuthority,
)


def parse_pdf(
    file_path: str,
    authority: SourceAuthority = SourceAuthority.UNKNOWN,
) -> SourceDocument:

    path = Path(file_path)

    document = pymupdf.open(file_path)

    pages = []
    all_text = []

    for index, page in enumerate(document):
        text = page.get_text("text")

        pages.append(
            SourcePage(
                page_number=index + 1,
                text=text,
            )
        )

        all_text.append(text)

    document.close()

    return SourceDocument(
        source_id=str(uuid4()),
        filename=path.name,
        source_type=SourceType.PDF,
        authority=authority,
        content="\n".join(all_text),
        pages=pages,
        extraction_status="success",
    )