from ai.client import chat_json


def generate_schema(category: str) -> list[str]:
    data = chat_json(
        [
            {
                "role": "system",
                "content": """
You are an industrial product taxonomy expert.

Determine the important technical attributes required to describe a product
category for industrial commerce. Do not invent manufacturer-specific values.
Return JSON only.
""",
            },
            {
                "role": "user",
                "content": f"""
Product category: {category}

Return JSON in this format:
{{"attributes": ["attribute name"]}}
""",
            },
        ],
        response_format={"type": "json_object"},
    )

    attributes = data.get("attributes", []) if isinstance(data, dict) else []
    return [str(item) for item in attributes if item]
