import re
import tomllib

from .normalize import DEFAULT_UNITS
from .settings import PATH as SETTINGS_PATH

PATH = SETTINGS_PATH.with_name("replacements.toml")
TEMPLATE = r"""# Vocal replacements. Save the file and the next read uses it. No restart needed.
# Matching is case-sensitive. Use single quotes so backslashes need no escaping.

# Plain words: 'written' = 'spoken'. Letters and digits match whole words only.
[words]
# 'SQL' = 'sequel'
# 'Kokoro' = 'ko-ko-ro'
# 'w/' = 'with'
# 'nginx' = 'engine x'

# Regular expressions. \1 inserts the first group. Applied in order, after [words].
[regex]
'\bQ(\d+)\b' = 'Question \1'
'\bA(\d+)\b' = 'Answer \1'

# Units said in full after a number: '8 kHz' -> '8 kilohertz'. Format: 'symbol' = ['one', 'many']
# Add your own, for example: 'rpm' = ['revolution per minute', 'revolutions per minute']
[units]
""" + "".join(f"'{symbol}' = ['{one}', '{many}']\n" for symbol, (one, many) in DEFAULT_UNITS.items())

_cache = {"mtime": None, "rules": [], "units": DEFAULT_UNITS}


def ensure_file() -> None:
    if not PATH.exists():
        PATH.parent.mkdir(parents=True, exist_ok=True)
        PATH.write_text(TEMPLATE)


def _units(table: dict) -> dict:
    units = {}
    for symbol, names in table.items():
        if isinstance(names, str):
            names = [names, names + "s"]
        if isinstance(names, list) and len(names) == 2 and all(isinstance(n, str) for n in names):
            units[symbol] = tuple(names)
    return units


def _parse(text: str) -> tuple:
    data = tomllib.loads(text)
    literals = []
    for written, spoken in data.get("words", {}).items():
        pattern = re.escape(written)
        if written[0].isalnum() and written[-1].isalnum():
            pattern = rf"\b{pattern}\b"
        literals.append((re.compile(pattern), spoken.replace("\\", "\\\\")))
    literals.sort(key=lambda rule: -len(rule[0].pattern))
    regexes = []
    for pattern, spoken in data.get("regex", {}).items():
        try:
            regexes.append((re.compile(pattern), spoken))
        except re.error:
            pass
    return literals + regexes, (_units(data['units']) if 'units' in data else DEFAULT_UNITS)


def _load() -> dict:
    try:
        mtime = PATH.stat().st_mtime
    except FileNotFoundError:
        return {"rules": [], "units": DEFAULT_UNITS}
    if mtime != _cache["mtime"]:
        _cache["mtime"] = mtime
        try:
            _cache["rules"], _cache["units"] = _parse(PATH.read_text())
        except (tomllib.TOMLDecodeError, AttributeError, TypeError):
            pass  # Keep the last good rules while the file has a typo.
    return _cache


def units() -> dict:
    return _load()["units"]


def apply(text: str) -> str:
    for pattern, spoken in _load()["rules"]:
        text = pattern.sub(spoken, text)
    return text
