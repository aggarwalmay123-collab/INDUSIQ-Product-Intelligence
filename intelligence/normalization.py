import re
from typing import Any


PRESSURE_TO_BAR = {
    "bar": 1.0,
    "mpa": 10.0,
    "kpa": 0.01,
    "psi": 0.0689475729,
}

FLOW_TO_LPM = {
    "l/min": 1.0,
    "lpm": 1.0,
    "m3/h": 16.6666667,
    "m³/h": 16.6666667,
    "gpm": 3.78541178,
}

POWER_TO_KW = {
    "kw": 1.0,
    "w": 0.001,
    "hp": 0.745699872,
}

WEIGHT_TO_KG = {
    "kg": 1.0,
    "g": 0.001,
    "lb": 0.45359237,
    "lbs": 0.45359237,
}

TEMPERATURE_UNITS = {"°c", "c", "degc", "°f", "f", "degf"}


ATTRIBUTE_ALIASES = {
    "pressure": "Pressure",
    "maximum pressure": "Pressure",
    "maximum operating pressure": "Pressure",
    "working pressure": "Pressure",
    "max pressure": "Pressure",
    "flow": "Flow Rate",
    "flow rate": "Flow Rate",
    "nominal flow rate": "Flow Rate",
    "rpm": "Speed",
    "speed": "Speed",
    "rated speed": "Speed",
    "voltage": "Voltage",
    "power": "Power",
    "material": "Material",
    "operating temperature": "Temperature",
    "temperature": "Temperature",
    "weight": "Weight",
    "dimensions": "Dimensions",
    "dimension": "Dimensions",
    "certification": "Certification",
    "certifications": "Certification",
}


def clean_attribute_name(name: str | None) -> str:
    if not name:
        return ""
    key = re.sub(r"[\s_\-]+", " ", str(name).strip().lower())
    return ATTRIBUTE_ALIASES.get(key, str(name).strip().title())


def _number_unit(value: str) -> tuple[float, str] | None:
    if not value:
        return None
    match = re.search(
        r"([-+]?\d+(?:[.,]\d+)?)\s*([a-zA-Z°³µ]+(?:\s*/\s*[a-zA-Z]+)?)",
        str(value),
    )
    if not match:
        return None
    number = float(match.group(1).replace(",", ""))
    unit = match.group(2).lower().replace(" ", "")
    return number, unit


def normalize_pressure(value: str) -> float | None:
    parsed = _number_unit(value)
    if not parsed:
        return None
    number, unit = parsed
    multiplier = PRESSURE_TO_BAR.get(unit)
    return None if multiplier is None else number * multiplier


def normalize_flow(value: str) -> float | None:
    parsed = _number_unit(value)
    if not parsed:
        return None
    number, unit = parsed
    multiplier = FLOW_TO_LPM.get(unit)
    return None if multiplier is None else number * multiplier


def normalize_power(value: str) -> float | None:
    parsed = _number_unit(value)
    if not parsed:
        return None
    number, unit = parsed
    multiplier = POWER_TO_KW.get(unit)
    return None if multiplier is None else number * multiplier


def normalize_weight(value: str) -> float | None:
    parsed = _number_unit(value)
    if not parsed:
        return None
    number, unit = parsed
    multiplier = WEIGHT_TO_KG.get(unit)
    return None if multiplier is None else number * multiplier


def normalize_temperature(value: str) -> float | None:
    if not value:
        return None
    text = str(value).lower()
    matches = re.findall(r"[-+]?\d+(?:[.,]\d+)?", text)
    if not matches:
        return None
    number = float(matches[0].replace(",", ""))
    if "f" in text and "°c" not in text and "degc" not in text:
        return (number - 32.0) * 5.0 / 9.0
    return number


def normalize_speed(value: str) -> float | None:
    if not value:
        return None
    match = re.search(r"[-+]?\d+(?:[.,]\d+)?", str(value))
    return float(match.group(0).replace(",", "")) if match else None


def normalize_value(attribute_name: str, value: Any) -> float | str | None:
    if value in (None, ""):
        return None

    name = clean_attribute_name(attribute_name)
    text = str(value).strip()

    if name == "Pressure":
        return normalize_pressure(text)
    if name == "Flow Rate":
        return normalize_flow(text)
    if name == "Power":
        return normalize_power(text)
    if name == "Weight":
        return normalize_weight(text)
    if name == "Temperature":
        return normalize_temperature(text)
    if name == "Speed":
        return normalize_speed(text)

    return re.sub(r"\s+", " ", text).strip().lower()


def infer_unit(attribute_name: str, value: str | None) -> str | None:
    if not value:
        return None
    name = clean_attribute_name(attribute_name)
    parsed = _number_unit(value)
    if name in {"Pressure", "Flow Rate", "Power", "Weight"} and parsed:
        return parsed[1]
    if name == "Speed" and "rpm" in value.lower():
        return "RPM"
    if name == "Voltage" and "v" in value.lower():
        return "V"
    if name == "Temperature":
        if "°c" in value.lower() or " c" in value.lower():
            return "°C"
        if "°f" in value.lower() or " f" in value.lower():
            return "°F"
    return None


def values_are_equivalent(
    value_a: str,
    value_b: str,
    attribute_name: str = "Pressure",
    tolerance: float = 0.01,
) -> bool:
    a = normalize_value(attribute_name, value_a)
    b = normalize_value(attribute_name, value_b)

    if a is None or b is None:
        return False

    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        scale = max(abs(float(a)), abs(float(b)), 1.0)
        return abs(float(a) - float(b)) <= max(tolerance, scale * 0.005)

    return str(a) == str(b)
