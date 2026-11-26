import csv
import io
import json
import re
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

from schemas.product import Product


# ============================================================
# UNIHACK DELIVERY FORMAT
# ============================================================
# These headers are the exact 252 headers from:
# "Unihack_ Expected Output - Delivery Format.csv"
#
# Do not rename, remove, or reorder them.
# Missing information is exported as an empty value rather than invented.
# ============================================================

EXPECTED_OUTPUT_HEADERS = ['MFR URL', 'Ref URL 1', 'Ref URL 2', 'Ref URL 3', 'Ref URL 4', 'Ref URL 5', 'PART_NUMBER', 'Dept', 'Class', 'Fine', 'SKU - MY_PART_NUMBER', 'Mfg_Part_Num', 'Part_Desc', 'E1_Brand', 'Unilog_Brand', 'DIB_Brand', 'Part_Manuf', 'MANUFACTURER_NAME', 'BRAND_NAME', 'TRADE_NAME', 'MANUFACTURER_PART_NUMBER', 'ALTERNATE_PART_NUMBER', 'Classpath', 'MOBILE_DESC', 'INVOICE_DESC', 'SHORT_DESC', 'LONG_DESC1', 'RETAIL_DESC', 'MARKETING_DESCRIPTION', 'ITEM_FEATURES_1', 'ITEM_FEATURES_2', 'ITEM_FEATURES_3', 'ITEM_FEATURES_4', 'ITEM_FEATURES_5', 'ITEM_FEATURES_6', 'ITEM_FEATURES_7', 'ITEM_FEATURES_8', 'ITEM_FEATURES_9', 'ITEM_FEATURES_10', 'ITEM_FEATURES_11', 'ITEM_FEATURES_12', 'ITEM_FEATURES_13', 'ITEM_FEATURES_14', 'ITEM_FEATURES_15', 'ITEM_FEATURES_16', 'ITEM_FEATURES_17', 'ITEM_FEATURES_18', 'ITEM_FEATURES_19', 'ITEM_FEATURES_20', 'With', 'Standard/Approvals', 'Prop 65', 'Application', 'Includes', 'Product Name', 'ATTRIBUTE_LABEL 1', 'ATTRIBUTE_VALUE 1', 'ATTRIBUTE_UOM 1', 'ATTRIBUTE_LABEL 2', 'ATTRIBUTE_VALUE 2', 'ATTRIBUTE_UOM 2', 'ATTRIBUTE_LABEL 3', 'ATTRIBUTE_VALUE 3', 'ATTRIBUTE_UOM 3', 'ATTRIBUTE_LABEL 4', 'ATTRIBUTE_VALUE 4', 'ATTRIBUTE_UOM 4', 'ATTRIBUTE_LABEL 5', 'ATTRIBUTE_VALUE 5', 'ATTRIBUTE_UOM 5', 'ATTRIBUTE_LABEL 6', 'ATTRIBUTE_VALUE 6', 'ATTRIBUTE_UOM 6', 'ATTRIBUTE_LABEL 7', 'ATTRIBUTE_VALUE 7', 'ATTRIBUTE_UOM 7', 'ATTRIBUTE_LABEL 8', 'ATTRIBUTE_VALUE 8', 'ATTRIBUTE_UOM 8', 'ATTRIBUTE_LABEL 9', 'ATTRIBUTE_VALUE 9', 'ATTRIBUTE_UOM 9', 'ATTRIBUTE_LABEL 10', 'ATTRIBUTE_VALUE 10', 'ATTRIBUTE_UOM 10', 'ATTRIBUTE_LABEL 11', 'ATTRIBUTE_VALUE 11', 'ATTRIBUTE_UOM 11', 'ATTRIBUTE_LABEL 12', 'ATTRIBUTE_VALUE 12', 'ATTRIBUTE_UOM 12', 'ATTRIBUTE_LABEL 13', 'ATTRIBUTE_VALUE 13', 'ATTRIBUTE_UOM 13', 'ATTRIBUTE_LABEL 14', 'ATTRIBUTE_VALUE 14', 'ATTRIBUTE_UOM 14', 'ATTRIBUTE_LABEL 15', 'ATTRIBUTE_VALUE 15', 'ATTRIBUTE_UOM 15', 'ATTRIBUTE_LABEL 16', 'ATTRIBUTE_VALUE 16', 'ATTRIBUTE_UOM 16', 'ATTRIBUTE_LABEL 17', 'ATTRIBUTE_VALUE 17', 'ATTRIBUTE_UOM 17', 'ATTRIBUTE_LABEL 18', 'ATTRIBUTE_VALUE 18', 'ATTRIBUTE_UOM 18', 'ATTRIBUTE_LABEL 19', 'ATTRIBUTE_VALUE 19', 'ATTRIBUTE_UOM 19', 'ATTRIBUTE_LABEL 20', 'ATTRIBUTE_VALUE 20', 'ATTRIBUTE_UOM 20', 'ATTRIBUTE_LABEL 21', 'ATTRIBUTE_VALUE 21', 'ATTRIBUTE_UOM 21', 'ATTRIBUTE_LABEL 22', 'ATTRIBUTE_VALUE 22', 'ATTRIBUTE_UOM 22', 'ATTRIBUTE_LABEL 23', 'ATTRIBUTE_VALUE 23', 'ATTRIBUTE_UOM 23', 'ATTRIBUTE_LABEL 24', 'ATTRIBUTE_VALUE 24', 'ATTRIBUTE_UOM 24', 'ATTRIBUTE_LABEL 25', 'ATTRIBUTE_VALUE 25', 'ATTRIBUTE_UOM 25', 'ATTRIBUTE_LABEL 26', 'ATTRIBUTE_VALUE 26', 'ATTRIBUTE_UOM 26', 'ATTRIBUTE_LABEL 27', 'ATTRIBUTE_VALUE 27', 'ATTRIBUTE_UOM 27', 'ATTRIBUTE_LABEL 28', 'ATTRIBUTE_VALUE 28', 'ATTRIBUTE_UOM 28', 'ATTRIBUTE_LABEL 29', 'ATTRIBUTE_VALUE 29', 'ATTRIBUTE_UOM 29', 'ATTRIBUTE_LABEL 30', 'ATTRIBUTE_VALUE 30', 'ATTRIBUTE_UOM 30', 'ATTRIBUTE_LABEL 31', 'ATTRIBUTE_VALUE 31', 'ATTRIBUTE_UOM 31', 'ATTRIBUTE_LABEL 32', 'ATTRIBUTE_VALUE 32', 'ATTRIBUTE_UOM 32', 'ATTRIBUTE_LABEL 33', 'ATTRIBUTE_VALUE 33', 'ATTRIBUTE_UOM 33', 'ATTRIBUTE_LABEL 34', 'ATTRIBUTE_VALUE 34', 'ATTRIBUTE_UOM 34', 'ATTRIBUTE_LABEL 35', 'ATTRIBUTE_VALUE 35', 'ATTRIBUTE_UOM 35', 'ATTRIBUTE_LABEL 36', 'ATTRIBUTE_VALUE 36', 'ATTRIBUTE_UOM 36', 'ATTRIBUTE_LABEL 37', 'ATTRIBUTE_VALUE 37', 'ATTRIBUTE_UOM 37', 'ATTRIBUTE_LABEL 38', 'ATTRIBUTE_VALUE 38', 'ATTRIBUTE_UOM 38', 'ATTRIBUTE_LABEL 39', 'ATTRIBUTE_VALUE 39', 'ATTRIBUTE_UOM 39', 'ATTRIBUTE_LABEL 40', 'ATTRIBUTE_VALUE 40', 'ATTRIBUTE_UOM 40', 'ATTRIBUTE_LABEL 41', 'ATTRIBUTE_VALUE 41', 'ATTRIBUTE_UOM 41', 'ATTRIBUTE_LABEL 42', 'ATTRIBUTE_VALUE 42', 'ATTRIBUTE_UOM 42', 'ATTRIBUTE_LABEL 43', 'ATTRIBUTE_VALUE 43', 'ATTRIBUTE_UOM 43', 'ATTRIBUTE_LABEL 44', 'ATTRIBUTE_VALUE 44', 'ATTRIBUTE_UOM 44', 'ATTRIBUTE_LABEL 45', 'ATTRIBUTE_VALUE 45', 'ATTRIBUTE_UOM 45', 'ATTRIBUTE_LABEL 46', 'ATTRIBUTE_VALUE 46', 'ATTRIBUTE_UOM 46', 'ATTRIBUTE_LABEL 47', 'ATTRIBUTE_VALUE 47', 'ATTRIBUTE_UOM 47', 'ATTRIBUTE_LABEL 48', 'ATTRIBUTE_VALUE 48', 'ATTRIBUTE_UOM 48', 'ATTRIBUTE_LABEL 49', 'ATTRIBUTE_VALUE 49', 'ATTRIBUTE_UOM 49', 'ATTRIBUTE_LABEL 50', 'ATTRIBUTE_VALUE 50', 'ATTRIBUTE_UOM 50', 'UPC', 'EAN', 'GTIN', 'UNSPSC', 'Warranty', 'List Price', 'Selling Qty', 'Selling UOM', 'Standard Packaging Information', 'LENGTH', 'LENGTH_UOM', 'HEIGHT', 'HEIGHT_UOM', 'WIDTH', 'WIDTH_UOM', 'WEIGHT', 'WEIGHT_UOM', 'VOLUME', 'VOLUME_UOM', 'Product Image', 'Alternate Image 1', 'Alternate Image 2', 'Alternate Image 3', 'Alternate Image 4', 'SDS', 'SDS_1', 'Warranty Information', 'Catalog', 'Specification Sheet', 'Instruction/Installation Manual', 'Service Manual', 'Owners/User Manual', 'Line Drawing', 'MTR', 'RoHS', 'Full Engineering Drawing', 'Energy Star Guide', 'Technical Bulletin', 'Submittal', 'Compatibility Chart', 'Size Chart', 'Product Label/Insert', 'Video Link', 'Video Link 1', 'Country Of Origin', 'Discontinued', 'Actual Image (Yes/No)']


def _safe_dump(value):
    """Convert Pydantic models / dicts into plain Python data safely."""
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

    return {}


def _text(value):
    if value is None:
        return ""
    if isinstance(value, (list, tuple, set)):
        return ", ".join(str(v) for v in value if v not in (None, ""))
    if isinstance(value, dict):
        return ""
    return str(value)


def _norm(value):
    return re.sub(
        r"[^a-z0-9]+",
        "",
        _text(value).lower(),
    )


def _product_attributes(product):
    """
    Return attributes as a normalized list of dictionaries.

    The Product model stores dynamic technical information in attributes[],
    so the exporter can remain schema-flexible instead of hardcoding only
    the sample dataset's attribute names.
    """
    result = []

    for attribute in getattr(product, "attributes", []) or []:
        item = _safe_dump(attribute)
        if not item:
            continue

        name = _text(item.get("name")).strip()
        value = item.get("value")
        unit = item.get("unit")

        if not name:
            continue

        result.append(
            {
                "name": name,
                "value": _text(value),
                "unit": _text(unit),
                "normalized_name": _norm(name),
            }
        )

    return result


def _attribute_lookup(product):
    lookup = {}

    for item in _product_attributes(product):
        key = item["normalized_name"]

        if key and key not in lookup:
            lookup[key] = item

    return lookup


def _find_attribute(product, *names):
    """
    Find an attribute by normalized name.

    Exact normalized matches are preferred. A conservative substring
    fallback handles common names such as "Product Length" vs "Length".
    """
    lookup = _attribute_lookup(product)

    for name in names:
        key = _norm(name)

        if key in lookup:
            return lookup[key]

    for name in names:
        key = _norm(name)
        if not key:
            continue

        for existing_key, item in lookup.items():
            if (
                key in existing_key
                or existing_key in key
            ):
                return item

    return None


def _attribute_value(product, *names):
    item = _find_attribute(product, *names)
    return item["value"] if item else ""


def _attribute_unit(product, *names):
    item = _find_attribute(product, *names)
    return item["unit"] if item else ""


def _source_metadata(product):
    metadata = getattr(product, "source_metadata", []) or []

    if not metadata:
        return {}

    first = _safe_dump(metadata[0])

    return first if isinstance(first, dict) else {}


def _metadata_value(product, *keys):
    """
    Read a value from source metadata when a connector/parser preserved it.

    This lets the exporter use future richer ingestion metadata without
    changing the export schema.
    """
    metadata = _source_metadata(product)

    containers = [
        metadata,
        metadata.get("metadata", {})
        if isinstance(metadata.get("metadata", {}), dict)
        else {},
    ]

    normalized_keys = {_norm(key) for key in keys}

    for container in containers:
        for key, value in container.items():
            if _norm(key) in normalized_keys:
                return _text(value)

    return ""


def _first_nonempty(*values):
    for value in values:
        if value not in (None, ""):
            text = _text(value)
            if text:
                return text
    return ""


def _product_row(product: Product) -> dict:
    """
    Convert one unified INDUSIQ Product into the exact 252-column delivery
    format.

    The mapper is intentionally dynamic:
    - core Product fields populate identity/description fields;
    - matching attributes populate named delivery fields;
    - the first 50 remaining attributes populate the 50 LABEL/VALUE/UOM
      triplets;
    - unavailable fields remain blank.
    """
    row = {header: "" for header in EXPECTED_OUTPUT_HEADERS}

    sku = _text(getattr(product, "sku", ""))
    name = _text(getattr(product, "product_name", ""))
    manufacturer = _text(getattr(product, "manufacturer", ""))
    model = _text(getattr(product, "model", ""))
    category = _text(getattr(product, "category", ""))
    description = _text(getattr(product, "description", ""))

    # ------------------------------------------------------------
    # Core identity / description
    # ------------------------------------------------------------
    row["PART_NUMBER"] = _first_nonempty(
        sku,
        _metadata_value(product, "PART_NUMBER"),
    )
    row["Mfg_Part_Num"] = _first_nonempty(
        sku,
        _metadata_value(product, "Mfg_Part_Num"),
    )
    row["SKU - MY_PART_NUMBER"] = sku
    row["MANUFACTURER_PART_NUMBER"] = sku

    row["Product Name"] = name
    row["Part_Desc"] = _first_nonempty(name, description)
    row["MOBILE_DESC"] = _first_nonempty(name, description)
    row["SHORT_DESC"] = _first_nonempty(name, description)
    row["LONG_DESC1"] = description
    row["RETAIL_DESC"] = _first_nonempty(name, description)
    row["MARKETING_DESCRIPTION"] = description

    row["Part_Manuf"] = manufacturer
    row["MANUFACTURER_NAME"] = manufacturer

    # Category is retained in the delivery taxonomy fields when the
    # corresponding values are not available as more granular attributes.
    row["Dept"] = _first_nonempty(
        _attribute_value(product, "Dept", "Department")
    )
    row["Class"] = _first_nonempty(
        _attribute_value(product, "Class", "Product Class")
    )
    row["Fine"] = _first_nonempty(
        _attribute_value(product, "Fine", "Fine Class")
    )
    row["Classpath"] = _first_nonempty(
        _attribute_value(product, "Classpath", "Category Path"),
        category,
    )

    # ------------------------------------------------------------
    # Brands / trade names
    # ------------------------------------------------------------
    row["E1_Brand"] = _attribute_value(
        product, "E1 Brand", "Brand", "Brand Name"
    )
    row["Unilog_Brand"] = _attribute_value(
        product, "Unilog Brand", "Brand", "Brand Name"
    )
    row["DIB_Brand"] = _attribute_value(
        product, "DIB Brand", "Brand", "Brand Name"
    )
    row["BRAND_NAME"] = _first_nonempty(
        _attribute_value(product, "Brand Name", "Brand"),
        row["E1_Brand"],
        row["Unilog_Brand"],
        row["DIB_Brand"],
    )
    row["TRADE_NAME"] = _attribute_value(
        product, "Trade Name", "Trade"
    )

    # ------------------------------------------------------------
    # Common commerce / reference fields
    # ------------------------------------------------------------
    known_attribute_map = {
        "MFR URL": ("MFR URL", "Manufacturer URL", "Manufacturer Website"),
        "UPC": ("UPC",),
        "EAN": ("EAN",),
        "GTIN": ("GTIN",),
        "UNSPSC": ("UNSPSC", "UNSPSC Code"),
        "Warranty": ("Warranty", "Warranty Period"),
        "List Price": ("List Price", "Price", "MSRP"),
        "Selling Qty": ("Selling Qty", "Quantity"),
        "Selling UOM": ("Selling UOM", "Sales UOM"),
        "Standard Packaging Information": (
            "Standard Packaging Information",
            "Packaging",
            "Package Information",
        ),
        "Country Of Origin": (
            "Country Of Origin",
            "Country of Origin",
            "Origin",
        ),
        "Discontinued": ("Discontinued",),
        "Actual Image (Yes/No)": (
            "Actual Image (Yes/No)",
            "Actual Image",
        ),
    }

    for header, aliases in known_attribute_map.items():
        row[header] = _first_nonempty(
            _attribute_value(product, *aliases),
            _metadata_value(product, header, *aliases),
        )

    # References.
    row["MFR URL"] = _first_nonempty(
        row["MFR URL"],
        _metadata_value(
            product,
            "MFR URL",
            "Manufacturer URL",
            "manufacturer_url",
        ),
    )

    for i in range(1, 6):
        row[f"Ref URL {i}"] = _first_nonempty(
            _attribute_value(
                product,
                f"Ref URL {i}",
                f"Reference URL {i}",
            ),
            _metadata_value(
                product,
                f"Ref URL {i}",
                f"Reference URL {i}",
            ),
        )

    # ------------------------------------------------------------
    # Description / feature fields
    # ------------------------------------------------------------
    row["With"] = _attribute_value(product, "With")
    row["Standard/Approvals"] = _attribute_value(
        product, "Standard/Approvals", "Standards", "Approvals"
    )
    row["Prop 65"] = _attribute_value(product, "Prop 65", "Prop65")
    row["Application"] = _attribute_value(product, "Application", "Applications")
    row["Includes"] = _attribute_value(product, "Includes", "Included")

    for i in range(1, 21):
        row[f"ITEM_FEATURES_{i}"] = _first_nonempty(
            _attribute_value(
                product,
                f"Item Features {i}",
                f"ITEM_FEATURES_{i}",
                f"Feature {i}",
            ),
        )

    # ------------------------------------------------------------
    # 50 dynamic attribute triplets
    # ------------------------------------------------------------
    attributes = _product_attributes(product)

    # Avoid duplicating the same attribute under multiple triplets.
    for index, attribute in enumerate(attributes[:50], start=1):
        row[f"ATTRIBUTE_LABEL {index}"] = attribute["name"]
        row[f"ATTRIBUTE_VALUE {index}"] = attribute["value"]
        row[f"ATTRIBUTE_UOM {index}"] = attribute["unit"]

    # ------------------------------------------------------------
    # Measurement fields
    # ------------------------------------------------------------
    measurement_aliases = {
        "LENGTH": ("Length", "Product Length"),
        "HEIGHT": ("Height", "Product Height"),
        "WIDTH": ("Width", "Product Width"),
        "WEIGHT": ("Weight", "Product Weight"),
        "VOLUME": ("Volume", "Product Volume"),
    }

    for value_header, aliases in measurement_aliases.items():
        row[value_header] = _attribute_value(product, *aliases)
        row[f"{value_header}_UOM"] = _attribute_unit(
            product,
            *aliases,
        )

    # If the attribute itself contains a unit but the dedicated UOM field
    # was not populated, use the attribute's unit.
    for value_header, aliases in measurement_aliases.items():
        if not row[f"{value_header}_UOM"]:
            row[f"{value_header}_UOM"] = _metadata_value(
                product,
                f"{value_header}_UOM",
            )

    # ------------------------------------------------------------
    # Documents / media
    # ------------------------------------------------------------
    document_aliases = {
        "Product Image": ("Product Image", "Image", "Image URL"),
        "Alternate Image 1": ("Alternate Image 1",),
        "Alternate Image 2": ("Alternate Image 2",),
        "Alternate Image 3": ("Alternate Image 3",),
        "Alternate Image 4": ("Alternate Image 4",),
        "SDS": ("SDS", "Safety Data Sheet"),
        "SDS_1": ("SDS_1", "Safety Data Sheet 1"),
        "Warranty Information": ("Warranty Information",),
        "Catalog": ("Catalog",),
        "Specification Sheet": (
            "Specification Sheet",
            "Spec Sheet",
        ),
        "Instruction/Installation Manual": (
            "Instruction/Installation Manual",
            "Installation Manual",
            "Instruction Manual",
        ),
        "Service Manual": ("Service Manual",),
        "Owners/User Manual": (
            "Owners/User Manual",
            "Owner Manual",
            "User Manual",
        ),
        "Line Drawing": ("Line Drawing",),
        "MTR": ("MTR",),
        "RoHS": ("RoHS",),
        "Full Engineering Drawing": (
            "Full Engineering Drawing",
            "Engineering Drawing",
        ),
        "Energy Star Guide": ("Energy Star Guide", "Energy Star"),
        "Technical Bulletin": ("Technical Bulletin",),
        "Submittal": ("Submittal",),
        "Compatibility Chart": ("Compatibility Chart",),
        "Size Chart": ("Size Chart",),
        "Product Label/Insert": (
            "Product Label/Insert",
            "Product Label",
        ),
        "Video Link": ("Video Link",),
        "Video Link 1": ("Video Link 1",),
    }

    for header, aliases in document_aliases.items():
        row[header] = _first_nonempty(
            _attribute_value(product, *aliases),
            _metadata_value(product, header, *aliases),
        )

    # ------------------------------------------------------------
    # Final safety: guarantee the exact header set and order.
    # ------------------------------------------------------------
    return {
        header: _text(row.get(header, ""))
        for header in EXPECTED_OUTPUT_HEADERS
    }


# ============================================================
# JSON EXPORT — preserve existing INDUSIQ JSON behavior
# ============================================================

def catalog_payload(products: list[Product]) -> list[dict]:
    payload = []

    for product in products:
        product_data = _safe_dump(product)

        validation_issues = (
            getattr(product, "validation_issues", [])
            or []
        )

        missing_fields = []

        for issue in validation_issues:
            issue_dict = _safe_dump(issue)

            if (
                issue_dict.get("code")
                == "MISSING_REQUIRED_ATTRIBUTE"
            ):
                missing_fields.append(
                    issue_dict.get("attribute")
                )

        product_data["commerce_readiness"] = {
            "ready": (
                not getattr(product, "needs_review", False)
                and float(
                    getattr(product, "completeness_score", 0.0)
                    or 0.0
                ) >= 90
            ),
            "missing_fields": missing_fields,
            "review_required": getattr(
                product,
                "needs_review",
                False,
            ),
        }

        payload.append(product_data)

    return payload


def export_json(
    products,
    path="data/outputs/catalog.json",
):
    Path(path).parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with open(
        path,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            catalog_payload(products),
            file,
            indent=2,
            ensure_ascii=False,
        )


def json_bytes(products) -> bytes:
    return json.dumps(
        catalog_payload(products),
        indent=2,
        ensure_ascii=False,
    ).encode("utf-8")


# ============================================================
# EXPECTED OUTPUT CSV
# ============================================================

def export_csv(
    products,
    path="data/outputs/INDUSIQ_commerce_catalog.csv",
):
    """
    Export the catalog in the exact Unihack delivery format.

    The output always contains all 252 required headers, even when some
    individual products do not have values for a field.
    """
    Path(path).parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    rows = [
        _product_row(product)
        for product in (products or [])
    ]

    with open(
        path,
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=EXPECTED_OUTPUT_HEADERS,
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(rows)


def csv_bytes(products) -> bytes:
    """
    Streamlit download payload using the exact 252-column delivery schema.
    """
    rows = [
        _product_row(product)
        for product in (products or [])
    ]

    buffer = io.StringIO(
        newline=""
    )

    writer = csv.DictWriter(
        buffer,
        fieldnames=EXPECTED_OUTPUT_HEADERS,
        extrasaction="ignore",
    )

    writer.writeheader()
    writer.writerows(rows)

    return buffer.getvalue().encode(
        "utf-8-sig"
    )


def expected_output_headers() -> list[str]:
    """Expose the immutable delivery header list to tests/UI."""
    return list(EXPECTED_OUTPUT_HEADERS)


# ============================================================
# XLSX EXPORT
# ============================================================

def export_xlsx(
    products,
    path="data/outputs/INDUSIQ_commerce_catalog.xlsx",
):
    """
    Export the exact same 252-column Unihack delivery schema to XLSX.

    This keeps the competition delivery format identical to CSV while
    making the result easier to inspect and present.
    """
    Path(path).parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Commerce Catalog"

    # Header row
    for column_index, header in enumerate(
        EXPECTED_OUTPUT_HEADERS,
        start=1,
    ):
        cell = sheet.cell(
            row=1,
            column=column_index,
            value=header,
        )
        cell.font = Font(
            bold=True,
            color="FFFFFF",
        )
        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="1F4E78",
        )
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

    # Data rows
    for row_index, product in enumerate(
        products or [],
        start=2,
    ):
        row = _product_row(product)

        for column_index, header in enumerate(
            EXPECTED_OUTPUT_HEADERS,
            start=1,
        ):
            cell = sheet.cell(
                row=row_index,
                column=column_index,
                value=row.get(header, ""),
            )
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    sheet.row_dimensions[1].height = 35

    # Reasonable widths without making the workbook enormous.
    for column_index, header in enumerate(
        EXPECTED_OUTPUT_HEADERS,
        start=1,
    ):
        width = min(
            max(len(header) + 2, 12),
            32,
        )
        sheet.column_dimensions[
            get_column_letter(column_index)
        ].width = width

    workbook.save(path)


def xlsx_bytes(products) -> bytes:
    """
    Return the XLSX workbook as bytes for Streamlit's download_button.
    """
    from io import BytesIO

    output = BytesIO()

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Commerce Catalog"

    for column_index, header in enumerate(
        EXPECTED_OUTPUT_HEADERS,
        start=1,
    ):
        cell = sheet.cell(
            row=1,
            column=column_index,
            value=header,
        )
        cell.font = Font(
            bold=True,
            color="FFFFFF",
        )
        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="1F4E78",
        )
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

    for row_index, product in enumerate(
        products or [],
        start=2,
    ):
        row = _product_row(product)

        for column_index, header in enumerate(
            EXPECTED_OUTPUT_HEADERS,
            start=1,
        ):
            cell = sheet.cell(
                row=row_index,
                column=column_index,
                value=row.get(header, ""),
            )
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    sheet.row_dimensions[1].height = 35

    for column_index, header in enumerate(
        EXPECTED_OUTPUT_HEADERS,
        start=1,
    ):
        sheet.column_dimensions[
            get_column_letter(column_index)
        ].width = min(
            max(len(header) + 2, 12),
            32,
        )

    workbook.save(output)
    return output.getvalue()


# ============================================================
# PDF EXPORT
# ============================================================

def _pdf_product_rows(product):
    """
    Create a readable product-level PDF representation.

    PDF is intentionally presentation-oriented rather than a 252-column
    spreadsheet dump. Every available exported field is still represented
    through identity, descriptions, features, and technical attributes.
    """
    row = _product_row(product)

    basic_fields = [
        ("Product Name", row["Product Name"]),
        ("Manufacturer", row["MANUFACTURER_NAME"]),
        ("Brand", row["BRAND_NAME"]),
        ("Manufacturer Part Number", row["MANUFACTURER_PART_NUMBER"]),
        ("SKU / Part Number", row["PART_NUMBER"]),
        ("Category Path", row["Classpath"]),
        ("Short Description", row["SHORT_DESC"]),
        ("Long Description", row["LONG_DESC1"]),
        ("UPC", row["UPC"]),
        ("EAN", row["EAN"]),
        ("GTIN", row["GTIN"]),
        ("UNSPSC", row["UNSPSC"]),
        ("Country of Origin", row["Country Of Origin"]),
    ]

    measurements = [
        ("Length", row["LENGTH"], row["LENGTH_UOM"]),
        ("Height", row["HEIGHT"], row["HEIGHT_UOM"]),
        ("Width", row["WIDTH"], row["WIDTH_UOM"]),
        ("Weight", row["WEIGHT"], row["WEIGHT_UOM"]),
        ("Volume", row["VOLUME"], row["VOLUME_UOM"]),
    ]

    attributes = []
    for index in range(1, 51):
        label = row[f"ATTRIBUTE_LABEL {index}"]
        value = row[f"ATTRIBUTE_VALUE {index}"]
        uom = row[f"ATTRIBUTE_UOM {index}"]

        if label or value:
            attributes.append(
                (
                    label,
                    value,
                    uom,
                )
            )

    features = []
    for index in range(1, 21):
        feature = row[f"ITEM_FEATURES_{index}"]
        if feature:
            features.append(feature)

    return (
        basic_fields,
        measurements,
        attributes,
        features,
    )


def export_pdf(
    products,
    path="data/outputs/INDUSIQ_commerce_catalog.pdf",
):
    """
    Generate a human-readable PDF catalog report.

    Unlike XLSX/CSV, the PDF is optimized for judging, sharing and printing.
    """
    Path(path).parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "IndusiqTitle",
        parent=styles["Title"],
        fontSize=20,
        leading=24,
        alignment=TA_CENTER,
        spaceAfter=8,
    )

    subtitle_style = ParagraphStyle(
        "IndusiqSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        leading=12,
        alignment=TA_CENTER,
        textColor=colors.grey,
        spaceAfter=14,
    )

    heading_style = ParagraphStyle(
        "ProductHeading",
        parent=styles["Heading2"],
        fontSize=14,
        leading=18,
        spaceBefore=4,
        spaceAfter=8,
    )

    body_style = ParagraphStyle(
        "ProductBody",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
    )

    small_style = ParagraphStyle(
        "ProductSmall",
        parent=styles["Normal"],
        fontSize=7.5,
        leading=9,
    )

    document = SimpleDocTemplate(
        path,
        pagesize=A4,
        rightMargin=14 * mm,
        leftMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="INDUSIQ Commerce Catalog",
        author="INDUSIQ",
    )

    story = []

    products = products or []

    story.append(
        Paragraph(
            "INDUSIQ Commerce Catalog",
            title_style,
        )
    )
    story.append(
        Paragraph(
            f"Unified product intelligence report • "
            f"{len(products)} product(s)",
            subtitle_style,
        )
    )

    # Executive summary.
    total = len(products)
    review_count = sum(
        1
        for product in products
        if getattr(product, "needs_review", False)
    )
    conflict_count = sum(
        int(
            getattr(
                product,
                "conflict_count",
                0,
            )
            or 0
        )
        for product in products
    )

    summary_data = [
        ["Metric", "Value"],
        ["Unified Products", str(total)],
        ["Needs Review", str(review_count)],
        ["Detected Conflicts", str(conflict_count)],
    ]

    summary_table = Table(
        summary_data,
        colWidths=[65 * mm, 35 * mm],
    )
    summary_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#1F4E78"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold",
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.grey,
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP",
                ),
                (
                    "FONTNAME",
                    (0, 1),
                    (-1, -1),
                    "Helvetica",
                ),
                (
                    "FONTSIZE",
                    (0, 0),
                    (-1, -1),
                    8,
                ),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [
                        colors.white,
                        colors.HexColor("#F4F7FA"),
                    ],
                ),
            ]
        )
    )

    story.append(summary_table)
    story.append(Spacer(1, 10 * mm))

    # Product-by-product report.
    for product_index, product in enumerate(
        products,
        start=1,
    ):
        (
            basic_fields,
            measurements,
            attributes,
            features,
        ) = _pdf_product_rows(product)

        product_name = _text(
            getattr(
                product,
                "product_name",
                "Unnamed Product",
            )
        )

        story.append(
            Paragraph(
                f"{product_index}. {product_name}",
                heading_style,
            )
        )

        basic_table_data = [
            ["Field", "Value"],
        ]

        for label, value in basic_fields:
            if value:
                basic_table_data.append(
                    [
                        Paragraph(
                            label,
                            small_style,
                        ),
                        Paragraph(
                            _text(value),
                            body_style,
                        ),
                    ]
                )

        if len(basic_table_data) > 1:
            basic_table = Table(
                basic_table_data,
                colWidths=[55 * mm, 125 * mm],
                repeatRows=1,
            )
            basic_table.setStyle(
                TableStyle(
                    [
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, 0),
                            colors.HexColor("#1F4E78"),
                        ),
                        (
                            "TEXTCOLOR",
                            (0, 0),
                            (-1, 0),
                            colors.white,
                        ),
                        (
                            "FONTNAME",
                            (0, 0),
                            (-1, 0),
                            "Helvetica-Bold",
                        ),
                        (
                            "GRID",
                            (0, 0),
                            (-1, -1),
                            0.3,
                            colors.grey,
                        ),
                        (
                            "VALIGN",
                            (0, 0),
                            (-1, -1),
                            "TOP",
                        ),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [
                                colors.white,
                                colors.HexColor("#F7F9FB"),
                            ],
                        ),
                    ]
                )
            )
            story.append(basic_table)
            story.append(Spacer(1, 4 * mm))

        measurement_rows = [
            ["Measurement", "Value", "UOM"],
        ]

        for label, value, uom in measurements:
            if value:
                measurement_rows.append(
                    [
                        label,
                        value,
                        uom,
                    ]
                )

        if len(measurement_rows) > 1:
            story.append(
                Paragraph(
                    "Dimensions & Physical Properties",
                    styles["Heading3"],
                )
            )

            measurement_table = Table(
                measurement_rows,
                colWidths=[60 * mm, 60 * mm, 35 * mm],
                repeatRows=1,
            )
            measurement_table.setStyle(
                TableStyle(
                    [
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, 0),
                            colors.HexColor("#5B7083"),
                        ),
                        (
                            "TEXTCOLOR",
                            (0, 0),
                            (-1, 0),
                            colors.white,
                        ),
                        (
                            "FONTNAME",
                            (0, 0),
                            (-1, 0),
                            "Helvetica-Bold",
                        ),
                        (
                            "GRID",
                            (0, 0),
                            (-1, -1),
                            0.3,
                            colors.grey,
                        ),
                        (
                            "FONTSIZE",
                            (0, 0),
                            (-1, -1),
                            8,
                        ),
                    ]
                )
            )
            story.append(measurement_table)
            story.append(Spacer(1, 4 * mm))

        if attributes:
            story.append(
                Paragraph(
                    "Technical Attributes",
                    styles["Heading3"],
                )
            )

            attribute_rows = [
                ["Attribute", "Value", "UOM"],
            ]

            for label, value, uom in attributes:
                attribute_rows.append(
                    [
                        Paragraph(
                            _text(label),
                            small_style,
                        ),
                        Paragraph(
                            _text(value),
                            small_style,
                        ),
                        Paragraph(
                            _text(uom),
                            small_style,
                        ),
                    ]
                )

            attribute_table = Table(
                attribute_rows,
                colWidths=[55 * mm, 95 * mm, 25 * mm],
                repeatRows=1,
            )
            attribute_table.setStyle(
                TableStyle(
                    [
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, 0),
                            colors.HexColor("#1F4E78"),
                        ),
                        (
                            "TEXTCOLOR",
                            (0, 0),
                            (-1, 0),
                            colors.white,
                        ),
                        (
                            "FONTNAME",
                            (0, 0),
                            (-1, 0),
                            "Helvetica-Bold",
                        ),
                        (
                            "GRID",
                            (0, 0),
                            (-1, -1),
                            0.3,
                            colors.grey,
                        ),
                        (
                            "VALIGN",
                            (0, 0),
                            (-1, -1),
                            "TOP",
                        ),
                        (
                            "FONTSIZE",
                            (0, 0),
                            (-1, -1),
                            7.5,
                        ),
                    ]
                )
            )
            story.append(attribute_table)
            story.append(Spacer(1, 4 * mm))

        if features:
            story.append(
                Paragraph(
                    "Product Features",
                    styles["Heading3"],
                )
            )

            feature_rows = [
                [
                    str(index),
                    Paragraph(
                        _text(feature),
                        small_style,
                    ),
                ]
                for index, feature in enumerate(
                    features,
                    start=1,
                )
            ]

            feature_table = Table(
                [["#", "Feature"]] + feature_rows,
                colWidths=[10 * mm, 165 * mm],
                repeatRows=1,
            )
            feature_table.setStyle(
                TableStyle(
                    [
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, 0),
                            colors.HexColor("#5B7083"),
                        ),
                        (
                            "TEXTCOLOR",
                            (0, 0),
                            (-1, 0),
                            colors.white,
                        ),
                        (
                            "FONTNAME",
                            (0, 0),
                            (-1, 0),
                            "Helvetica-Bold",
                        ),
                        (
                            "GRID",
                            (0, 0),
                            (-1, -1),
                            0.3,
                            colors.grey,
                        ),
                        (
                            "VALIGN",
                            (0, 0),
                            (-1, -1),
                            "TOP",
                        ),
                    ]
                )
            )
            story.append(feature_table)

        if product_index < len(products):
            story.append(PageBreak())

    document.build(story)


def pdf_bytes(products) -> bytes:
    """
    Return the generated PDF as bytes for Streamlit's download_button.
    """
    from io import BytesIO

    output = BytesIO()

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "BytesTitle",
        parent=styles["Title"],
        fontSize=20,
        leading=24,
        alignment=TA_CENTER,
        spaceAfter=8,
    )
    heading_style = ParagraphStyle(
        "BytesHeading",
        parent=styles["Heading2"],
        fontSize=14,
        leading=18,
        spaceAfter=8,
    )
    body_style = ParagraphStyle(
        "BytesBody",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
    )
    small_style = ParagraphStyle(
        "BytesSmall",
        parent=styles["Normal"],
        fontSize=7.5,
        leading=9,
    )

    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=14 * mm,
        leftMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="INDUSIQ Commerce Catalog",
        author="INDUSIQ",
    )

    story = [
        Paragraph(
            "INDUSIQ Commerce Catalog",
            title_style,
        ),
        Paragraph(
            f"Unified product intelligence report • "
            f"{len(products or [])} product(s)",
            body_style,
        ),
        Spacer(1, 6 * mm),
    ]

    for index, product in enumerate(
        products or [],
        start=1,
    ):
        (
            basic_fields,
            measurements,
            attributes,
            features,
        ) = _pdf_product_rows(product)

        name = _text(
            getattr(
                product,
                "product_name",
                "Unnamed Product",
            )
        )

        story.append(
            Paragraph(
                f"{index}. {name}",
                heading_style,
            )
        )

        data = [["Field", "Value"]]

        for label, value in basic_fields:
            if value:
                data.append(
                    [
                        Paragraph(
                            _text(label),
                            small_style,
                        ),
                        Paragraph(
                            _text(value),
                            small_style,
                        ),
                    ]
                )

        if len(data) > 1:
            table = Table(
                data,
                colWidths=[50 * mm, 130 * mm],
                repeatRows=1,
            )
            table.setStyle(
                TableStyle(
                    [
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, 0),
                            colors.HexColor("#1F4E78"),
                        ),
                        (
                            "TEXTCOLOR",
                            (0, 0),
                            (-1, 0),
                            colors.white,
                        ),
                        (
                            "FONTNAME",
                            (0, 0),
                            (-1, 0),
                            "Helvetica-Bold",
                        ),
                        (
                            "GRID",
                            (0, 0),
                            (-1, -1),
                            0.3,
                            colors.grey,
                        ),
                        (
                            "VALIGN",
                            (0, 0),
                            (-1, -1),
                            "TOP",
                        ),
                    ]
                )
            )
            story.append(table)

        if measurements:
            rows = [["Measurement", "Value", "UOM"]]
            for label, value, uom in measurements:
                if value:
                    rows.append([label, value, uom])

            if len(rows) > 1:
                story.append(Spacer(1, 3 * mm))
                story.append(
                    Table(
                        rows,
                        colWidths=[55 * mm, 60 * mm, 30 * mm],
                        repeatRows=1,
                    )
                )

        if attributes:
            story.append(Spacer(1, 3 * mm))
            rows = [["Attribute", "Value", "UOM"]]
            for label, value, uom in attributes:
                rows.append(
                    [
                        Paragraph(_text(label), small_style),
                        Paragraph(_text(value), small_style),
                        Paragraph(_text(uom), small_style),
                    ]
                )

            table = Table(
                rows,
                colWidths=[55 * mm, 95 * mm, 25 * mm],
                repeatRows=1,
            )
            table.setStyle(
                TableStyle(
                    [
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, 0),
                            colors.HexColor("#5B7083"),
                        ),
                        (
                            "TEXTCOLOR",
                            (0, 0),
                            (-1, 0),
                            colors.white,
                        ),
                        (
                            "GRID",
                            (0, 0),
                            (-1, -1),
                            0.3,
                            colors.grey,
                        ),
                        (
                            "VALIGN",
                            (0, 0),
                            (-1, -1),
                            "TOP",
                        ),
                    ]
                )
            )
            story.append(table)

        if index < len(products or []):
            story.append(PageBreak())

    document.build(story)
    return output.getvalue()