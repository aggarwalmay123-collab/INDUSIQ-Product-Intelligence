from pathlib import Path

from schemas.source import SourceDocument

from ingestion.pdf_parser import parse_pdf
from ingestion.docx_parser import parse_docx
from ingestion.spreadsheet_parser import parse_spreadsheet
from ingestion.json_parser import parse_json
from ingestion.xml_parser import parse_xml
from ingestion.text_parser import parse_text
from ingestion.image_parser import parse_image


def parse_file(
    file_path: str,
) -> SourceDocument:

    suffix = Path(
        file_path
    ).suffix.lower()

    if suffix == ".pdf":
        return parse_pdf(file_path)

    if suffix == ".docx":
        return parse_docx(file_path)

    if suffix in [
        ".csv",
        ".xlsx",
        ".xls",
    ]:
        return parse_spreadsheet(
            file_path
        )

    if suffix == ".json":
        return parse_json(file_path)

    if suffix == ".xml":
        return parse_xml(file_path)

    if suffix in [
        ".txt",
        ".md",
    ]:
        return parse_text(file_path)

    if suffix in [
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
    ]:
        return parse_image(file_path)

    raise ValueError(
        f"Unsupported file type: {suffix}"
    )