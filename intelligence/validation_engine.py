"""
INDUSIQ Validation Engine
==========================

Deterministic-first validation for industrial product catalog data.

This module:
    - validates product identity fields
    - validates technical attributes
    - detects missing values
    - detects suspicious numeric values
    - supports required catalog attributes
    - produces explainable validation evidence
    - remains compatible with the existing INDUSIQ pipeline

Compatibility:
    result.valid
    result.status
    result.score

and also:

    result["valid"]
    result["status"]
    result["score"]
    result.get("valid")
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import math
import re


# ============================================================================
# VALIDATION RESULT
# ============================================================================

@dataclass
class ValidationResult:
    """
    Standard validation result used throughout INDUSIQ.

    The object intentionally supports BOTH object-style and
    dictionary-style access because different parts of the
    existing project may use either convention.
    """

    valid: bool
    status: str
    score: float

    total_checks: int
    valid_count: int
    invalid_count: int
    missing_count: int
    review_count: int

    results: list[dict] = field(default_factory=list)

    # ------------------------------------------------------------------
    # Dictionary compatibility
    # ------------------------------------------------------------------

    def __getitem__(self, key: str) -> Any:
        mapping = {
            "valid": self.valid,
            "status": self.status,
            "score": self.score,

            "total_checks": self.total_checks,

            "valid_count": self.valid_count,
            "invalid_count": self.invalid_count,
            "missing_count": self.missing_count,
            "review_count": self.review_count,

            "results": self.results,

            "requires_review": self.requires_review,

            "issues": self.issues,


            # Backward-compatible aliases
            "invalid": self.invalid_count,
            "missing": self.missing_count,
            "review": self.review_count,
        }

        return mapping[key]

    def get(self, key: str, default=None):
        """
        Dictionary-like .get() support.
        """

        try:
            return self[key]
        except KeyError:
            return default

    def to_dict(self) -> dict:
        """
        Convert to a JSON/Streamlit-friendly dictionary.
        """

        return {
            "valid": self.valid,
            "status": self.status,
            "score": self.score,

            "total_checks": self.total_checks,

            "valid_count": self.valid_count,
            "invalid_count": self.invalid_count,
            "missing_count": self.missing_count,
            "review_count": self.review_count,

            "requires_review": self.requires_review,
            "issues": self.issues,


            "results": self.results,
        }

    def __bool__(self) -> bool:
        """
        Allows:

            if validation_result:
                ...
        """

        return self.valid

    @property
    def requires_review(self) -> bool:
        """
        Backward-compatible flag used by the INDUSIQ pipeline.

        A product requires review when:
        - validation explicitly returned REVIEW, or
        - one or more checks require manual review.
        """

        return (
            self.status == "REVIEW"
            or self.review_count > 0
        )

    @property
    def issues(self) -> list[dict]:
        """
        Backward-compatible list of validation issues.

        The pipeline expects validation.issues.
        The validation engine internally stores all checks
        in validation.results.

        An issue is any check that is not VALID.
        """

        return [
            result
            for result in self.results
            if result.get("status") != "VALID"
        ]
# ============================================================================
# INTERNAL HELPERS
# ============================================================================

def _is_empty(value: Any) -> bool:
    """
    Determine whether a value is effectively empty.
    """

    if value is None:
        return True

    if isinstance(value, str):
        return not value.strip()

    return False


def _extract_number(value: Any) -> float | None:
    """
    Extract the first numeric value from a specification.

    Examples:

        250
        "250 bar"
        "1800 RPM"
        "-20 to 80 °C"
        "80 L/min"
    """

    if value is None:
        return None

    if isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):
        number = float(value)

        if math.isnan(number) or math.isinf(number):
            return None

        return number

    text = str(value).strip()

    match = re.search(
        r"[-+]?(?:\d+(?:\.\d+)?|\.\d+)",
        text,
    )

    if not match:
        return None

    try:
        return float(match.group(0))
    except (TypeError, ValueError):
        return None


def _field_name(attribute: Any) -> str:
    """
    Get an attribute name from either:

        dict
    or
        Pydantic/model object
    """

    if isinstance(attribute, dict):
        return str(
            attribute.get("name")
            or attribute.get("field")
            or attribute.get("attribute")
            or ""
        )

    return str(
        getattr(attribute, "name", "")
        or getattr(attribute, "field", "")
        or getattr(attribute, "attribute", "")
        or ""
    )


def _field_value(attribute: Any) -> Any:
    """
    Get an attribute value from either a dict or model.
    """

    if isinstance(attribute, dict):
        return attribute.get("value")

    return getattr(attribute, "value", None)


def _normalize_field_name(name: Any) -> str:
    """
    Normalize attribute names for comparison.
    """

    if name is None:
        return ""

    return (
        str(name)
        .strip()
        .lower()
        .replace("-", "_")
        .replace(" ", "_")
    )


def _make_result(
    field: str,
    status: str,
    message: str,
    value: Any = None,
    severity: str | None = None,
) -> dict:
    """
    Create one explainable validation check.
    """

    return {
        "field": field,
        "status": status,
        "message": message,
        "value": value,
        "severity": severity,
    }


# ============================================================================
# INDUSTRIAL SANITY RANGES
# ============================================================================

"""
These are deliberately BROAD sanity ranges.

They are NOT manufacturer specifications.

Their purpose is only to catch obviously impossible or suspicious
values before the data reaches commerce/export workflows.
"""

NUMERIC_RANGES = {

    # Pressure
    "pressure": (0, 10000),

    # Flow
    "flow_rate": (0, 100000),

    # Rotational speed
    "speed": (0, 100000),

    # Temperature
    "temperature": (-273.15, 2000),

    # Power
    "power": (0, 10000000),

    # Electrical
    "voltage": (0, 100000),
    "current": (0, 100000),

    # Mechanical
    "weight": (0, 1000000),
    "torque": (0, 10000000),

    # Generic ratios
    "ratio": (0, 1000000),

    # Efficiency percentage
    "efficiency": (0, 100),
}


FIELD_ALIASES = {

    # Flow
    "flow": "flow_rate",
    "flowrate": "flow_rate",
    "flow_rate_l_min": "flow_rate",

    # Speed
    "rpm": "speed",
    "motor_speed": "speed",
    "rotational_speed": "speed",

    # Pressure
    "working_pressure": "pressure",
    "max_pressure": "pressure",
    "maximum_pressure": "pressure",
    "operating_pressure": "pressure",

    # Temperature
    "temp": "temperature",
    "operating_temperature": "temperature",
    "operating_temp": "temperature",

    # Power
    "motor_power": "power",
    "rated_power": "power",
    "nominal_power": "power",

    # Electrical
    "rated_voltage": "voltage",
    "operating_voltage": "voltage",
    "rated_current": "current",

    # Mechanical
    "mass": "weight",

    # Efficiency
    "overall_efficiency": "efficiency",
}


def _find_numeric_range(field_name: str):
    """
    Find a sanity range for an attribute.
    """

    normalized = _normalize_field_name(field_name)

    if normalized in NUMERIC_RANGES:
        return NUMERIC_RANGES[normalized]

    canonical = FIELD_ALIASES.get(normalized)

    if canonical:
        return NUMERIC_RANGES.get(canonical)

    return None


# ============================================================================
# ATTRIBUTE VALIDATION
# ============================================================================

def validate_attribute(attribute: Any) -> dict:
    """
    Validate one product attribute.

    Returns an explainable dictionary such as:

        {
            "field": "pressure",
            "status": "VALID",
            "message": "...",
            "value": "250 bar"
        }
    """

    name = _field_name(attribute)
    value = _field_value(attribute)

    # --------------------------------------------------------------
    # Missing name
    # --------------------------------------------------------------

    if not name:

        return _make_result(
            field="unknown",
            status="INVALID",
            message="Attribute name is missing.",
            value=value,
            severity="HIGH",
        )

    # --------------------------------------------------------------
    # Missing value
    # --------------------------------------------------------------

    if _is_empty(value):

        return _make_result(
            field=name,
            status="MISSING",
            message="Attribute value is missing.",
            value=value,
            severity="MEDIUM",
        )

    # --------------------------------------------------------------
    # Numeric sanity validation
    # --------------------------------------------------------------

    numeric_range = _find_numeric_range(name)

    if numeric_range:

        number = _extract_number(value)

        # Cannot parse numeric value
        if number is None:

            return _make_result(
                field=name,
                status="REVIEW",
                message=(
                    "A numeric value was expected, but no numeric "
                    "value could be extracted. Manual review recommended."
                ),
                value=value,
                severity="MEDIUM",
            )

        minimum, maximum = numeric_range

        # Outside broad sanity range
        if number < minimum or number > maximum:

            return _make_result(
                field=name,
                status="INVALID",
                message=(
                    f"Value {number:g} is outside the broad "
                    f"sanity range {minimum:g}–{maximum:g}."
                ),
                value=value,
                severity="HIGH",
            )

        return _make_result(
            field=name,
            status="VALID",
            message=(
                "Numeric value passes deterministic industrial "
                "sanity validation."
            ),
            value=value,
            severity="LOW",
        )

    # --------------------------------------------------------------
    # Generic string validation
    # --------------------------------------------------------------

    if isinstance(value, str):

        stripped = value.strip()

        if len(stripped) < 2:

            return _make_result(
                field=name,
                status="REVIEW",
                message=(
                    "Text value is unusually short and should "
                    "be reviewed."
                ),
                value=value,
                severity="LOW",
            )

    # --------------------------------------------------------------
    # Generic valid value
    # --------------------------------------------------------------

    return _make_result(
        field=name,
        status="VALID",
        message="Attribute passes basic deterministic validation.",
        value=value,
        severity="LOW",
    )


# ============================================================================
# REQUIRED ATTRIBUTE CHECK
# ============================================================================

def _check_required_attributes(
    attributes: list[Any],
    required_attributes: list[str],
) -> list[dict]:
    """
    Check whether required technical attributes exist.
    """

    results = []

    present_names = {
        _normalize_field_name(
            _field_name(attribute)
        )
        for attribute in attributes
        if _field_name(attribute)
    }

    for required in required_attributes:

        normalized_required = _normalize_field_name(required)

        if normalized_required not in present_names:

            results.append(
                _make_result(
                    field=required,
                    status="MISSING",
                    message=(
                        f"Required catalog attribute '{required}' "
                        "is not present."
                    ),
                    value=None,
                    severity="HIGH",
                )
            )

    return results


# ============================================================================
# PRODUCT VALIDATION
# ============================================================================

def validate_product(
    product: Any,
    required_attributes: list[str] | None = None,
) -> ValidationResult:
    """
    Validate a complete product.

    Supports:

        dictionaries

    and:

        Pydantic/model objects

    Example:

        result = validate_product(product)

        if result.valid:
            print("Product is valid")

        print(result.score)
        print(result.results)
    """

    # ------------------------------------------------------------------
    # Extract product fields
    # ------------------------------------------------------------------

    if isinstance(product, dict):

        attributes = product.get(
            "attributes",
            [],
        ) or []

        manufacturer = product.get(
            "manufacturer"
        )

        model = product.get(
            "model"
        )

        category = product.get(
            "category"
        )

        product_name = (
            product.get("product_name")
            or product.get("name")
            or product.get("title")
        )

    else:

        attributes = getattr(
            product,
            "attributes",
            [],
        ) or []

        manufacturer = getattr(
            product,
            "manufacturer",
            None,
        )

        model = getattr(
            product,
            "model",
            None,
        )

        category = getattr(
            product,
            "category",
            None,
        )

        product_name = (
            getattr(
                product,
                "product_name",
                None,
            )
            or getattr(
                product,
                "name",
                None,
            )
            or getattr(
                product,
                "title",
                None,
            )
        )

    results: list[dict] = []

    # ==================================================================
    # PRODUCT IDENTITY
    # ==================================================================

    identity_fields = {
        "manufacturer": manufacturer,
        "model": model,
        "product_name": product_name,
        "category": category,
    }

    for field_name, value in identity_fields.items():

        if _is_empty(value):

            results.append(
                _make_result(
                    field=field_name,
                    status="MISSING",
                    message=(
                        f"Product identity field '{field_name}' "
                        "is missing."
                    ),
                    value=value,
                    severity="HIGH",
                )
            )

        else:

            results.append(
                _make_result(
                    field=field_name,
                    status="VALID",
                    message=(
                        "Product identity field is present."
                    ),
                    value=value,
                    severity="LOW",
                )
            )

    # ==================================================================
    # TECHNICAL ATTRIBUTES
    # ==================================================================

    for attribute in attributes:

        results.append(
            validate_attribute(attribute)
        )

    # ==================================================================
    # REQUIRED CATALOG ATTRIBUTES
    # ==================================================================

    if required_attributes:

        results.extend(
            _check_required_attributes(
                attributes,
                required_attributes,
            )
        )

    # ==================================================================
    # COUNT RESULTS
    # ==================================================================

    total_checks = len(results)

    valid_count = sum(
        1
        for result in results
        if result["status"] == "VALID"
    )

    invalid_count = sum(
        1
        for result in results
        if result["status"] == "INVALID"
    )

    missing_count = sum(
        1
        for result in results
        if result["status"] == "MISSING"
    )

    review_count = sum(
        1
        for result in results
        if result["status"] == "REVIEW"
    )

    # ==================================================================
    # STATUS
    # ==================================================================

    if invalid_count > 0:

        overall_status = "INVALID"

    elif missing_count > 0:

        overall_status = "INCOMPLETE"

    elif review_count > 0:

        overall_status = "REVIEW"

    else:

        overall_status = "VALID"

    # ==================================================================
    # SCORE
    # ==================================================================

    if total_checks > 0:

        validation_score = round(
            (
                valid_count
                / total_checks
            )
            * 100,
            2,
        )

    else:

        validation_score = 0.0

    # ==================================================================
    # FINAL BOOLEAN
    # ==================================================================

    fully_valid = (
        invalid_count == 0
        and missing_count == 0
        and review_count == 0
    )

    # ==================================================================
    # RETURN COMPATIBLE RESULT
    # ==================================================================

    return ValidationResult(
        valid=fully_valid,
        status=overall_status,
        score=validation_score,

        total_checks=total_checks,

        valid_count=valid_count,
        invalid_count=invalid_count,
        missing_count=missing_count,
        review_count=review_count,

        results=results,
    )


# ============================================================================
# ATTRIBUTE-ONLY VALIDATION
# ============================================================================

def validate_attributes(
    attributes: list[Any],
) -> list[dict]:
    """
    Validate only a list of technical attributes.

    This is useful for individual specification checks.
    """

    return [
        validate_attribute(attribute)
        for attribute in attributes
    ]


# ============================================================================
# SIMPLE VALIDITY HELPER
# ============================================================================

def is_product_valid(
    product: Any,
    required_attributes: list[str] | None = None,
) -> bool:
    """
    Convenience helper.

    Example:

        if is_product_valid(product):
            ...
    """

    result = validate_product(
        product,
        required_attributes=required_attributes,
    )

    return result.valid