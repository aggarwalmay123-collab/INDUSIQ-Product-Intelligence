from pathlib import Path
from uuid import uuid4

from ai.client import chat_image, get_model
from schemas.source import SourceDocument, SourceType, SourceAuthority


IMAGE_TRANSCRIPTION_PROMPT = """
You are transcribing an industrial product image or equipment nameplate for
INDUSIQ. Read all visible text carefully, including manufacturer, product
name, model, part number, serial number, ratings, units, warnings and tables.

Return a clean plain-text transcription. Preserve numbers, spelling and units
exactly as shown. Keep labels next to their values. Do not guess unreadable
characters; mark them as [unclear]. Do not add specifications that are not
visible in the image.
"""


def parse_image(
    file_path: str,
    authority: SourceAuthority = SourceAuthority.UNKNOWN,
) -> SourceDocument:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Image file not found: {file_path}")

    extracted_text = chat_image(
        str(path.resolve()),
        IMAGE_TRANSCRIPTION_PROMPT,
    )

    return SourceDocument(
        source_id=str(uuid4()),
        filename=path.name,
        source_type=SourceType.IMAGE,
        authority=authority,
        content=extracted_text,
        metadata={
            "ocr_model": get_model(),
            "ocr_provider": "ollama",
            "extraction_method": "ollama_vision_transcription",
        },
        extraction_status="success",
    )
