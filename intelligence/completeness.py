from config.catalog_rules import required_attributes_for
from intelligence.normalization import clean_attribute_name


def _field_names(product):
    """Return canonical fields available at product level and attribute level."""
    names = set()
    for field in ("manufacturer", "model", "category", "description", "sku"):
        value = getattr(product, field, None)
        if value not in (None, ""):
            names.add(clean_attribute_name(field))
    for attribute in getattr(product, "attributes", []) or []:
        value = getattr(attribute, "value", None)
        name = getattr(attribute, "name", "")
        if value not in (None, "") and name:
            names.add(clean_attribute_name(str(name)))
    return names


def calculate_completeness(attributes: list[dict], required_attributes: list[str] | None = None) -> float:
    required = required_attributes or []
    if not required:
        return 100.0 if attributes else 0.0
    available = {
        clean_attribute_name(str(a.get("name", "")))
        for a in attributes
        if a.get("value") not in (None, "")
    }
    matched = sum(1 for item in required if clean_attribute_name(item) in available)
    return round(matched / len(required) * 100, 2)


def calculate_product_completeness(product) -> float:
    required = required_attributes_for(product.category)
    available = _field_names(product)
    matched = sum(1 for item in required if clean_attribute_name(item) in available)
    return round(matched / len(required) * 100, 2) if required else 100.0


def missing_attributes(attributes: list[dict], required_attributes: list[str]) -> list[str]:
    available = {
        clean_attribute_name(str(a.get("name", "")))
        for a in attributes
        if a.get("value") not in (None, "")
    }
    return [required for required in required_attributes if clean_attribute_name(required) not in available]

def ensure_product_identity(product):
    """
    Ensure legacy/imported products have the minimum identity fields
    required by completeness and validation.
    """

    def get_value(name, default=None):
        if isinstance(product, dict):
            return product.get(name, default)
        return getattr(product, name, default)

    def set_value(name, value):
        if isinstance(product, dict):
            product[name] = value
        else:
            try:
                setattr(product, name, value)
            except Exception:
                pass

    # Use SKU / manufacturer part number as model fallback
    if not get_value("model") and get_value("sku"):
        set_value("model", str(get_value("sku")))

    # Infer category from product text when category is missing
    category = get_value("category")

    if not category:
        text = " ".join(
            str(get_value(field, "") or "")
            for field in (
                "product_name",
                "description",
                "sku",
                "model",
            )
        ).lower()

        if "hydraulic pump" in text:
            category = "Hydraulic Pump"
        elif "hydraulic cylinder" in text:
            category = "Hydraulic Cylinder"
        elif "pressure valve" in text:
            category = "Pressure Valve"
        elif "electric motor" in text:
            category = "Electric Motor"
        elif "bearing" in text:
            category = "Bearing"
        elif "filter" in text:
            category = "Industrial Filter"
        elif "gearbox" in text or "gear box" in text:
            category = "Gearbox"
        elif any(word in text for word in (
            "abrasive",
            "stikit",
            "cubitron",
            "cut-off disc",
            "cut off disc",
            "sanding disc",
            "grinding disc",
            "disc/box",
        )):
            category = "Abrasive Product"

        if category:
            set_value("category", category)

    return product