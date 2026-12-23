from unittest.mock import Mock

import pytest

from controllers.router import Router
from core.actions import Action
from core.gesture_engine import GestureEngine
from core.state_manager import State


def test_unstable_release_drops_even_when_no_new_pose_is_stable(settings, hand):
    engine = GestureEngine(settings)
    for i in range(6):
        engine.update([hand("pinch")], i / 10)
    assert engine.drag
    events = []
    for i, pose in enumerate(["palm", "two", "point", "neutral", "palm"]):
        events.extend(engine.update([hand(pose)], .6 + i * .03))
    assert events == [Action("drop")]
    assert not engine.drag and engine.state == State.TRACKING


def test_late_second_pinch_does_not_replace_waiting_click(settings, hand):
    engine = GestureEngine(settings)
    events = []
    for t, name in [(0, "pinch"), (.1, "pinch"), (.2, "point"), (.3, "point"),
                    (.51, "point"), (.53, "pinch"), (.62, "pinch"),
                    (.7, "point"), (.8, "point")]:
        events.extend(engine.update([hand(name)], t))
    assert [event.name for event in events if "click" in event.name] == ["left_click"]


def test_swipe_after_fist_allows_another_exit(settings, hand):
    settings["mode"] = "Presentation"
    engine = GestureEngine(settings)
    result = []
    for i, name in enumerate(["fist"] * 11 + ["palm"] * 3 + ["fist"] * 11):
        result.extend(engine.update([hand(name)], i / 10))
    assert result == [Action("end_show"), Action("end_show")]


@pytest.mark.parametrize("name,key", [("start_show", "f5"), ("end_show", "esc"),
    ("next_slide", "right"), ("seek_backward", "left"), ("play_pause", "playpause")])
def test_keyboard_dispatch_is_mocked(name, key):
    api = Mock()
    Router(api).dispatch(Action(name))
    api.press.assert_called_once_with(key, _pause=False)


def test_right_drag_and_double_click_are_exclusive():
    api = Mock()
    router = Router(api)
    router.dispatch(Action("right_drag"))
    router.release()
    api.mouseDown.assert_called_once_with(button="right", _pause=False)
    api.mouseUp.assert_called_once_with(button="right", _pause=False)
    router.dispatch(Action("double_click"))
    assert api.click.call_count == 1 and api.click.call_args.kwargs["clicks"] == 2


def test_volume_service_failure_and_clamping(monkeypatch):
    from pycaw.pycaw import AudioUtilities
    from controllers.volume_controller import AudioUnavailable, VolumeController
    device = Mock()
    device.EndpointVolume.GetMasterVolumeLevelScalar.return_value = .99
    monkeypatch.setattr(AudioUtilities, "GetSpeakers", lambda: device)
    volume = VolumeController()
    volume.perform("volume_up")
    device.EndpointVolume.SetMasterVolumeLevelScalar.assert_called_once_with(1, None)
    monkeypatch.setattr(AudioUtilities, "GetSpeakers", lambda: None)
    with pytest.raises(AudioUnavailable):
        volume.perform("mute")
