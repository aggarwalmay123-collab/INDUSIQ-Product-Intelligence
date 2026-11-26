from ai.client import chat_json


def _clean_result(data):
    if not isinstance(data, dict):
        return []
    enrichment = data.get("enrichment", [])
    return enrichment if isinstance(enrichment, list) else []


def enrich_product(product: dict, missing_attributes: list[str], source_text: str) -> list[dict]:
    """Use Ollama to recover only evidence-supported missing fields."""
    if not missing_attributes:
        return []

    data = chat_json(
        [
            {"role": "system", "content": (
                "You are INDUSIQ's evidence-first industrial product enrichment engine. "
                "Never hallucinate. Only return a value when the supplied product or source "
                "text provides enough evidence. Preserve units exactly when present."
            )},
            {"role": "user", "content": f"""
PRODUCT:
{product}

MISSING REQUIRED ATTRIBUTES:
{missing_attributes}

SOURCE EVIDENCE:
{source_text}

For every requested field return exactly one object. If evidence is insufficient,
return value=null and status=UNKNOWN. Do not invent values.

Return JSON only:
{{
  "enrichment": [
    {{
      "attribute": "",
      "value": null,
      "status": "VERIFIED | INFERRED | UNKNOWN",
      "reason": ""
    }}
  ]
}}
"""},
        ],
        response_format={"type": "json_object"},
    )
    return _clean_result(data)


def enrich_products_batch(products: list[dict], batch_size: int = 8) -> list[dict]:
    """Batch Ollama enrichment to avoid one API call per product."""
    if not products:
        return []

    results = []
    for start in range(0, len(products), batch_size):
        batch = products[start:start + batch_size]
        payload = []
        for index, item in enumerate(batch):
            payload.append({
                "index": index,
                "product": item.get("product", {}),
                "missing_attributes": item.get("missing_attributes", []),
                "source_evidence": item.get("source_evidence", ""),
            })

        data = chat_json(
            [
                {"role": "system", "content": (
                    "You are INDUSIQ's evidence-first industrial product enrichment engine. "
                    "Never hallucinate. Work only from each product's supplied evidence."
                )},
                {"role": "user", "content": f"""
ENRICH THESE PRODUCTS:
{payload}

Return JSON only:
{{
  "results": [
    {{
      "index": 0,
      "enrichment": [
        {{"attribute": "", "value": null, "status": "VERIFIED | INFERRED | UNKNOWN", "reason": ""}}
      ]
    }}
  ]
}}
For unsupported fields use value=null and UNKNOWN. Never invent specifications.
"""},
            ],
            response_format={"type": "json_object"},
        )
        for result in (data.get("results", []) if isinstance(data, dict) else []):
            if isinstance(result, dict):
                results.append(result)
    return results