from ai.client import chat_json


def match_products(product_a: dict, product_b: dict) -> dict:
    return chat_json(
        [
            {
                "role": "system",
                "content": (
                    "You are an industrial product identity resolution "
                    "engine. Never assume identical products from names alone."
                ),
            },
            {
                "role": "user",
                "content": f"""
PRODUCT A:
{product_a}

PRODUCT B:
{product_b}

Return JSON:
{{
  "same_product": true,
  "confidence": 0.0,
  "reason": ""
}}
""",
            },
        ],
        response_format={"type": "json_object"},
    )
