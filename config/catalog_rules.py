"""
INDUSIQ catalog rules.

Defines the expected attributes for different industrial
product categories.

These rules are used to calculate REAL product completeness
instead of assuming that every extracted attribute is required.
"""


CATALOG_RULES = {
    "hydraulic pump": {
        "required": [
            "pressure",
            "flow_rate",
            "speed",
            "material",
            "temperature",
        ],
        "recommended": [
            "weight",
            "dimensions",
            "connection_size",
            "fluid_type",
            "power",
        ],
    },

    "hydraulic cylinder": {
        "required": [
            "bore_diameter",
            "stroke",
            "operating_pressure",
            "material",
            "temperature",
        ],
        "recommended": [
            "rod_diameter",
            "weight",
            "dimensions",
            "mounting_type",
        ],
    },

    "pressure valve": {
        "required": [
            "pressure",
            "flow_rate",
            "material",
            "temperature",
        ],
        "recommended": [
            "connection_size",
            "valve_type",
            "weight",
            "dimensions",
        ],
    },

    "bearing": {
        "required": [
            "speed",
            "material",
            "temperature",
        ],
        "recommended": [
            "bore_diameter",
            "outer_diameter",
            "width",
            "load_rating",
            "weight",
        ],
    },

    "electric motor": {
        "required": [
            "power",
            "voltage",
            "speed",
            "material",
            "temperature",
        ],
        "recommended": [
            "current",
            "frequency",
            "efficiency",
            "weight",
            "dimensions",
        ],
    },

    "industrial filter": {
        "required": [
            "filtration_rating",
            "flow_rate",
            "material",
            "temperature",
        ],
        "recommended": [
            "pressure_drop",
            "filter_media",
            "weight",
            "dimensions",
        ],
    },

    "gearbox": {
        "required": [
            "ratio",
            "speed",
            "material",
            "temperature",
        ],
        "recommended": [
            "power",
            "torque",
            "weight",
            "dimensions",
        ],
    },
}


DEFAULT_REQUIRED_ATTRIBUTES = [
    "manufacturer",
    "model",
    "category",
]


def _normalize_category(category: str | None) -> str:
    """
    Normalize a category before looking it up.
    """
    if not category:
        return ""

    return " ".join(
        str(category)
        .strip()
        .lower()
        .replace("_", " ")
        .replace("-", " ")
        .split()
    )


def required_attributes_for(category: str | None) -> list[str]:
    """
    Return the required attributes for a product category.

    Unknown categories fall back to basic product identity fields.
    """
    normalized = _normalize_category(category)

    aliases = {
        "pump": "hydraulic pump",
        "hydraulic pumps": "hydraulic pump",
        "cylinder": "hydraulic cylinder",
        "valve": "pressure valve",
        "motor": "electric motor",
        "electric motors": "electric motor",
        "filters": "industrial filter",
        "filter": "industrial filter",
        "bearings": "bearing",
        "gear box": "gearbox",
        "gearboxes": "gearbox",
    }
    normalized = aliases.get(normalized, normalized)

    rule = CATALOG_RULES.get(normalized)

    if rule:
        return list(rule["required"])

    return list(DEFAULT_REQUIRED_ATTRIBUTES)


def recommended_attributes_for(category: str | None) -> list[str]:
    """
    Return recommended but non-essential attributes.
    """
    normalized = _normalize_category(category)

    aliases = {
        "pump": "hydraulic pump",
        "hydraulic pumps": "hydraulic pump",
        "cylinder": "hydraulic cylinder",
        "valve": "pressure valve",
        "motor": "electric motor",
        "electric motors": "electric motor",
        "filters": "industrial filter",
        "filter": "industrial filter",
        "bearings": "bearing",
        "gear box": "gearbox",
        "gearboxes": "gearbox",
    }
    normalized = aliases.get(normalized, normalized)

    rule = CATALOG_RULES.get(normalized)

    if rule:
        return list(rule["recommended"])

    return []


def all_attributes_for(category: str | None) -> list[str]:
    """
    Return required + recommended attributes.
    """
    return (
        required_attributes_for(category)
        + recommended_attributes_for(category)
    )


def get_catalog_rule(category: str | None) -> dict:
    """
    Return the complete catalog rule for a category.
    """
    normalized = _normalize_category(category)

    aliases = {
        "pump": "hydraulic pump",
        "hydraulic pumps": "hydraulic pump",
        "cylinder": "hydraulic cylinder",
        "valve": "pressure valve",
        "motor": "electric motor",
        "electric motors": "electric motor",
        "filters": "industrial filter",
        "filter": "industrial filter",
        "bearings": "bearing",
        "gear box": "gearbox",
        "gearboxes": "gearbox",
    }
    normalized = aliases.get(normalized, normalized)

    rule = CATALOG_RULES.get(normalized)

    if rule:
        return {
            "category": normalized,
            "required": list(rule["required"]),
            "recommended": list(rule["recommended"]),
        }

    return {
        "category": normalized or "unknown",
        "required": list(DEFAULT_REQUIRED_ATTRIBUTES),
        "recommended": [],
    }