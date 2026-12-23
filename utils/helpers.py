"""Validate the entire preference document before using any of its values."""
from copy import deepcopy
import json
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile

from core.bindings import DEFAULTS, options
from utils.constants import LOCAL, MODES, RESOLUTIONS, ROOT

BASE = json.loads((ROOT / "config/settings.json").read_text(encoding="utf-8"))
LIMITS = {
    "camera": (0, 63), "threshold": (0.2, 0.95), "sensitivity": (0.5, 2.0),
    "smoothing": (0.0, 0.95), "dead_zone": (0.0, 0.05), "acceleration": (0.0, 0.5),
    "pinch": (0.10, 0.55), "cooldown": (0.1, 1.5), "scroll_speed": (5, 150),
    "debounce": (0.03, 0.15), "double_window": (0.20, 0.6),
    "drag_hold": (0.35, 1.2), "palm_size": (0, 2.0)
}
CHOICES = {"dominant": ("Auto", "Left", "Right"), "theme": ("Dark", "Light"),
           "resolution": RESOLUTIONS, "mode": MODES}


def number(value) -> bool:
    return type(value) in (float, int) and -10000 < value < 10000 and isfinite(value)


def validate_settings(data: dict) -> dict:
    if not isinstance(data, dict) or data.keys() - BASE.keys():
        raise ValueError("Invalid settings")
    result = {**deepcopy(BASE), **data}
    for key, (low, high) in LIMITS.items():
        value = result[key]
        if not number(value) or not low <= value <= high:
            raise ValueError(key)
        if key in ("camera", "scroll_speed") and type(value) is not int:
            raise ValueError(key)
    for key, choices in CHOICES.items():
        if result[key] not in choices:
            raise ValueError(key)
    for key in ("mirror", "landmarks"):
        if type(result[key]) is not bool:
            raise ValueError(key)
    region = result["region"]
    if (not isinstance(region, list) or len(region) != 4
            or not all(number(n) and 0 <= n <= 1 for n in region)
            or region[2] - region[0] < 0.15 or region[3] - region[1] < 0.15):
        raise ValueError("Interaction region must span at least 15% in each dimension.")
    return result


def validate_bindings(data: dict) -> dict:
    if not isinstance(data, dict) or set(data) != set(DEFAULTS):
        raise ValueError("Unknown mode")
    for mode, bindings in data.items():
        if not isinstance(bindings, dict) or set(bindings) != set(DEFAULTS[mode]):
            raise ValueError("Unknown gesture")
        for name, target in bindings.items():
            if target is not None and target not in options(mode, name):
                raise ValueError("Unknown action")
    return deepcopy(data)


class Preferences:
    def __init__(self, folder: Path = LOCAL):
        self.folder = folder
        self.warnings = []
        self.settings = self.read("settings", BASE, validate_settings)
        self.bindings = self.read("gestures", DEFAULTS, validate_bindings)

    def read(self, name, defaults, validate):
        try:
            return validate(json.loads((self.folder / f"{name}.json").read_text(encoding="utf-8")))
        except FileNotFoundError:
            return deepcopy(defaults)
        except (OSError, ValueError, TypeError, RecursionError):
            self.warnings.append(f"Cannot load {name}.json. Using defaults. Check Local AppData.")
            return deepcopy(defaults)

    def save(self, name="settings"):
        data = (validate_settings(self.settings) if name == "settings"
                else validate_bindings(self.bindings))
        self.folder.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.folder,
                                suffix=".tmp", delete=False) as stream:
            path = Path(stream.name)
            json.dump(data, stream, indent=2, allow_nan=False)
        try:
            path.replace(self.folder / f"{name}.json")
        finally:
            path.unlink(missing_ok=True)
