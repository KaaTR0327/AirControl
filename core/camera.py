"""One capture producer, one inference worker and two single-slot buffers."""
from dataclasses import dataclass
from threading import Event, Lock, Thread
from time import monotonic
from typing import Generic, TypeVar

import cv2
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal

from core.hand_detector import Hand, HandDetector, overlay

T = TypeVar("T")


class Latest(Generic[T]):
    def __init__(self):
        self.lock = Lock()
        self.ready = Event()
        self.item: T | None = None

    def put(self, value: T) -> bool:
        with self.lock:
            notify = self.item is None
            self.item = value
            self.ready.set()
            return notify

    def take(self) -> T | None:
        with self.lock:
            item, self.item = self.item, None
            self.ready.clear()
            return item


@dataclass(slots=True)
class Frame:
    rgb: np.ndarray
    hands: list[Hand]
    time: float
    fps: float


def cameras() -> list[str]:
    """Enumerate video inputs without opening privacy-sensitive camera streams."""
    from PyQt6.QtMultimedia import QMediaDevices

    return [device.description() for device in QMediaDevices.videoInputs()]


class Camera(QThread):
    available = pyqtSignal()
    failed = pyqtSignal(str)

    def __init__(self, settings: dict):
        super().__init__()
        self.settings = settings.copy()
        self.raw = Latest[tuple[float, np.ndarray]]()
        self.output = Latest[Frame]()
        self.stopped = Event()

    def stop(self) -> None:
        self.stopped.set()
        self.raw.ready.set()

    def fail(self, message: str) -> None:
        if not self.stopped.is_set():
            self.stop()
            self.failed.emit(message)

    def capture(self) -> None:
        cap = None
        try:
            cap = cv2.VideoCapture(self.settings["camera"], cv2.CAP_MSMF)
            if not cap.isOpened():
                self.fail("Camera unavailable. Check Windows camera permissions, close other "
                          "camera apps and select a device in Settings.")
                return
            width, height = map(int, self.settings["resolution"].split("x"))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            cap.set(cv2.CAP_PROP_FPS, 30)
            while not self.stopped.is_set():
                ok, frame = cap.read()
                if not ok or frame is None or not frame.size:
                    self.fail("Camera disconnected or busy. Reconnect it and start again.")
                    break
                self.raw.put((monotonic(), frame))
        except Exception:
            self.fail("Camera capture failed. Try a different camera or resolution in Settings.")
        finally:
            if cap is not None:
                cap.release()

    def run(self) -> None:
        detector = producer = None
        try:
            detector = HandDetector(self.settings["threshold"])
            producer = Thread(target=self.capture, daemon=True)
            producer.start()
            mirror = self.settings["mirror"]
            last, fps = None, 0.0
            while not self.stopped.is_set():
                if not self.raw.ready.wait(0.25):
                    continue
                item = self.raw.take()
                if item is None or self.stopped.is_set():
                    continue
                stamp, bgr = item
                if mirror:
                    cv2.flip(bgr, 1, bgr)
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                hands = detector.detect(rgb, stamp, mirror)
                if self.settings["landmarks"]:
                    overlay(rgb, hands)
                if last is not None and stamp > last:
                    sample = 1 / (stamp - last)
                    fps = sample if not fps else 0.9 * fps + 0.1 * sample
                last = stamp
                if not self.stopped.is_set() and self.output.put(Frame(rgb, hands, stamp, fps)):
                    self.available.emit()
        except FileNotFoundError as error:
            self.fail(str(error))
        except Exception:
            self.fail("Hand tracking failed. Verify the model and dependencies with setup.bat.")
        finally:
            self.stop()
            if producer and producer.is_alive():
                producer.join()
            if detector:
                detector.close()
