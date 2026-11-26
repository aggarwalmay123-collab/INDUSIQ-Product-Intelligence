import re
from difflib import SequenceMatcher


def normalize_text(value) -> str:
    if value is None:
        return ""
    return re.sub(r"[^a-z0-9]+", "", str(value).lower().strip())


def similarity(a, b) -> float:
    a = normalize_text(a)
    b = normalize_text(b)
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def exact_match(a, b) -> bool:
    na, nb = normalize_text(a), normalize_text(b)
    return bool(na and nb and na == nb)


def match_products(product_a, product_b) -> dict:
    sku_a = getattr(product_a, "sku", None)
    sku_b = getattr(product_b, "sku", None)
    model_a = getattr(product_a, "model", None)
    model_b = getattr(product_b, "model", None)
    manufacturer_a = getattr(product_a, "manufacturer", None)
    manufacturer_b = getattr(product_b, "manufacturer", None)
    name_a = getattr(product_a, "product_name", None)
    name_b = getattr(product_b, "product_name", None)
    category_a = getattr(product_a, "category", None)
    category_b = getattr(product_b, "category", None)

    signals = {}
    score = 0.0

    if sku_a and sku_b:
        signals["sku"] = 1.0 if exact_match(sku_a, sku_b) else 0.0
        if signals["sku"] == 1.0:
            return {
                "matched": True,
                "confidence": 0.995,
                "reason": "Exact SKU match.",
                "signals": signals,
            }
        if signals["sku"] == 0.0:
            return {
                "matched": False,
                "confidence": 0.995,
                "reason": "Different SKU values.",
                "signals": signals,
            }

    if model_a and model_b:
        signals["model"] = 1.0 if exact_match(model_a, model_b) else 0.0
        if signals["model"] == 0.0:
            return {
                "matched": False,
                "confidence": 0.98,
                "reason": "Different model values.",
                "signals": signals,
            }
        score += 0.65

    if manufacturer_a and manufacturer_b:
        signals["manufacturer"] = similarity(
            manufacturer_a, manufacturer_b
        )
        if signals["manufacturer"] < 0.80:
            return {
                "matched": False,
                "confidence": 0.90,
                "reason": "Manufacturer mismatch.",
                "signals": signals,
            }
        score += 0.20 * signals["manufacturer"]

    signals["name"] = similarity(name_a, name_b)
    score += 0.10 * signals["name"]

    signals["category"] = similarity(category_a, category_b)
    score += 0.05 * signals["category"]

    if model_a and model_b and exact_match(model_a, model_b):
        matched = score >= 0.72
        confidence = min(0.99, 0.70 + score * 0.30)
    else:
        matched = (
            signals["name"] >= 0.95
            and signals["manufacturer"] >= 0.90
            and signals["category"] >= 0.80
        )
        confidence = min(
            0.98,
            0.50
            + 0.25 * signals["name"]
            + 0.20 * signals["manufacturer"]
            + 0.05 * signals["category"],
        )

    reason_parts = []
    if model_a and model_b and exact_match(model_a, model_b):
        reason_parts.append("same model")
    if manufacturer_a and manufacturer_b and exact_match(
        manufacturer_a, manufacturer_b
    ):
        reason_parts.append("same manufacturer")
    if signals["name"] >= 0.90:
        reason_parts.append("similar product name")
    if signals["category"] >= 0.80:
        reason_parts.append("same category")

    return {
        "matched": matched,
        "confidence": round(confidence, 3),
        "reason": ", ".join(reason_parts) or "insufficient identity evidence",
        "signals": signals,
    }


def products_match(product_a, product_b) -> bool:
    return bool(match_products(product_a, product_b)["matched"])
