import json
from pathlib import Path

PATH = Path.home() / "Library" / "Application Support" / "Vocal" / "settings.json"
DEFAULTS = {"voice": "af_heart", "speed": 1.5}


def load() -> dict:
    try:
        return {**DEFAULTS, **json.loads(PATH.read_text())}
    except (FileNotFoundError, json.JSONDecodeError):
        return dict(DEFAULTS)


def save(settings: dict) -> None:
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps(settings, indent=2))
