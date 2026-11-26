from ai.extractor import extract_products


def main():

    source_text = """
    Atlas Industrial Hydraulic Pump X200.

    Model: X200.

    Maximum pressure: 250 bar.

    Flow rate: 80 L/min.

    Speed: 1800 RPM.

    Material: Cast Iron.
    """

    print()
    print("=" * 50)
    print("INDUSIQ EXTRACTION TEST")
    print("=" * 50)

    print()
    print("Sending source to local Ollama...")

    products = extract_products(
        source_text
    )

    print()
    print(
        f"Products found: {len(products)}"
    )

    for index, product in enumerate(
        products,
        start=1,
    ):

        print()
        print("-" * 50)
        print(f"PRODUCT {index}")
        print("-" * 50)

        print(
            "Product:",
            product.get(
                "product_name"
            ),
        )

        print(
            "Manufacturer:",
            product.get(
                "manufacturer"
            ),
        )

        print(
            "Model:",
            product.get(
                "model"
            ),
        )

        print(
            "Category:",
            product.get(
                "category"
            ),
        )

        print()
        print("Attributes:")

        attributes = product.get(
            "attributes",
            [],
        )

        if not attributes:

            print(
                "  No attributes extracted."
            )

        for attribute in attributes:

            print(
                f"  {attribute.get('name')}: "
                f"{attribute.get('value')}"
            )

    print()
    print("=" * 50)
    print("EXTRACTION TEST COMPLETE")
    print("=" * 50)


if __name__ == "__main__":
    main()