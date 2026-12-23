from collections import deque
from math import dist

from core.actions import Action
from core.gesture_recognizer import Pose
from core.smoothing import Smoother


class Motion:
    """Short, bounded temporal history for two-hand zoom and open-palm swipes."""
    def __init__(self):
        self.history = deque(maxlen=32)
        self.next_swipe = self.next_volume = 0.0
        self.open_until = -1.0
        self.exit_sent = False
        self.span = None
        self.zoom_time = 0.0

    def zoom(self, first: Pose, second: Pose, now: float) -> int:
        gap = dist((first.palm[0] * first.aspect, first.palm[1]),
                   (second.palm[0] * second.aspect, second.palm[1]))
        span = gap / max(0.01, (first.size + second.size) / 2)
        if self.span is None:
            self.span = span
        if abs(span - self.span) > 0.32 and now - self.zoom_time > 0.12:
            step = 1 if span > self.span else -1
            self.span, self.zoom_time = span, now
            return step
        return 0

    def swipe(self, pose: Pose, now: float) -> int:
        self.history.append((now, pose.palm))
        while self.history and now - self.history[0][0] > 0.46:
            self.history.popleft()
        start, (x, y) = self.history[0]
        dx, dy = pose.palm[0] - x, pose.palm[1] - y
        if (now >= self.next_swipe and now - start >= 0.08 and
                abs(dx) > max(0.16, 2 * abs(dy), 0.52 * (now - start))):
            self.next_swipe = now + 0.8
            self.history.clear()
            return 1 if dx > 0 else -1
        return 0

    def action(self, mode: str, pose: Pose, now: float, changed: bool,
               duration: float, smoother: Smoother) -> list[Action]:

        name = pose.name
        if mode == "Drawing":
            if name == "point":
                return [Action("draw", smoother.update(pose.tip, now))]
            if name == "two":
                return [Action("lift", smoother.update(pose.tip, now))]
            if name == "fist":
                return [Action("erase", smoother.update(pose.palm, now))]
            return []
        if name != "fist":
            self.exit_sent = False
        if name == "palm":
            direction = self.swipe(pose, now)
            if direction:
                self.open_until = -1
                pair = (("next_slide", "previous_slide") if mode == "Presentation"
                        else ("seek_forward", "seek_backward"))
                return [Action(pair[direction < 0])]
            if duration > 0.12 and now >= self.next_swipe:
                self.open_until = now + 0.75
            return []
        self.history.clear()
        if mode == "Presentation":
            if name == "point":
                return [Action("move", smoother.update(pose.tip, now))]
            if name == "thumb_up" and changed:
                return [Action("start_show")]
            if name == "fist" and duration >= 0.8 and not self.exit_sent:
                self.exit_sent = True
                return [Action("end_show")]
        elif mode == "Media":
            if name == "fist" and changed and now <= self.open_until:
                self.open_until = -1
                return [Action("play_pause")]
            if name not in ("neutral", "fist"):
                self.open_until = -1
            if name == "pinch" and changed and now >= self.next_volume:
                self.next_volume = now + 0.45
                return [Action("mute")]
            if name in ("thumb_up", "thumb_down") and now >= self.next_volume:
                self.next_volume = now + 0.28
                return [Action("volume_up" if name == "thumb_up" else "volume_down")]
        return []
