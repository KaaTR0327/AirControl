from unittest.mock import Mock
import pytest

from core.gesture_engine import Action, GestureEngine
from controllers.router import Router


@pytest.mark.parametrize("mode, expected", [("Presentation", "next_slide"), ("Media", "seek_forward")])
def test_swipe(settings, hand, mode, expected):
    settings["mode"] = mode
    e = GestureEngine(settings)
    actions = []
    for i in range(6):
        actions.extend(e.update([hand("palm", dx=i * 0.09)], i / 10))
    assert actions == [Action(expected)]


@pytest.mark.parametrize("mode, pose, expected", [
    ("Presentation", "thumb_up", "start_show"), ("Presentation", "fist", "end_show"),
    ("Media", "pinch", "mute"), ("Media", "thumb_down", "volume_down"),
    ("Drawing", "point", "draw"), ("Drawing", "two", "lift"), ("Drawing", "fist", "erase")])
def test_modes_are_exclusive(settings, hand, mode, pose, expected):
    settings["mode"] = mode
    e = GestureEngine(settings)
    names = {a.name for i in range(12) for a in e.update([hand(pose)], i / 10)}
    assert names == {expected}


def test_play_pause_once(settings, hand):
    settings["mode"] = "Media"
    e = GestureEngine(settings)
    names = [a.name for i, name in enumerate(["palm"] * 4 + ["fist"] * 8)
             for a in e.update([hand(name)], i / 10)]
    assert names == ["play_pause"]


def test_two_hand_zoom(settings, hand):
    e = GestureEngine(settings)
    events = []
    for i, x in enumerate((.1, .1, .25, .25, .05)):
        events += e.update([hand("palm"), hand("palm", "Left", dx=x)], i / 10)
    assert [a.amount for a in events] == [1, -1]


def test_zoom_releases_ctrl_on_failure():
    api = Mock()
    api.scroll.side_effect = RuntimeError
    with pytest.raises(RuntimeError):
        Router(api).dispatch(Action("zoom", amount=1))
    api.keyUp.assert_called_once_with("ctrl", _pause=False)


def test_canvas_undo_redo_png(tmp_path):
    from PyQt6.QtWidgets import QApplication
    from ui.drawing import Canvas
    app = QApplication.instance() or QApplication([])
    canvas = Canvas()
    before = canvas.image.copy()
    canvas.stroke("draw", (.1, .1))
    canvas.stroke("draw", (.8, .6))
    canvas.stroke("lift", None)
    assert canvas.image != before
    canvas.history(True)
    assert canvas.image == before
    canvas.history(False)
    assert canvas.image != before
    assert canvas.image.save(str(tmp_path / "test.png"))
    canvas.close()
    app.processEvents()
