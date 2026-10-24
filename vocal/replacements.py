import re
import tomllib

from .normalize import DEFAULT_UNITS
from .settings import PATH as SETTINGS_PATH

PATH = SETTINGS_PATH.with_name("replacements.md")
OLD_PATH = SETTINGS_PATH.with_name("replacements.toml")

WORD_EXAMPLES = ["SQL = sequel", "Kokoro = ko-ko-ro", "w/ = with", "nginx = engine x"]
REGEX_DEFAULTS = {r"\bQ(\d+)\b": r"Question \1", r"\bA(\d+)\b": r"Answer \1"}

ENTRY = re.compile(r"^\s*[-*+]\s+(.*?)\s+=\s+(.*?)\s*$")
HEADING = re.compile(r"^#{1,6}\s*(\w+)")

_cache = {"mtime": None, "rules": [], "units": DEFAULT_UNITS}


def _render(words: dict, regex: dict, units: dict, examples: bool) -> str:
    lines = [
        "# Vocal replacements",
        "",
        "Save the file and the next read uses it. No restart needed.",
        "Only list lines like `- written = spoken` count. Everything else is a note.",
        "",
        "## Words",
        "",
        "Ignores case, so `esc` matches `Esc` and `ESC`. Letters and digits match whole words only, so `SQL` leaves `MySQL` alone.",
        "",
    ]
    if examples:
        lines += [f"<!-- - {example} -->" for example in WORD_EXAMPLES]
    lines += [f"- {written} = {spoken}" for written, spoken in words.items()]
    lines += [
        "",
        "## Regex",
        "",
        r"Regular expressions in backticks. `\1` inserts the first group. Applied in order, after Words. Case-sensitive: start with `(?i)` to ignore case.",
        "",
    ]
    lines += [f"- `{pattern}` = `{spoken}`" for pattern, spoken in regex.items()]
    lines += [
        "",
        "## Units",
        "",
        "Said in full after a number: `8 kHz` becomes `8 kilohertz`. Format: `- symbol = one | many`.",
        "A single name gets an s added for many, so use `|` for names like `mile per hour`.",
        "",
    ]
    lines += [f"- {symbol} = {one} | {many}" for symbol, (one, many) in units.items()]
    return "\n".join(lines) + "\n"


def ensure_file() -> None:
    if PATH.exists():
        return
    PATH.parent.mkdir(parents=True, exist_ok=True)
    if OLD_PATH.exists():
        # Carry over entries from the earlier TOML file. The TOML file is left in place.
        try:
            data = tomllib.loads(OLD_PATH.read_text())
            units = {k: tuple(v) for k, v in data.get("units", {}).items() if isinstance(v, list) and len(v) == 2}
            PATH.write_text(_render(data.get("words", {}), data.get("regex", {}), units or DEFAULT_UNITS, True))
            return
        except (tomllib.TOMLDecodeError, TypeError, ValueError):
            pass
    PATH.write_text(_render({}, REGEX_DEFAULTS, DEFAULT_UNITS, True))


def _strip(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] == "`":
        return value[1:-1]
    return value


def _parse(text: str) -> tuple:
    literals, regexes, units = [], [], {}
    section = None
    for line in text.splitlines():
        heading = HEADING.match(line)
        if heading:
            section = heading.group(1).lower()
            continue
        entry = ENTRY.match(line)
        if not entry or section not in ("words", "regex", "units"):
            continue
        written, spoken = _strip(entry.group(1)), _strip(entry.group(2))
        if not written:
            continue
        if section == "words":
            pattern = re.escape(written)
            if written[0].isalnum() and written[-1].isalnum():
                pattern = rf"\b{pattern}\b"
            literals.append((re.compile(pattern, re.I), spoken.replace("\\", "\\\\")))
        elif section == "regex":
            try:
                regexes.append((re.compile(written), spoken))
            except re.error:
                pass
        else:
            names = [n.strip() for n in spoken.split("|")]
            units[written] = (names[0], names[1] if len(names) > 1 else names[0] + "s")
    literals.sort(key=lambda rule: -len(rule[0].pattern))
    return literals + regexes, units or DEFAULT_UNITS


def _load() -> dict:
    try:
        mtime = PATH.stat().st_mtime
    except FileNotFoundError:
        return {"rules": [], "units": DEFAULT_UNITS}
    if mtime != _cache["mtime"]:
        _cache["mtime"] = mtime
        _cache["rules"], _cache["units"] = _parse(PATH.read_text())
    return _cache


def units() -> dict:
    return _load()["units"]


def apply(text: str) -> str:
    for pattern, spoken in _load()["rules"]:
        text = pattern.sub(spoken, text)
    return text
