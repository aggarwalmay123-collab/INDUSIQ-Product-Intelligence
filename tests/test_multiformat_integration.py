from pathlib import Path
import json
import xml.etree.ElementTree as ET

from openpyxl import Workbook
from PIL import Image, ImageDraw

from ingestion.source_manager import parse_file
from pipeline.product_pipeline import process_source
from unittest.mock import patch
from schemas.source import SourceDocument, SourceType, SourceAuthority


def _write_fixtures(tmp_path: Path):
    files = []

    csv_path = tmp_path / "industrial_products.csv"
    csv_path.write_text(
        "product_name,sku,manufacturer,model,category,pressure,flow_rate,rpm,material\n"
        "Hydraulic Pump X200,HP-X200,Atlas Industrial,X200,Hydraulic Pump,250 bar,80 L/min,1800,Cast Iron\n",
        encoding="utf-8",
    )
    files.append(csv_path)

    xlsx_path = tmp_path / "industrial_products.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(
        [
            "product_name", "sku", "manufacturer", "model",
            "category", "pressure", "flow_rate", "rpm", "material",
        ]
    )
    sheet.append(
        [
            "Hydraulic Pump X300", "HP-X300", "Atlas Industrial",
            "X300", "Hydraulic Pump", "300 bar", "100 L/min",
            "1800", "Cast Iron",
        ]
    )
    workbook.save(xlsx_path)
    files.append(xlsx_path)

    json_path = tmp_path / "industrial_products.json"
    json_path.write_text(
        json.dumps(
            {
                "products": [
                    {
                        "product_name": "Pressure Valve V100",
                        "sku": "PV-V100",
                        "manufacturer": "Atlas Industrial",
                        "model": "V100",
                        "category": "Pressure Valve",
                        "pressure": "200 bar",
                        "flow_rate": "120 L/min",
                        "material": "Stainless Steel",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    files.append(json_path)

    xml_path = tmp_path / "industrial_products.xml"
    root = ET.Element("products")
    product = ET.SubElement(root, "product")
    for key, value in {
        "product_name": "Industrial Bearing B6204",
        "sku": "BM-B6204",
        "manufacturer": "Atlas Industrial",
        "model": "B6204",
        "category": "Bearing",
        "rpm": "12000 RPM",
        "material": "Steel",
    }.items():
        ET.SubElement(product, key).text = value
    ET.ElementTree(root).write(
        xml_path,
        encoding="utf-8",
        xml_declaration=True,
    )
    files.append(xml_path)

    txt_path = tmp_path / "industrial_motor.txt"
    txt_path.write_text(
        "\n".join(
            [
                "ELECTRIC MOTOR M500",
                "SKU: EM-M500",
                "Manufacturer: Atlas Industrial",
                "Model: M500",
                "Category: Electric Motor",
                "Power: 5 kW",
                "Speed: 1450 RPM",
                "Voltage: 415 V",
                "Material: Cast Iron",
            ]
        ),
        encoding="utf-8",
    )
    files.append(txt_path)

    image_path = tmp_path / "industrial_nameplate.png"
    image = Image.new("RGB", (900, 500), "white")
    draw = ImageDraw.Draw(image)
    draw.multiline_text(
        (50, 50),
        "ATLAS INDUSTRIAL\nHYDRAULIC PUMP\nMODEL: X500\n"
        "PRESSURE: 350 bar\nFLOW: 120 L/min\n"
        "SPEED: 1800 RPM\nMATERIAL: CAST IRON",
        fill="black",
        spacing=12,
    )
    image.save(image_path)
    files.append(image_path)

    return files


def test_multiformat_pipeline_produces_source_traceable_records(tmp_path):
    files = _write_fixtures(tmp_path)

    # Image OCR is not called here; the fixture contains OCR-like text.
    # The pipeline deterministically parses that text after image ingestion.
    for path in files:
        if path.suffix.lower() == ".png":
            source = SourceDocument(
                source_id="test-image-source",
                filename=path.name,
                source_type=SourceType.IMAGE,
                authority=SourceAuthority.UNKNOWN,
                content=(
                    "ATLAS INDUSTRIAL\n"
                    "HYDRAULIC PUMP\n"
                    "MODEL: X500\n"
                    "PRESSURE: 350 bar\n"
                    "FLOW: 120 L/min\n"
                    "SPEED: 1800 RPM\n"
                    "MATERIAL: CAST IRON"
                ),
                metadata={"ocr": True, "test_fixture": True},
                extraction_status="success",
            )
        else:
            source = parse_file(str(path))

        products = process_source(
            source,
            file_path=str(path),
            use_ai=False,
        )

        assert products, f"No product record for {path.name}"

        product = products[0]
        assert product.product_id
        assert product.product_name
        assert product.source_metadata

        metadata = product.source_metadata[0]
        assert metadata["source_id"] == source.source_id
        assert metadata["filename"] == source.filename
        assert metadata["source_type"] == source.source_type.value
        assert metadata["authority"] == source.authority.value
        assert isinstance(metadata["metadata"], dict)
