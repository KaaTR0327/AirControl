import json
import os
import pytest

from utils.constants import ROOT

os.environ["QT_QPA_PLATFORM"] = "offscreen"


@pytest.fixture
def settings():
    return json.loads((ROOT / "config/settings.json").read_text())


@pytest.fixture
def hand():
    from core.hand_detector import Hand

    def make(name="point", side="Right", dx=0.0, dy=0.0):
        points = [(0.5, 0.72), (0.43, 0.66), (0.37, 0.6), (0.30, 0.54), (0.23, 0.48)]
        for n, x in enumerate((0.41, 0.48, 0.55, 0.62)):
            up = n < {"point": 1, "two": 2, "palm": 4, "pinch": 1,
                      "middle_pinch": 2}.get(name, 0)
            points.extend([(x, 0.48), (x, 0.36), (x, 0.26), (x, 0.18)] if up
                          else [(x, 0.48), (x, 0.43), (x, 0.51), (x, 0.57)])
        if name in ("pinch", "middle_pinch"):
            points[4] = points[8 if name == "pinch" else 12]
        if name.startswith("thumb_"):
            k = 1 if name == "thumb_down" else -1
            points[3:5] = [(0.37, 0.60 + k * 0.13), (0.37, 0.60 + k * 0.26)]
        if name == "fist":
            points[4] = (0.49, 0.55)
        return Hand(tuple((x + dx, y + dy) for x, y in points), side)
    return make
