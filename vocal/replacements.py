import re

from .settings import PATH as SETTINGS_PATH

PATH = SETTINGS_PATH.with_name("replacements.txt")
TEMPLATE = """# Vocal replacements. One per line: written = spoken
# Saved changes apply the next time you read something. No restart needed.
# Matching is case-sensitive. Lines starting with # are ignored.
#
# SQL = sequel
# Kokoro = ko-ko-ro
# w/ = with
"""

_cache = {"mtime": None, "rules": []}


def ensure_file() -> None:
    if not PATH.exists():
        PATH.parent.mkdir(parents=True, exist_ok=True)
        PATH.write_text(TEMPLATE)


def _parse(text: str) -> list:
    rules = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        written, spoken = (part.strip() for part in line.split("=", 1))
        if not written:
            continue
        pattern = re.escape(written)
        if written[0].isalnum() and written[-1].isalnum():
            pattern = rf"\b{pattern}\b"
        rules.append((re.compile(pattern), spoken))
    return sorted(rules, key=lambda rule: -len(rule[0].pattern))


def _rules() -> list:
    try:
        mtime = PATH.stat().st_mtime
    except FileNotFoundError:
        return []
    if mtime != _cache["mtime"]:
        _cache.update(mtime=mtime, rules=_parse(PATH.read_text()))
    return _cache["rules"]


def apply(text: str) -> str:
    for pattern, spoken in _rules():
        text = pattern.sub(lambda _: spoken, text)
    return text
