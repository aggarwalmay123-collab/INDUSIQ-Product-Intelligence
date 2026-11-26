"""
INDUSIQ enrichment engine.

Provides safe, explainable product enrichment.

Important:
- Existing source values are never overwritten.
- Enriched values are clearly marked as inferred/enriched.
- Missing information remains UNKNOWN when it cannot be safely inferred.
- This module is deterministic-first and does not require an AI provider.
"""

from __future__ import annotations

from typing import Any


def _get(product: Any, field: str, default=None):
    """Read a field from either a dictionary or Pydantic object."""
    if isinstance(product, dict):
        return product.get(field, default)

    return getattr(product, field, default)


def _set(product: Any, field: str, value: Any) -> None:
    """Set a field on either a dictionary or mutable object."""
    if isinstance(product, dict):
        product[field] = value
    else:
        try:
            setattr(product, field, value)
        except Exception:
            # Pydantic/frozen models may not allow arbitrary assignment.
            pass


def _attribute_name(attribute: Any) -> str:
    if isinstance(attribute, dict):
        return str(
            attribute.get("name")
            or attribute.get("field")
            or ""
        )

    return str(
        getattr(attribute, "name", "")
        or getattr(attribute, "field", "")
    )


def _attribute_value(attribute: Any):
    if isinstance(attribute, dict):
        return attribute.get("value")

    return getattr(attribute, "value", None)


def _set_attribute_value(attribute: Any, value: Any):
    if isinstance(attribute, dict):
        attribute["value"] = value
    else:
        try:
            setattr(attribute, "value", value)
        except Exception:
            pass


def _set_attribute_status(attribute: Any, status: str):
    if isinstance(attribute, dict):
        attribute["status"] = status
    else:
        try:
            setattr(attribute, "status", status)
        except Exception:
            pass


def _set_attribute_confidence(attribute: Any, confidence: float):
    if isinstance(attribute, dict):
        attribute["confidence"] = confidence
    else:
        try:
            setattr(attribute, "confidence", confidence)
        except Exception:
            pass


def _normalize_name(value: Any) -> str:
    if value is None:
        return ""

    return (
        str(value)
        .strip()
        .lower()
        .replace("_", " ")
        .replace("-", " ")
    )


# ---------------------------------------------------------------------------
# Safe deterministic enrichment rules
# ---------------------------------------------------------------------------

CATEGORY_HINTS = {
    "hydraulic pump": {
        "application": "Hydraulic fluid transfer and pressure generation",
        "domain": "Industrial hydraulics",
    },
    "hydraulic cylinder": {
        "application": "Linear hydraulic actuation",
        "domain": "Industrial hydraulics",
    },
    "pressure valve": {
        "application": "Hydraulic pressure and flow control",
        "domain": "Industrial hydraulics",
    },
    "electric motor": {
        "application": "Industrial mechanical power generation",
        "domain": "Industrial automation",
    },
    "bearing": {
        "application": "Rotational shaft support",
        "domain": "Industrial machinery",
    },
    "industrial filter": {
        "application": "Industrial fluid or air filtration",
        "domain": "Industrial process equipment",
    },
    "gearbox": {
        "application": "Mechanical speed and torque transmission",
        "domain": "Industrial machinery",
    },
}


def _find_attribute(attributes, name: str):
    target = _normalize_name(name)

    for attribute in attributes:
        current = _normalize_name(_attribute_name(attribute))

        if current == target:
            return attribute

    return None


def _add_enrichment(
    enrichments: list[dict],
    field: str,
    value: Any,
    reason: str,
):
    enrichments.append(
        {
            "field": field,
            "value": value,
            "status": "DETERMINISTIC_ENRICHED",
            "confidence": 0.75,
            "reason": reason,
        }
    )


# ---------------------------------------------------------------------------
# Main enrichment function
# ---------------------------------------------------------------------------

def apply_enrichment(
    product: Any,
    use_ai: bool = False,
) -> Any:
    """
    Safely enrich a product.

    The current deterministic enrichment layer adds contextual
    information only when it can be derived from the product category.

    Existing extracted attributes are never replaced.

    `use_ai` is accepted for compatibility with the application.
    AI enrichment can be layered on later through ai/enricher.py.
    """

    category = _get(product, "category", "")
    attributes = _get(product, "attributes", []) or []

    category_key = _normalize_name(category)

    hints = CATEGORY_HINTS.get(category_key, {})

    enrichments: list[dict] = []

    # ---------------------------------------------------------------
    # Application
    # ---------------------------------------------------------------

    existing_application = _find_attribute(
        attributes,
        "application",
    )

    if existing_application is None and hints.get("application"):
        _add_enrichment(
            enrichments,
            "application",
            hints["application"],
            "Derived from the normalized product category.",
        )

    # ---------------------------------------------------------------
    # Industrial domain
    # ---------------------------------------------------------------

    existing_domain = _find_attribute(
        attributes,
        "domain",
    )

    if existing_domain is None and hints.get("domain"):
        _add_enrichment(
            enrichments,
            "domain",
            hints["domain"],
            "Derived from the normalized product category.",
        )

    # ---------------------------------------------------------------
    # Record enrichment metadata
    # ---------------------------------------------------------------

    if isinstance(product, dict):
        product["enrichment"] = enrichments

    else:
        try:
            setattr(product, "enrichment", enrichments)
        except Exception:
            # The Product schema may not expose this field yet.
            pass

    return product


# ---------------------------------------------------------------------------
# Explicit enrichment report
# ---------------------------------------------------------------------------

def get_enrichment_report(product: Any) -> dict:
    """
    Return an explainable enrichment report.
    """

    enrichments = _get(
        product,
        "enrichment",
        [],
    ) or []

    return {
        "count": len(enrichments),
        "items": enrichments,
    }


# ---------------------------------------------------------------------------
# AI enrichment integration
# ---------------------------------------------------------------------------

def _set_product_enrichment(product: Any, item: dict) -> bool:
    """Apply one AI result without overwriting source-backed values."""
    attribute_name = str(item.get("attribute") or item.get("field") or "").strip()
    value = item.get("value")
    status = str(item.get("status") or "UNKNOWN").upper()
    reason = str(item.get("reason") or "AI enrichment")
    if not attribute_name or value in (None, "") or status == "UNKNOWN":
        return False

    attributes = _get(product, "attributes", []) or []
    existing = _find_attribute(attributes, attribute_name)
    if existing is not None and _attribute_value(existing) not in (None, ""):
        return False

    canonical = attribute_name.strip()
    if existing is None:
        from schemas.product import ProductAttribute
        try:
            existing = ProductAttribute(name=canonical)
            attributes.append(existing)
        except Exception:
            return False

    _set_attribute_value(existing, str(value))
    _set_attribute_status(existing, "VERIFIED" if status == "VERIFIED" else "REVIEW")
    _set_attribute_confidence(existing, 0.90 if status == "VERIFIED" else 0.78)
    try:
        existing.decision_reason = reason
    except Exception:
        pass

    enrichments = _get(product, "enrichment", []) or []
    enrichments.append({
        "field": canonical,
        "attribute": canonical,
        "value": str(value),
        "status": "AI_ENRICHED",
        "confidence": 0.90 if status == "VERIFIED" else 0.78,
        "reason": reason,
    })
    _set(product, "enrichment", enrichments)
    _set(product, "attributes", attributes)
    return True


def apply_ai_enrichment(product: Any, enrichment: list[dict]) -> Any:
    """Apply AI results safely and return the same product object."""
    applied = 0
    for item in enrichment or []:
        if isinstance(item, dict) and _set_product_enrichment(product, item):
            applied += 1
    return product


def enrich_missing_attributes(product: Any, ai_enricher=None) -> Any:
    """Run deterministic enrichment first and optional AI enrichment second."""
    product = apply_enrichment(product, use_ai=False)
    if ai_enricher is None:
        return product
    try:
        result = ai_enricher(product)
        if isinstance(result, list):
            return apply_ai_enrichment(product, result)
        return result
    except Exception:
        return product