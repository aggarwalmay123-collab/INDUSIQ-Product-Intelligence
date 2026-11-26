import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from schemas.product import Product
from intelligence.completeness import calculate_product_completeness, ensure_product_identity
from intelligence.validation_engine import validate_product


STORE_PATH = Path("data/outputs/products.json")


def _safe_dump(value):
    """
    Serialize either a Pydantic model or a legacy dictionary.

    Older catalog records / validation results may contain dictionaries,
    so never assume .model_dump() exists.
    """
    if isinstance(value, dict):
        return value

    model_dump = getattr(value, "model_dump", None)
    if callable(model_dump):
        try:
            return model_dump(mode="python")
        except TypeError:
            return model_dump()

    legacy_dict = getattr(value, "dict", None)
    if callable(legacy_dict):
        return legacy_dict()

    return {"message": str(value)}


def _migrate_product(product: Product) -> Product:
    """
    Migrate a stored Product without dropping it because of a legacy
    validation/conflict representation.

    IMPORTANT:
    A manually VERIFIED product must remain VERIFIED. Re-running migration
    should not automatically turn it back into REVIEW merely because its
    historical conflict evidence is still stored.
    """
    # Preserve an explicit manual verification.
    was_manually_verified = (
        getattr(product, "review_status", "") == "VERIFIED"
    )

    # Rebuild safe identity fallbacks for legacy/imported records.
    ensure_product_identity(product)

    # Recalculate completeness using the current rules.
    try:
        product.completeness_score = calculate_product_completeness(product)
    except Exception:
        pass

    # Backfill candidate observations for legacy records.
    for attribute in getattr(product, "attributes", []) or []:
        if (
            not getattr(attribute, "candidates", None)
            and getattr(attribute, "value", None) not in (None, "")
        ):
            try:
                from intelligence.product_merger import (
                    _candidate_from_attribute,
                )

                attribute.candidates = [
                    _candidate_from_attribute(attribute)
                ]
            except Exception:
                # Candidate backfill is optional; never discard the product.
                pass

    # Validation is useful for newly loaded legacy records, but validation
    # errors must never cause the entire product to disappear from the catalog.
    try:
        validation = validate_product(product)

        product.validation_status = (
            "VERIFIED"
            if validation.valid and not validation.requires_review
            else (
                "INVALID"
                if not validation.valid
                else "REVIEW"
            )
        )

        product.validation_issues = [
            _safe_dump(issue)
            for issue in (getattr(validation, "issues", None) or [])
        ]
    except Exception as exc:
        # Preserve existing validation state when the current validation
        # engine cannot migrate an older record.
        if not getattr(product, "validation_issues", None):
            product.validation_issues = [
                {
                    "message": (
                        "Validation migration warning: "
                        f"{exc}"
                    )
                }
            ]

    product.conflict_count = sum(
        1
        for attribute in getattr(product, "attributes", []) or []
        if getattr(attribute, "conflict", None) is not None
    )

    # ------------------------------------------------------------
    # REVIEW STATUS
    # ------------------------------------------------------------
    # Do not overwrite a human's explicit approval merely because the
    # historical evidence/conflict is still retained.
    if was_manually_verified:
        product.review_status = "VERIFIED"
    else:
        validation_requires_review = False

        try:
            validation_requires_review = bool(
                validation.requires_review
            )
        except Exception:
            validation_requires_review = (
                getattr(product, "validation_status", "") == "REVIEW"
            )

        product.review_status = (
            "REVIEW"
            if (
                product.conflict_count
                or validation_requires_review
                or getattr(product, "validation_status", "")
                in {"REVIEW", "INVALID"}
            )
            else "VERIFIED"
        )

    return product


def save_products(products: list[Product]):
    """
    Persist the complete catalog atomically.

    Writing to a temporary file first prevents an interrupted Streamlit run
    from leaving products.json truncated/corrupted.
    """
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)

    data = [
        _safe_dump(product)
        for product in (products or [])
    ]

    # Write beside the target and atomically replace the old catalog.
    with NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        suffix=".tmp",
        prefix="products_",
        dir=str(STORE_PATH.parent),
        delete=False,
    ) as temp_file:
        temp_path = Path(temp_file.name)

        json.dump(
            data,
            temp_file,
            indent=2,
            ensure_ascii=False,
        )
        temp_file.flush()
        os.fsync(temp_file.fileno())

    os.replace(temp_path, STORE_PATH)


def load_products() -> list[Product]:
    """
    Load every valid Product from the catalog.

    A single malformed/legacy record must not cause the remaining 1000+
    products to disappear from the dashboard.
    """
    if not STORE_PATH.exists():
        return []

    with open(
        STORE_PATH,
        "r",
        encoding="utf-8",
    ) as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError(
            "products.json must contain a JSON list."
        )

    products = []

    for item in data:
        try:
            # Product.model_validate recursively restores nested Pydantic
            # objects from dictionaries.
            product = Product.model_validate(item)
            products.append(
                _migrate_product(product)
            )

        except Exception as exc:
            # Keep processing the rest of the catalog. The previous version
            # silently dropped records here, which could make the dashboard
            # show only a fraction of the catalog after a successful import.
            #
            # We do not invent a Product from malformed data because that
            # could corrupt the catalog semantically.
            print(
                "[product_store] Skipping malformed catalog record: "
                f"{exc}"
            )
            continue

    return products