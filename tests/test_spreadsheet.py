from ingestion.spreadsheet_parser import parse_spreadsheet


def main():
    source = parse_spreadsheet(
        "demo_data/products.csv"
    )

    print(source.model_dump_json(indent=2))


if __name__ == "__main__":
    main()