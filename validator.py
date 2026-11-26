from ai.client import chat_json


def validate_product(product: dict) -> dict:
    return chat_json(
        [
            {
                "role": "system",
                "content": (
                    "You are an industrial product validation engine. "
                    "Never invent corrections."
                ),
            },
            {
                "role": "user",
                "content": f"""
Validate this product record:
{product}

Check missing critical information, suspicious values,
contradictions, invalid units, impossible values and unclear identity.

Return JSON:
{{
  "valid": true,
  "issues": [
    {{
      "attribute": "",
      "severity": "LOW | MEDIUM | HIGH",
      "message": ""
    }}
  ]
}}
""",
            },
        ],
        response_format={"type": "json_object"},
    )
