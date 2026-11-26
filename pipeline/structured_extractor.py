import csv
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from openpyxl import load_workbook

from intelligence.normalization import clean_attribute_name


FIELD_ALIASES = {
    "product_name": [
        "product_name", "product", "name", "product name", "item_name", "item",
        "part_desc", "part description", "description", "product_description",
    ],
    "sku": [
        "sku", "part_number", "part number", "part_no", "catalog_number", "catalog no",
        "article_number", "mfg_part_num", "mfg part num", "mfg_part_number",
        "manufacturer_part_number", "manufacturer part number",
    ],
    "manufacturer": [
        "manufacturer", "maker", "manufacturer_name", "part_manuf", "part manufacturer",
        "part manufacturer name", "manufacturer name",
    ],
    "model": ["model", "model_number", "model no", "model number"],
    "category": ["category", "product_category", "product category", "type", "product type", "class", "dept"],
}

ATTRIBUTE_ALIASES = {
    "Pressure": ["pressure", "maximum pressure", "maximum operating pressure", "max pressure", "working pressure", "operating pressure"],
    "Flow Rate": ["flow", "flow_rate", "flow rate", "nominal flow rate"],
    "Speed": ["rpm", "speed", "rated speed"],
    "Voltage": ["voltage", "voltage rating"],
    "Power": ["power", "power rating"],
    "Material": ["material", "body material", "construction material"],
    "Temperature": ["temperature", "operating temperature", "temperature range"],
    "Weight": ["weight", "net weight", "shipping weight"],
    "Dimensions": ["dimensions", "dimension", "product dimensions"],
    "Certification": ["certification", "certifications", "certified"],
    "Brand": ["brand", "e1_brand", "unilog_brand", "unihack_brand", "dib_brand"],
    "Manufacturer Part Number": ["mfg_part_num", "mfg_part_number", "manufacturer part number"],
    "Part Description": ["part_desc", "part_description", "description", "product_description"],
    "Part Manufacturer": ["part_manuf", "part_manufacturer", "manufacturer"],
    "Bore Diameter": ["bore_diameter", "bore diameter"],
    "Stroke": ["stroke"],
    "Rod Diameter": ["rod_diameter", "rod diameter"],
    "Operating Pressure": ["operating_pressure", "operating pressure"],
    "Connection Size": ["connection_size", "connection size"],
    "Fluid Type": ["fluid_type", "fluid type"],
    "Power": ["power"],
    "Current": ["current", "current rating"],
    "Frequency": ["frequency", "frequency rating"],
    "Efficiency": ["efficiency"],
    "Torque": ["torque"],
    "Ratio": ["ratio", "gear ratio"],
    "Filtration Rating": ["filtration_rating", "filtration rating", "filter rating"],
    "Filter Media": ["filter_media", "filter media"],
    "Pressure Drop": ["pressure_drop", "pressure drop"],
    "Valve Type": ["valve_type", "valve type"],
    "Application": ["application", "applications", "use case"],
    "Domain": ["domain", "industry", "industry domain"],
}

# Expected delivery fields that should be retained as generic attributes when present.
GENERIC_SKIP = {
    "mfr url", "ref url 1", "ref url 2", "ref url 3", "ref url 4", "ref url 5",
    "sku - my_part_number", "image", "actual image (yes/no)", "part image",
}

def clean_key(value):
    return re.sub(r"[\s_\-]+", " ", str(value).strip().lower())


def find_value(row, aliases):
    normalized = {
        clean_key(key): value
        for key, value in row.items()
    }
    for alias in aliases:
        value = normalized.get(clean_key(alias))
        if value not in (None, ""):
            return str(value).strip()
    return None


def _display_attribute_name(header):
    """Convert a source header to the canonical attribute label used by INDUSIQ."""
    cleaned = clean_key(header)
    for canonical, aliases in ATTRIBUTE_ALIASES.items():
        if cleaned in {clean_key(a) for a in aliases}:
            return clean_attribute_name(canonical)
    return clean_attribute_name(str(header).strip())


def _row_source_text(row):
    parts = []
    for key, value in row.items():
        if value in (None, ""):
            continue
        parts.append(f"{key}: {value}")
    return "\n".join(parts)


def _infer_category(row, product_name=None):
    direct = find_value(row, FIELD_ALIASES["category"])
    if direct:
        return direct
    text = " ".join(str(row.get(k, "") or "") for k in row).lower()
    name = str(product_name or "").lower()
    text = f"{name} {text}"
    hints = [
        ("hydraulic pump", ["hydraulic pump", "pump"]),
        ("hydraulic cylinder", ["hydraulic cylinder", "cylinder"]),
        ("pressure valve", ["pressure valve", "valve"]),
        ("bearing", ["bearing"]),
        ("electric motor", ["electric motor", "motor"]),
        ("industrial filter", ["industrial filter", "filter"]),
        ("gearbox", ["gearbox", "gear box"]),
    ]
    for category, words in hints:
        if any(word in text for word in words):
            return category.title()
    return None


def _display_attribute_name(header):
    """Convert a source header to the canonical attribute label used by INDUSIQ."""
    cleaned = clean_key(header)
    for canonical, aliases in ATTRIBUTE_ALIASES.items():
        if cleaned in {clean_key(a) for a in aliases}:
            return clean_attribute_name(canonical)
    return clean_attribute_name(str(header).strip())


def _row_source_text(row):
    parts = []
    for key, value in row.items():
        if value in (None, ""):
            continue
        parts.append(f"{key}: {value}")
    return "\n".join(parts)


def _infer_category(row, product_name=None):
    direct = find_value(row, FIELD_ALIASES["category"])
    if direct:
        return direct
    text = " ".join(str(row.get(k, "") or "") for k in row).lower()
    name = str(product_name or "").lower()
    text = f"{name} {text}"
    hints = [
        ("hydraulic pump", ["hydraulic pump", "pump"]),
        ("hydraulic cylinder", ["hydraulic cylinder", "cylinder"]),
        ("pressure valve", ["pressure valve", "valve"]),
        ("bearing", ["bearing"]),
        ("electric motor", ["electric motor", "motor"]),
        ("industrial filter", ["industrial filter", "filter"]),
        ("gearbox", ["gearbox", "gear box"]),
    ]
    for category, words in hints:
        if any(word in text for word in words):
            return category.title()
    return None


def _display_attribute_name(header):
    """Convert a source header to the canonical attribute label used by INDUSIQ."""
    cleaned = clean_key(header)
    for canonical, aliases in ATTRIBUTE_ALIASES.items():
        if cleaned in {clean_key(a) for a in aliases}:
            return clean_attribute_name(canonical)
    return clean_attribute_name(str(header).strip())


def _row_source_text(row):
    parts = []
    for key, value in row.items():
        if value in (None, ""):
            continue
        parts.append(f"{key}: {value}")
    return "\n".join(parts)


def _infer_category(row, product_name=None):
    direct = find_value(row, FIELD_ALIASES["category"])
    if direct:
        return direct
    text = " ".join(str(row.get(k, "") or "") for k in row).lower()
    name = str(product_name or "").lower()
    text = f"{name} {text}"
    hints = [
        ("hydraulic pump", ["hydraulic pump", "pump"]),
        ("hydraulic cylinder", ["hydraulic cylinder", "cylinder"]),
        ("pressure valve", ["pressure valve", "valve"]),
        ("bearing", ["bearing"]),
        ("electric motor", ["electric motor", "motor"]),
        ("industrial filter", ["industrial filter", "filter"]),
        ("gearbox", ["gearbox", "gear box"]),
    ]
    for category, words in hints:
        if any(word in text for word in words):
            return category.title()
    return None


def row_to_product(row):
    product_name = find_value(row, FIELD_ALIASES["product_name"])
    product = {
        "product_name": product_name,
        "sku": find_value(row, FIELD_ALIASES["sku"]),
        "manufacturer": find_value(row, FIELD_ALIASES["manufacturer"]),
        "model": find_value(row, FIELD_ALIASES["model"]),
        "category": _infer_category(row, product_name),
        "description": product_name,
        "attributes": [],
        "_source_text": _row_source_text(row),
    }

    added = set()
    # First use semantic aliases so completeness gets canonical names.
    for attribute_name, aliases in ATTRIBUTE_ALIASES.items():
        value = find_value(row, aliases)
        canonical = clean_attribute_name(attribute_name)
        if value and canonical not in added:
            product["attributes"].append({"name": canonical, "value": value})
            added.add(canonical)

    # Retain other populated source columns as attributes. This is critical for
    # the Unihack delivery schema, which contains many technical fields.
    for key, value in row.items():
        if value in (None, ""):
            continue
        key_text = clean_key(key)
        if key_text in GENERIC_SKIP:
            continue
        if key_text in {clean_key(x) for aliases in FIELD_ALIASES.values() for x in aliases}:
            continue
        name = _display_attribute_name(key)
        if not name or name in added:
            continue
        product["attributes"].append({"name": name, "value": str(value).strip()})
        added.add(name)

    return product


def extract_csv(file_path):
    products = []

    # Industrial CSV exports can contain BOMs and occasional mixed quoting.
    # utf-8-sig removes a UTF-8 BOM from the first header automatically.
    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
        sample = file.read(8192)
        file.seek(0)

        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\\t|")
        except csv.Error:
            dialect = csv.excel

        reader = csv.DictReader(file, dialect=dialect)

        for row in reader:
            if not row:
                continue

            product = row_to_product(row)

            # A valid industrial catalog row normally has at least a
            # manufacturer part number or a part description.
            if (
                product["product_name"]
                or product["model"]
                or product["sku"]
            ):
                products.append(product)

    return products


def extract_xlsx(file_path):
    workbook = load_workbook(file_path, data_only=True)
    worksheet = workbook.active
    rows = list(worksheet.iter_rows(values_only=True))
    if not rows:
        return []

    headers = [
        str(value).strip() if value is not None else ""
        for value in rows[0]
    ]
    products = []
    for values in rows[1:]:
        row = dict(zip(headers, values))
        product = row_to_product(row)
        if product["product_name"] or product["model"] or product["sku"]:
            products.append(product)
    return products


def _flatten_json_item(item):
    if not isinstance(item, dict):
        return {}

    flattened = dict(item)
    for key in ("specifications", "attributes", "technical_attributes"):
        nested = item.get(key)
        if isinstance(nested, dict):
            flattened.update(nested)
    return flattened


def extract_json(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        if data.get("products") is not None:
            items = data.get("products") or []
        elif data.get("items") is not None:
            items = data.get("items") or []
        elif data.get("catalog") is not None:
            items = data.get("catalog") or []
        elif any(
            key in data
            for key in ("product_name", "name", "model", "sku")
        ):
            items = [data]
        else:
            items = []
    else:
        items = []

    products = []
    for item in items:
        flattened = _flatten_json_item(item)
        if "product_name" not in flattened and "name" in flattened:
            flattened["product_name"] = flattened["name"]
        product = row_to_product(flattened)
        if product["product_name"] or product["model"] or product["sku"]:
            products.append(product)
    return products


def extract_xml(file_path):
    tree = ET.parse(file_path)
    root = tree.getroot()
    products = []

    product_nodes = root.findall(".//product")
    if not product_nodes and root.tag.lower() == "product":
        product_nodes = [root]

    for element in product_nodes:
        row = {}
        for child in element.iter():
            if child is element:
                continue
            if child.text and child.text.strip():
                row[child.tag] = child.text.strip()
        if "product_name" not in row and "name" in row:
            row["product_name"] = row["name"]
        product = row_to_product(row)
        if product["product_name"] or product["model"] or product["sku"]:
            products.append(product)

    return products


def _txt_to_row(content):
    row = {}
    first_text = None

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Remove common markdown emphasis.
        line = re.sub(r"[*_`#]", "", line).strip()

        if ":" in line:
            key, value = line.split(":", 1)
            row[key.strip()] = value.strip()
        elif first_text is None:
            first_text = line

    if first_text and "product_name" not in row:
        row["product_name"] = first_text

    return row


def extract_txt_content(content):
    row = _txt_to_row(content)
    return [row_to_product(row)] if (
        row.get("product_name")
        or row.get("Model")
        or row.get("SKU")
    ) else []


def extract_txt(file_path):
    return extract_txt_content(
        Path(file_path).read_text(encoding="utf-8")
    )


def extract_structured_products(file_path):
    extension = Path(file_path).suffix.lower()

    if extension == ".csv":
        return extract_csv(file_path)
    if extension in {".xlsx", ".xls"}:
        return extract_xlsx(file_path)
    if extension == ".json":
        return extract_json(file_path)
    if extension == ".xml":
        return extract_xml(file_path)
    if extension in {".txt", ".md"}:
        return extract_txt(file_path)

    return None