from ai.client import chat_json


SYSTEM_PROMPT = """
You are INDUSIQ, an industrial product intelligence extraction engine.

Extract only information explicitly supported by the source.
Never invent specifications.
Return JSON only.
The top-level object must contain "products".
Each product must contain:
product_name, sku, manufacturer, model, category, attributes.
Each attribute must contain name and value.
Missing values must be null.
Preserve original units.
"""


def _normalize_product(product) -> dict:
    if not isinstance(product, dict):
        return {
            "product_name": str(product) if product else None,
            "sku": None,
            "manufacturer": None,
            "model": None,
            "category": None,
            "attributes": [],
        }

    attributes = []
    for attribute in product.get("attributes", []) or []:
        if isinstance(attribute, dict):
            attributes.append(
                {
                    "name": str(attribute.get("name", "")),
                    "value": attribute.get("value"),
                }
            )
        elif isinstance(attribute, str):
            attributes.append(
                {"name": "Unknown", "value": attribute}
            )

    return {
        "product_name": product.get("product_name"),
        "sku": product.get("sku"),
        "manufacturer": product.get("manufacturer"),
        "model": product.get("model"),
        "category": product.get("category"),
        "description": product.get("description"),
        "attributes": attributes,
    }


def extract_products(source_text: str) -> list[dict]:
    data = chat_json(
        [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    "Analyze this industrial product source and return "
                    "only the requested JSON structure.\n\nSOURCE:\n"
                    f"{source_text}"
                ),
            },
        ],
        response_format={"type": "json_object"},
    )

    products = data.get("products", [])
    if isinstance(products, dict):
        products = [products]
    if isinstance(products, str):
        products = [products]
    if not isinstance(products, list):
        return []

    return [_normalize_product(product) for product in products]


def extract_product(source_text: str) -> dict | None:
    products = extract_products(source_text)
    return products[0] if products else None
