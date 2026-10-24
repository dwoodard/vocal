import re

# Unit symbol -> (singular, plural). Matching is case-sensitive: "Mb" is not "MB".
UNITS = {
    "Hz": ("hertz", "hertz"),
    "kHz": ("kilohertz", "kilohertz"),
    "MHz": ("megahertz", "megahertz"),
    "GHz": ("gigahertz", "gigahertz"),
    "dB": ("decibel", "decibels"),
    "ms": ("millisecond", "milliseconds"),
    "µs": ("microsecond", "microseconds"),
    "ns": ("nanosecond", "nanoseconds"),
    "mm": ("millimeter", "millimeters"),
    "cm": ("centimeter", "centimeters"),
    "km": ("kilometer", "kilometers"),
    "mg": ("milligram", "milligrams"),
    "kg": ("kilogram", "kilograms"),
    "mL": ("milliliter", "milliliters"),
    "KB": ("kilobyte", "kilobytes"),
    "kB": ("kilobyte", "kilobytes"),
    "MB": ("megabyte", "megabytes"),
    "GB": ("gigabyte", "gigabytes"),
    "TB": ("terabyte", "terabytes"),
    "mph": ("mile per hour", "miles per hour"),
    "km/h": ("kilometer per hour", "kilometers per hour"),
    "°C": ("degree Celsius", "degrees Celsius"),
    "°F": ("degree Fahrenheit", "degrees Fahrenheit"),
}

NUMBER = r"\d+(?:[.,]\d+)*"
UNIT = "|".join(re.escape(u) for u in sorted(UNITS, key=len, reverse=True))
DASH = "[–—-]"
# "8–10 kHz": a dash between two numbers that share a unit.
RANGE_WITH_UNIT = re.compile(rf"({NUMBER})\s?{DASH}\s?({NUMBER})(?=\s?(?:{UNIT})(?![A-Za-z]))")
# "pages 3–5": an en or em dash between numbers. A plain hyphen is left alone (dates, phone numbers).
RANGE = re.compile(rf"(?<=\d)\s?[–—]\s?(?=\d)")
WITH_UNIT = re.compile(rf"({NUMBER})\s?({UNIT})(?![A-Za-z])")


def _unit(match: re.Match) -> str:
    number, unit = match.groups()
    singular, plural = UNITS[unit]
    return f"{number} {singular if number == '1' else plural}"


def expand_units(text: str) -> str:
    """Spell out units and ranges: "8–10 kHz" -> "8 to 10 kilohertz"."""
    text = RANGE_WITH_UNIT.sub(r"\1 to \2", text)
    text = RANGE.sub(" to ", text)
    return WITH_UNIT.sub(_unit, text)
