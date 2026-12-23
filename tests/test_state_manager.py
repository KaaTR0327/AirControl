from unittest.mock import Mock

import pytest

from controllers.router import Router
from core.gesture_engine import GestureEngine
from core.state_manager import State, StateManager


def test_loss_and_stop(settings, hand):
    api = Mock()
    manager = StateManager(GestureEngine(settings), Router(api))
    assert not manager.enabled
    for lost in [True, False]:
        manager.activate()
        for i in range(6):
            manager.process([hand("pinch")], i / 10)
        api.mouseDown.assert_called_once()
        if lost:
            manager.process([], .65)
            assert manager.engine.state == State.HAND_LOST
        else:
            manager.stop()
            assert not manager.enabled
        api.mouseUp.assert_called_once()
        api.reset_mock()


def test_pending_click_cancelled(settings, hand):
    engine = GestureEngine(settings)
    for i, name in enumerate(["pinch", "pinch", "point", "point"]):
        engine.update([hand(name)], i / 10)
    assert engine.pending
    engine.update([], .4)
    assert engine.pending is None


def test_test_mode_and_error_stop(settings, hand):
    router = Mock()
    manager = StateManager(GestureEngine(settings), router)
    manager.activate(testing=True)
    manager.process([hand()], 0)
    assert manager.process([hand()], .1)
    router.dispatch.assert_not_called()
    manager.activate()
    router.dispatch.side_effect = RuntimeError
    manager.process([hand()], 0)
    with pytest.raises(RuntimeError):
        manager.process([hand()], .1)
    assert not manager.enabled
    router.release.assert_called()
