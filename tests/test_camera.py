import numpy as np
import pytest

from core.camera import Latest
from core.hand_detector import Hand, HandDetector, overlay


def test_mailbox_overwrites_without_queuing_notifications():
    box = Latest()
    assert box.put(1)
    assert not box.put(2)
    assert box.take() == 2
    assert box.take() is None
    assert box.put(3)


def test_overlay_and_validation():
    frame = np.zeros((100, 100, 3), np.uint8)
    overlay(frame, [Hand(((0.5, 0.5),) * 21, "Right", 0.9)])
    assert frame.any()
    with pytest.raises(ValueError):
        Hand((), "Left")


def test_missing_model(tmp_path):
    with pytest.raises(FileNotFoundError):
        HandDetector(path=tmp_path / "missing.task")
