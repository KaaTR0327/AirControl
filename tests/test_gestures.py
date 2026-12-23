import pytest
from core.gesture_recognizer import recognize
from core.gesture_engine import GestureEngine
from core.state_manager import State


@pytest.mark.parametrize("name", ["point", "pinch", "middle_pinch", "palm", "two",
                                  "fist", "thumb_up", "thumb_down"])
def test_pose(hand, name):
    pose = recognize(hand(name))
    assert pose.name == name
    if name == "two":
        assert pose.fingers == (True, True, False, False)


def test_click_wait_and_cooldown(settings, hand):
    e = GestureEngine(settings)
    results = []
    for t, name in [(0, "pinch"), (.1, "pinch"), (.15, "point"), (.25, "point"),
                    (.4, "point"), (.5, "point"), (.55, "middle_pinch"), (.65, "middle_pinch")]:
        results.extend(a.name for a in e.update([hand(name)], t))
    assert results == ["left_click"]


def test_double_no_extra(settings, hand):
    e = GestureEngine(settings)
    events = []
    for i, name in enumerate(["pinch", "pinch", "point", "point", "pinch", "pinch",
                              "point", "point", "point", "point", "point", "point"]):
        events.extend(a.name for a in e.update([hand(name)], i / 10))
    assert [n for n in events if n != "move"] == ["double_click"]


def test_drag_and_drop(settings, hand):
    e = GestureEngine(settings)
    events = []
    for i, name in enumerate(["pinch"] * 7 + ["point"] * 2):
        events.extend(a.name for a in e.update([hand(name)], i / 10))
        if i == 5:
            assert e.state == State.DRAGGING
    assert events == ["drag_start", "move", "drop"]


def test_scroll_direction(settings, hand):
    e = GestureEngine(settings)
    e.update([hand("two")], 0)
    e.update([hand("two")], .1)
    assert e.update([hand("two", dy=-.1)], .2)[0].amount > 0
    assert e.update([hand("two")], .3)[0].amount < 0


def test_pause_needs_release(settings, hand):
    e = GestureEngine(settings)
    events = []
    for i, name in enumerate(["palm"] * 26 + ["point"] * 2 + ["palm"] * 12):
        events.extend(a.name for a in e.update([hand(name)], i / 10))
    assert events == ["pause", "resume"]
