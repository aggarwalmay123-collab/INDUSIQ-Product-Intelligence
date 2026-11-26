from uuid import uuid4

import requests
from bs4 import BeautifulSoup

from schemas.source import (
    SourceDocument,
    SourceType,
    SourceAuthority,
)


def parse_url(
    url: str,
    authority: SourceAuthority = (
        SourceAuthority.MANUFACTURER_WEBSITE
    ),
) -> SourceDocument:

    response = requests.get(
        url,
        timeout=20,
        headers={
            "User-Agent": (
                "INDUSIQ Product Intelligence"
            )
        },
    )

    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "html.parser",
    )

    for element in soup(
        ["script", "style", "noscript"]
    ):
        element.decompose()

    text = soup.get_text(
        separator="\n"
    )

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    content = "\n".join(lines)

    return SourceDocument(
        source_id=str(uuid4()),
        filename=url,
        source_type=SourceType.URL,
        authority=authority,
        content=content,
        metadata={
            "url": url,
        },
        extraction_status="success",
    )