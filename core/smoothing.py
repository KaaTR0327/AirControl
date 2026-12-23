from math import dist

from core.hand_detector import Point


def clamp(value: float, low=0.0, high=1.0) -> float:
    return min(high, max(low, value))


def map_point(point: Point, region: list[float], sensitivity: float) -> Point:
    left, top, right, bottom = region
    def axis(value, start, end):
        fraction = clamp((value - start) / (end - start))
        centered = 2 * fraction - 1
        # Vary gain near the center while keeping both edges reachable.
        return clamp(0.5 + 0.5 * centered * (sensitivity + (1 - sensitivity) * abs(centered)))
    return axis(point[0], left, right), axis(point[1], top, bottom)


def screen_point(point: Point, width: int, height: int) -> tuple[int, int]:
    # Leave the physical corners available to trigger PyAutoGUI's fail-safe.
    return tuple(round(1 + clamp(v) * (n - 3)) for v, n in zip(point, (width, height)))


class Smoother:
    def __init__(self, settings: dict):
        self.settings = settings
        self.position: Point | None = None
        self.time = 0.0

    def update(self, point: Point, now: float) -> Point:
        s = self.settings
        target = map_point(point, s["region"], s["sensitivity"])
        dt = clamp(now - self.time, 0.001, 0.15)
        self.time = now
        if self.position is None:
            self.position = target
        else:
            distance = dist(self.position, target)
            if distance > s["dead_zone"]:
                gain = 1 - s["smoothing"] ** (dt * 30)
                gain = clamp(gain + s["acceleration"] * min(distance / dt, 2))
                self.position = tuple(a + (b - a) * gain for a, b in zip(self.position, target))
        return self.position
