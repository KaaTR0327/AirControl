from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from utils.constants import MODEL

Point = tuple[float, float]
EDGES = ((0, 1), (0, 5), (5, 9), (9, 13), (13, 17), (17, 0)) + tuple(
    (i, i + 1) for base in (1, 5, 9, 13, 17) for i in range(base, base + 3)
)


@dataclass(frozen=True, slots=True)
class Hand:
    points: tuple[Point, ...]
    side: str
    confidence: float | None = None
    aspect: float = 1.0

    def __post_init__(self):
        if len(self.points) != 21 or self.aspect <= 0 or not np.isfinite(self.points).all():
            raise ValueError("Invalid hand landmarks")


def overlay(rgb: np.ndarray, hands: list[Hand]) -> None:
    height, width = rgb.shape[:2]
    for hand in hands:
        pixels = [(round(x * width), round(y * height)) for x, y in hand.points]
        color = (34, 211, 238) if hand.side == "Right" else (168, 149, 255)
        for start, end in EDGES:
            cv2.line(rgb, pixels[start], pixels[end], color, 2, cv2.LINE_AA)
        for i, xy in enumerate(pixels):
            cv2.circle(rgb, xy, 5 if i in (4, 8, 12) else 3, (249, 250, 251), -1, cv2.LINE_AA)
        label = hand.side
        if hand.confidence is not None:
            label += f" {hand.confidence:.0%}"
        x, y = pixels[0]
        cv2.putText(rgb, label, (max(0, min(x, width - 105)), min(height - 8, y + 22)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2, cv2.LINE_AA)


class HandDetector:
    def __init__(self, threshold: float = 0.55, path: Path = MODEL):
        if not path.is_file():
            raise FileNotFoundError("Hand model missing. Run setup.bat or reinstall AirControl.")
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision

        self.mp = mp
        options = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_buffer=path.read_bytes()),
            running_mode=vision.RunningMode.VIDEO, num_hands=2,
            min_hand_detection_confidence=threshold,
            min_hand_presence_confidence=threshold, min_tracking_confidence=threshold,
        )
        self.task = vision.HandLandmarker.create_from_options(options)
        self.last_ms = -1

    def detect(self, rgb: np.ndarray, now: float, mirrored: bool) -> list[Hand]:
        self.last_ms = max(self.last_ms + 1, int(now * 1000))
        image = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb)
        result = self.task.detect_for_video(image, self.last_ms)
        hands = []
        for points, categories in zip(result.hand_landmarks, result.handedness):
            side = categories[0].category_name if categories else "Unknown"
            if not mirrored:
                side = {"Right": "Left", "Left": "Right"}.get(side, side)
            hands.append(Hand(tuple((p.x, p.y) for p in points), side,
                              categories[0].score if categories else None,
                              rgb.shape[1] / rgb.shape[0]))
        return hands

    def close(self) -> None:
        self.task.close()
