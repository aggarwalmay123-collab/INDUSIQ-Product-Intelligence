from intelligence.product_matching import (
    products_match,
)


class FakeProduct:

    def __init__(
        self,
        name,
        model,
        manufacturer,
    ):

        self.product_name = name
        self.model = model
        self.manufacturer = manufacturer


def main():

    x200_a = FakeProduct(
        "Hydraulic Pump X200",
        "X200",
        "Atlas Industrial",
    )

    x200_b = FakeProduct(
        "Hydraulic Pump X200",
        "X200",
        "Atlas Industrial",
    )

    x300 = FakeProduct(
        "Hydraulic Pump X300",
        "X300",
        "Atlas Industrial",
    )

    valve = FakeProduct(
        "Pressure Valve V100",
        "V100",
        "Atlas Industrial",
    )

    print(
        "X200 vs X200:",
        products_match(
            x200_a,
            x200_b,
        ),
    )

    print(
        "X200 vs X300:",
        products_match(
            x200_a,
            x300,
        ),
    )

    print(
        "X200 vs V100:",
        products_match(
            x200_a,
            valve,
        ),
    )


if __name__ == "__main__":
    main()