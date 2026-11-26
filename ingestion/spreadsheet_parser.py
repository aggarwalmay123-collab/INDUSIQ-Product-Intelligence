from pathlib import Path
from uuid import uuid4

import pandas as pd

from schemas.source import (
    SourceDocument,
    SourceType,
    SourceAuthority,
)


def parse_spreadsheet(
    file_path: str,
    authority: SourceAuthority = SourceAuthority.UNKNOWN,
) -> SourceDocument:

    path = Path(file_path)

    suffix = path.suffix.lower()

    if suffix == ".csv":
        df = pd.read_csv(file_path)
        source_type = SourceType.CSV

    elif suffix in [".xlsx", ".xls"]:
        df = pd.read_excel(file_path)
        source_type = SourceType.XLSX

    else:
        raise ValueError(
            f"Unsupported spreadsheet format: {suffix}"
        )

    df = df.fillna("")

    content = df.to_csv(
        index=False
    )

    return SourceDocument(
        source_id=str(uuid4()),
        filename=path.name,
        source_type=source_type,
        authority=authority,
        content=content,
        metadata={
            "rows": len(df),
            "columns": list(df.columns),
        },
        extraction_status="success",
    )