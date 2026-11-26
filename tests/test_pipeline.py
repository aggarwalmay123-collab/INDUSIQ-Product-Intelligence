from ingestion.source_manager import (
    parse_file,
)

from pipeline.product_pipeline import (
    process_source,
)


def main():

    source = parse_file(
        "demo_data/products.csv"
    )

    print(
        "SOURCE:",
        source.filename,
    )

    products = process_source(
        source
    )

    print(
        "\nPRODUCTS FOUND:",
        len(products),
    )

    for product in products:

        print(
            "\n--------------------"
        )

        print(
            "Name:",
            product.product_name,
        )

        print(
            "Model:",
            product.model,
        )

        print(
            "Category:",
            product.category,
        )

        print(
            "Completeness:",
            product.completeness_score,
        )

        for attribute in (
            product.attributes
        ):

            print(
                attribute.name,
                "=",
                attribute.value,
            )


if __name__ == "__main__":
    main()