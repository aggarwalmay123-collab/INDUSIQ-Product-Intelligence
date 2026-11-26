from ai.conflict_resolver import (
    resolve_conflict,
)


def main():

    values = [
        {
            "value": "250 bar",
            "authority": (
                "manufacturer_technical"
            ),
            "source": "Technical Manual",
        },
        {
            "value": "25 MPa",
            "authority": (
                "official_catalog"
            ),
            "source": "Official Catalog",
        },
        {
            "value": "200 bar",
            "authority": (
                "distributor"
            ),
            "source": "Distributor Catalog",
        },
    ]

    result = resolve_conflict(
        "Maximum Pressure",
        values,
    )

    print(
        result
    )


if __name__ == "__main__":
    main()