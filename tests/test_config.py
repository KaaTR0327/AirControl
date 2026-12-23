from copy import deepcopy
import json

import pytest

from core.bindings import DEFAULTS
from core.calibration import CORNERS, Calibration
from core.gesture_engine import GestureEngine
from core.gesture_recognizer import recognize
from utils.helpers import BASE, Preferences, validate_bindings, validate_settings


@pytest.mark.parametrize("key, value", [("camera", True), ("sensitivity", float("nan")),
    ("theme", "custom"), ("threshold", 1.1), ("region", [0.1, .4, .1, .9]),
    ("mode", "untrusted"), ("landmarks", "yes"), ("run", "cmd")])
def test_invalid_settings(key, value):
    with pytest.raises(ValueError):
        validate_settings({key: value})


def test_config_roundtrip_and_bad_json(tmp_path):
    prefs = Preferences(tmp_path)
    assert prefs.settings == BASE
    prefs.settings["theme"] = "Light"
    prefs.save()
    assert Preferences(tmp_path).settings["theme"] == "Light"
    (tmp_path / "settings.json").write_text("{bad")
    (tmp_path / "gestures.json").write_text(json.dumps({"Desktop": {"move": "exec"}}))
    bad = Preferences(tmp_path)
    assert bad.settings == BASE and bad.bindings == DEFAULTS
    assert len(bad.warnings) == 2


def test_allow_list_and_remapping(settings, hand):
    bindings = deepcopy(DEFAULTS)
    bindings["Desktop"]["left_click"] = "shell"
    with pytest.raises(ValueError):
        validate_bindings(bindings)
    bindings["Desktop"]["left_click"] = None
    bindings["Desktop"]["right_click"] = "double_click"
    engine = GestureEngine(settings, validate_bindings(bindings))
    engine.update([hand("middle_pinch")], 0)
    assert engine.update([hand("middle_pinch")], .1)[0].name == "double_click"


def test_guided_calibration(settings, hand):
    from dataclasses import replace
    wizard = Calibration(settings)
    pinch = replace(recognize(hand("pinch")), fingers=(False, True, True, False))
    steps = [recognize(hand("palm")), recognize(hand("palm")), recognize(hand()), pinch]
    steps += [replace(recognize(hand()), tip=xy) for xy in CORNERS]
    for step in steps:
        for i in range(8):
            wizard.feed(step, i / 30)
        assert wizard.ready
        wizard.advance()
    assert wizard.settings["region"] == [.16, .16, .84, .84]
    assert wizard.settings["pinch"] == .2 and wizard.settings["palm_size"] > 0
    assert settings["pinch"] != .2
    wizard.feed(recognize(hand()), 1)
    wizard.feed(recognize(hand(dx=.4)), 1.1)
    assert wizard.ready
    wizard.advance()
    assert wizard.step == 9
