from pathlib import Path
from collections.abc import Mapping
from uuid import uuid4

from ai.extractor import extract_products
from intelligence.completeness import calculate_product_completeness
from intelligence.normalization import (
    clean_attribute_name,
    infer_unit,
    normalize_value,
)
from intelligence.source_reliability import get_source_reliability
from pipeline.structured_extractor import (
    extract_structured_products,
    extract_txt_content,
)
from schemas.evidence import Evidence, EvidenceStatus
from schemas.product import AttributeCandidate, Product, ProductAttribute


# ============================================================
# CONFIGURATION
# ============================================================

STRUCTURED_EXTENSIONS = {
    ".csv",
    ".xlsx",
    ".xls",
    ".json",
    ".xml",
    ".txt",
    ".md",
}


# ============================================================
# COMPATIBILITY / NORMALIZATION HELPERS
# ============================================================

def _to_dict(value, default=None):
    """
    Convert Pydantic models / dict-like objects into a plain dictionary.

    This is deliberately tolerant because different parts of INDUSIQ can
    return either dictionaries or Pydantic models. In particular, the
    deterministic structured extractor returns dictionaries.
    """
    if value is None:
        return {} if default is None else default

    if isinstance(value, Mapping):
        return dict(value)

    model_dump = getattr(value, "model_dump", None)
    if callable(model_dump):
        try:
            result = model_dump()
            if isinstance(result, Mapping):
                return dict(result)
        except Exception:
            pass

    legacy_dict = getattr(value, "dict", None)
    if callable(legacy_dict):
        try:
            result = legacy_dict()
            if isinstance(result, Mapping):
                return dict(result)
        except Exception:
            pass

    return {} if default is None else default


def _normalize_extracted_products(extracted_products):
    """
    Normalize extractor output to:

        list[dict]

    Handles:
    - list of dictionaries
    - a single dictionary
    - Pydantic Product-like objects
    - {"products": [...]} wrappers
    - {"items": [...]} wrappers
    """
    if extracted_products is None:
        return []

    # Some extractors may return a wrapper dictionary.
    if isinstance(extracted_products, Mapping):
        for key in ("products", "items", "catalog", "results", "data"):
            nested = extracted_products.get(key)
            if isinstance(nested, (list, tuple)):
                extracted_products = nested
                break
        else:
            # Treat one product dictionary as one product.
            extracted_products = [extracted_products]

    elif not isinstance(extracted_products, (list, tuple)):
        extracted_products = [extracted_products]

    normalized = []

    for item in extracted_products:
        if not item:
            continue

        item_dict = _to_dict(item)

        if not item_dict:
            continue

        # Normalize attributes to a list of dictionaries.
        raw_attributes = item_dict.get("attributes") or []

        if isinstance(raw_attributes, Mapping):
            # A single attribute dictionary.
            raw_attributes = [raw_attributes]
        elif not isinstance(raw_attributes, (list, tuple)):
            raw_attributes = []

        attributes = []

        for raw_attribute in raw_attributes:
            attribute_dict = _to_dict(raw_attribute)

            if not attribute_dict:
                continue

            # Be tolerant of alternate attribute key names.
            if "name" not in attribute_dict:
                attribute_dict["name"] = (
                    attribute_dict.get("attribute")
                    or attribute_dict.get("key")
                    or attribute_dict.get("field")
                    or ""
                )

            if "value" not in attribute_dict:
                attribute_dict["value"] = (
                    attribute_dict.get("attribute_value")
                    if "attribute_value" in attribute_dict
                    else attribute_dict.get("val")
                )

            attributes.append(attribute_dict)

        item_dict["attributes"] = attributes

        # Keep the canonical product keys used by build_product().
        aliases = {
            "name": "product_name",
            "product": "product_name",
            "productName": "product_name",
            "manufacturer_name": "manufacturer",
            "brand": "manufacturer",
            "product_model": "model",
        }

        for old_key, canonical_key in aliases.items():
            if (
                canonical_key not in item_dict
                and old_key in item_dict
            ):
                item_dict[canonical_key] = item_dict[old_key]

        normalized.append(item_dict)

    return normalized


def _source_extraction_method(source):
    source_type = source.source_type.value

    if source_type in {
        "csv",
        "xlsx",
        "json",
        "xml",
        "txt",
    }:
        return "deterministic_structured_parser"

    if source_type == "image":
        return "ollama_vision_ocr"

    return "ollama_extraction"


def _find_evidence_text(source, value):
    if value in (None, ""):
        return ""

    target = str(value).strip().lower()

    content = getattr(source, "content", "") or ""

    for line in content.splitlines():
        if target in line.lower():
            return line.strip()

    return str(value)


# ============================================================
# PRODUCT CONSTRUCTION
# ============================================================

def build_product(extracted, source):
    """
    Convert one extractor result into the canonical Product model.

    The function accepts both dictionaries and Pydantic models so that
    extractor implementations can evolve without breaking the pipeline.
    """
    # If a previous stage already returned a Product, do not rebuild it.
    if isinstance(extracted, Product):
        try:
            extracted.completeness_score = (
                calculate_product_completeness(extracted)
            )
        except Exception:
            pass
        return extracted

    extracted = _to_dict(extracted)

    if not extracted:
        return None

    category = (
        extracted.get("category")
        or "Industrial Product"
    )

    authority_obj = getattr(source, "authority", None)
    authority = getattr(
        authority_obj,
        "value",
        str(authority_obj or "unknown"),
    )

    reliability = get_source_reliability(
        authority_obj
    )

    extraction_method = _source_extraction_method(source)

    product_attributes = []

    raw_attributes = extracted.get("attributes") or []

    if isinstance(raw_attributes, Mapping):
        raw_attributes = [raw_attributes]

    if not isinstance(raw_attributes, (list, tuple)):
        raw_attributes = []

    for raw_attribute in raw_attributes:
        raw_attribute = _to_dict(raw_attribute)

        if not raw_attribute:
            continue

        value = raw_attribute.get("value")

        name = clean_attribute_name(
            str(raw_attribute.get("name", "") or "")
        )

        if not name:
            continue

        status = (
            EvidenceStatus.VERIFIED
            if value not in (None, "")
            else EvidenceStatus.UNKNOWN
        )

        evidence_text = _find_evidence_text(
            source,
            value,
        )

        extraction_confidence = (
            0.97
            if extraction_method
            == "deterministic_structured_parser"
            else 0.88
        )

        pages = getattr(source, "pages", None) or []

        first_page_number = None

        if pages:
            first_page = pages[0]
            first_page_number = getattr(
                first_page,
                "page_number",
                None,
            )

        evidence = Evidence(
            source_id=getattr(
                source,
                "source_id",
                "",
            ),
            source_name=getattr(
                source,
                "filename",
                "Unknown source",
            ),
            page=first_page_number,
            text=evidence_text,
            status=status,
            confidence=extraction_confidence,
            extraction_method=extraction_method,
            authority=authority,
            source_reliability=reliability,
        )

        normalized = (
            normalize_value(
                name,
                str(value),
            )
            if value not in (None, "")
            else None
        )

        unit = (
            infer_unit(
                name,
                str(value),
            )
            if value not in (None, "")
            else None
        )

        candidate = None

        if value not in (None, ""):
            candidate = AttributeCandidate(
                value=str(value),
                normalized_value=(
                    str(normalized)
                    if normalized is not None
                    else None
                ),
                unit=unit,
                source_id=getattr(
                    source,
                    "source_id",
                    "",
                ),
                source_name=getattr(
                    source,
                    "filename",
                    "Unknown source",
                ),
                authority=authority,
                source_reliability=reliability,
                evidence_text=evidence_text,
                confidence=extraction_confidence,
            )

        product_attributes.append(
            ProductAttribute(
                name=name,
                value=(
                    str(value)
                    if value is not None
                    else None
                ),
                normalized_value=(
                    str(normalized)
                    if normalized is not None
                    else None
                ),
                unit=unit,
                status=status,
                confidence=extraction_confidence,
                evidence=[evidence],
                candidates=(
                    [candidate]
                    if candidate is not None
                    else []
                ),
            )
        )

    source_metadata = {
        "source_id": getattr(
            source,
            "source_id",
            "",
        ),
        "filename": getattr(
            source,
            "filename",
            "Unknown source",
        ),
        "source_type": getattr(
            getattr(source, "source_type", None),
            "value",
            "unknown",
        ),
        "authority": authority,
        "reliability": reliability,
        "extraction_method": extraction_method,
        "metadata": (
            getattr(source, "metadata", None)
            or {}
        ),
    }

    product = Product(
        product_id=str(uuid4()),
        sku=extracted.get("sku"),
        product_name=(
            extracted.get("product_name")
            or "Unknown Product"
        ),
        manufacturer=extracted.get(
            "manufacturer"
        ),
        model=extracted.get("model"),
        category=category,
        description=extracted.get(
            "description"
        ),
        attributes=product_attributes,
        source_metadata=[source_metadata],
        completeness_score=0.0,
        overall_confidence=(
            round(
                sum(
                    item.confidence
                    for item in product_attributes
                )
                / len(product_attributes),
                3,
            )
            if product_attributes
            else 0.50
        ),
    )

    # Keep the existing completeness engine.
    try:
        product.completeness_score = (
            calculate_product_completeness(product)
        )
    except Exception:
        # Do not discard a valid product merely because an optional
        # completeness implementation has a schema/version mismatch.
        # Calculate a conservative fallback from populated attributes.
        populated = sum(
            1
            for attribute in product_attributes
            if getattr(attribute, "value", None)
            not in (None, "")
        )

        product.completeness_score = (
            round(
                (populated / len(product_attributes))
                * 100,
                1,
            )
            if product_attributes
            else 0.0
        )

    return product


# ============================================================
# SOURCE PROCESSING
# ============================================================

def process_source(
    source,
    file_path=None,
    use_ai=True,
):
    """
    Process one source and ALWAYS return list[Product].

    Important compatibility guarantee:
    structured extractors may return dictionaries, but this function
    converts every extracted record into the canonical Product model
    before returning it to the catalog/merger layer.
    """
    extracted_products = None

    if file_path:
        extension = Path(
            file_path
        ).suffix.lower()

        if extension in STRUCTURED_EXTENSIONS:
            extracted_products = (
                extract_structured_products(
                    file_path
                )
            )

        # Image OCR already happened inside parse_image.
        # Try deterministic text extraction before spending another
        # Ollama extraction request.
        if (
            extracted_products is None
            and getattr(
                getattr(
                    source,
                    "source_type",
                    None,
                ),
                "value",
                None,
            )
            == "image"
            and getattr(
                source,
                "content",
                None,
            )
        ):
            extracted_products = (
                extract_txt_content(
                    source.content
                )
            )

    if extracted_products is None:
        if not use_ai:
            raise ValueError(
                "This source requires AI extraction, "
                "but AI mode is disabled."
            )

        extracted_products = extract_products(
            getattr(source, "content", "") or ""
        )

    # Critical compatibility step:
    # never let a raw dict escape this pipeline.
    extracted_products = _normalize_extracted_products(
        extracted_products
    )

    products = []

    for extracted in extracted_products:
        try:
            product = build_product(
                extracted,
                source,
            )
        except Exception as error:
            # Add context while preserving the original exception as the
            # cause. This makes future failures much easier to diagnose.
            raise RuntimeError(
                "Failed to convert extracted product "
                f"into the canonical Product model: "
                f"{error}"
            ) from error

        if product is not None:
            products.append(product)

    # Final contract check.
    for product in products:
        if not isinstance(product, Product):
            raise TypeError(
                "process_source() produced a non-Product object: "
                f"{type(product).__name__}"
            )

    return products