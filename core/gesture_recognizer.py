"""Classify a single image. No clocks or desktop I/O."""
from dataclasses import dataclass
from math import acos, degrees, dist

from core.hand_detector import Hand, Point
from core.smoothing import clamp


def angle(a: Point, b: Point, c: Point) -> float:
    ab, bc = dist(a, b), dist(b, c)
    if ab * bc < 1e-10:
        return 0
    cosine = (ab * ab + bc * bc - dist(a, c) ** 2) / (2 * ab * bc)
    return degrees(acos(clamp(cosine, -1, 1)))


@dataclass(frozen=True, slots=True)
class Pose:
    name: str
    tip: Point
    palm: Point
    size: float
    pinch: float
    fingers: tuple[bool, ...]
    aspect: float = 1.0


def recognize(hand: Hand, threshold: float = 0.28, previous: str = "") -> Pose:
    p = [(x * hand.aspect, y) for x, y in hand.points]
    size = max(dist(p[0], p[9]), dist(p[5], p[17]), 1e-6)
    # Use the wrist-to-knuckle direction, independent of in-plane rotation or hand.
    axis = (p[9][0] - p[0][0], p[9][1] - p[0][1])
    def extended(i: int) -> bool:
        projection = sum((p[i][j] - p[i-2][j]) * axis[j] for j in (0, 1))
        return (angle(p[i-3], p[i-2], p[i]) > 146
                and angle(p[i-2], p[i-1], p[i]) > 140
                and dist(p[0], p[i]) > dist(p[0], p[i-2]) + 0.09 * size
                and projection > -0.05 * size ** 2)

    fingers = tuple(extended(i) for i in (8, 12, 16, 20))
    thumb = angle(p[2], p[3], p[4]) > 135 and dist(p[4], p[9]) > 0.55 * size
    dx, dy = p[4][0] - p[2][0], p[4][1] - p[2][1]
    index, middle = (dist(p[4], p[i]) / size for i in (8, 12))
    near_index = index < threshold * (1.42 if previous == "pinch" else 1)
    near_middle = middle < threshold * (1.42 if previous == "middle_pinch" else 1)
    # A thumb resting on a folded fist can touch both curled fingertips.
    folded = not any(fingers) and dist(p[4], p[0]) < size * 0.88
    if not folded and near_index and (not near_middle or index <= middle):
        name = "pinch"
    elif not folded and near_middle:
        name = "middle_pinch"
    elif all(fingers) and thumb:
        name = "palm"
    elif fingers == (True, True, False, False):
        name = "two"
    elif fingers == (True, False, False, False):
        name = "point"
    elif not any(fingers):
        if thumb and abs(dy) > max(abs(dx) * 1.25, 0.38 * size):
            name = "thumb_up" if dy < 0 else "thumb_down"
        else:
            name = "fist"
    else:
        name = "neutral"
    center = tuple((a + b) / 2 for a, b in zip(hand.points[0], hand.points[9]))
    return Pose(name, hand.points[8], center, size, index, fingers, hand.aspect)
