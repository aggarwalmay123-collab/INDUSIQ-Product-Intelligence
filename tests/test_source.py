from schemas.source import (
    SourceDocument,
    SourceType,
    SourceAuthority,
)


def main():
    source = SourceDocument(
        source_id="SRC-001",
        filename="hydraulic_pump.pdf",
        source_type=SourceType.PDF,
        authority=SourceAuthority.MANUFACTURER_TECHNICAL,
        content="Maximum pressure: 250 bar",
    )

    print(source.model_dump_json(indent=2))


if __name__ == "__main__":
    main()