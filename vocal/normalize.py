import re
from functools import lru_cache

# Default unit table, copied into replacements.toml. Unit symbol -> (singular, plural). Matching is case-sensitive: "Mb" is not "MB".
DEFAULT_UNITS = {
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
DASH = "[–—-]"
# "pages 3–5": an en or em dash between numbers. A plain hyphen is left alone (dates, phone numbers).
RANGE = re.compile(r"(?<=\d)\s?[–—]\s?(?=\d)")


@lru_cache(maxsize=8)
def _patterns(symbols: tuple):
    unit = "|".join(re.escape(u) for u in sorted(symbols, key=len, reverse=True))
    # "8–10 kHz": a dash between two numbers that share a unit.
    ranged = re.compile(rf"({NUMBER})\s?{DASH}\s?({NUMBER})(?=\s?(?:{unit})(?![A-Za-z]))")
    with_unit = re.compile(rf"({NUMBER})\s?({unit})(?![A-Za-z])")
    return ranged, with_unit


def expand_units(text: str, units: dict = DEFAULT_UNITS) -> str:
    """Spell out units and ranges: "8–10 kHz" -> "8 to 10 kilohertz"."""
    ranged, with_unit = _patterns(tuple(units))

    def say(match: re.Match) -> str:
        number, symbol = match.groups()
        singular, plural = units[symbol]
        return f"{number} {singular if number == '1' else plural}"

    text = ranged.sub(r"\1 to \2", text)
    text = RANGE.sub(" to ", text)
    return with_unit.sub(say, text)
