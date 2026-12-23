"""Temporal gesture state machine. Outputs describe actions, never perform them."""
from math import dist

from core.actions import Action
from core.bindings import DEFAULTS
from core.modes import Motion
from core.gesture_recognizer import Pose, recognize
from core.hand_detector import Hand
from core.smoothing import Smoother
from core.state_manager import State


class GestureEngine:
    def __init__(self, settings: dict, bindings=None):
        self.bindings = bindings if bindings is not None else DEFAULTS
        self.settings = settings
        self.reset()

    def reset(self):
        self.state = State.IDLE
        self.paused = self.palm_locked = False
        self.side = ""
        self.last_time = None
        self.cool_until = 0.0
        self._clear_motion()

    def _clear_motion(self):
        self.motion = Motion()
        self.filter = Smoother(self.settings)
        self.raw = self.stable = ""
        self.since = self.started = 0.0
        self.anchor = None
        self.pending = self.pressed = None
        self.drag = False
        self.releasing_since = None
        self.palm_origin = None

    def pause(self, value: bool):
        self._clear_motion()
        self.paused = value
        self.state = State.PAUSED if value else State.IDLE

    def lost(self) -> list[Action]:
        if self.state == State.HAND_LOST and not self.side:
            return []
        release = self.drag
        self._clear_motion()
        self.side = ""
        self.state = State.PAUSED if self.paused else State.HAND_LOST
        return [Action("drop")] if release else []

    def select(self, hands: list[Hand]) -> Hand | None:
        side = self.settings["dominant"]
        if side == "Auto":
            side = self.side
        return next((h for h in hands if not side or h.side == side), None)

    def update(self, hands: list[Hand], now: float) -> list[Action]:
        if self.last_time is not None and not 0 <= now - self.last_time <= 0.45:
            self.last_time = now
            return self.lost()
        self.last_time = now
        hand = self.select(hands)
        if hand is None:
            return self.lost()
        self.side = hand.side
        pose = recognize(hand, self.settings["pinch"], self.raw)
        mode = self.settings["mode"]
        if mode == "Desktop" and not self.paused and len(hands) == 2 and pose.name == "palm":
            other = recognize(hands[1] if hands[0] is hand else hands[0], self.settings["pinch"])
            if other.name == "palm":
                if self.raw != "zoom":
                    release = self.drag
                    self._clear_motion()
                    self.raw, self.since = "zoom", now
                    if release:
                        return [Action("drop")]
                self.state = State.TRACKING
                amount = self.motion.zoom(pose, other, now)
                if amount and now - self.since >= self.settings["debounce"]:
                    return self.mapped(Action("zoom", amount=amount))
                return []
        events = self.step(pose, now)
        return self.mapped(events[0]) if events else []

    def mapped(self, event: Action) -> list[Action]:
        if event.name in ("pause", "resume", "drop"):
            return [event]
        bindings = self.bindings[self.settings["mode"]]
        if self.drag and event.name == "move":
            return [event] if bindings["drag_start"] else []
        target = bindings[event.name]
        if not target:
            return []
        if target == "mirror_move":
            return [Action("move", (1 - event.point[0], event.point[1]))]
        if target.startswith("reverse_"):
            return [Action(event.name, amount=-event.amount)]
        return [Action(target, event.point, event.amount)]

    def step(self, pose: Pose, now: float) -> list[Action]:
        name = pose.name
        if self.raw != name:
            self.raw, self.since = name, now
            self.palm_origin = pose.palm if name == "palm" else None
        # Release even if noisy non-pinch classifications keep alternating.
        if self.drag and name != "pinch":
            if self.releasing_since is None:
                self.releasing_since = now
            if now - self.releasing_since >= self.settings["debounce"]:
                self.drag = False
                self.pressed = self.releasing_since = None
                self.cool_until = now + self.settings["cooldown"]
                self.stable = ""
                self.state = State.TRACKING
                return [Action("drop")]
            return []
        self.releasing_since = None
        if now - self.since < self.settings["debounce"]:
            return []
        changed = self.stable != name
        if changed:
            self.stable, self.started = name, self.since
            self.anchor = None
        if name != "palm":
            self.palm_locked = False
        else:
            if dist(self.palm_origin, pose.palm) > 0.065:
                self.palm_origin, self.started = pose.palm, now
            if not self.palm_locked and now - self.started >= 1:
                self.palm_locked = True
                self.pause(not self.paused)
                return [Action("pause" if self.paused else "resume")]
        if self.paused:
            return []
        self.state = State.TRACKING
        mode = self.settings["mode"]
        if mode != "Desktop":
            return self.motion.action(mode, pose, now, changed, now - self.started, self.filter)
        return self.desktop(pose, now, changed)

    def desktop(self, pose: Pose, now: float, changed: bool) -> list[Action]:
        name = pose.name
        s = self.settings
        if name == "pinch":
            if changed and self.pending is not None and self.started > self.pending:
                self.pending = None
                self.cool_until = now + s["cooldown"]
                return [Action("left_click")]
            if changed and self.started >= self.cool_until:
                self.pressed = self.started
            if self.pressed is None:
                return []
            if self.drag:
                self.state = State.DRAGGING
                return [Action("move", self.filter.update(pose.tip, now))]
            if now - self.pressed >= s["drag_hold"]:
                self.pending = None
                self.drag = True
                self.state = State.DRAGGING
                return [Action("drag_start")]
            self.state = State.CLICK_PENDING
            return []
        if self.pressed is not None:
            start, self.pressed = self.pressed, None
            if name in ("point", "neutral"):
                if self.pending is not None and start <= self.pending:
                    self.pending = None
                    self.cool_until = now + s["cooldown"]
                    return [Action("double_click")]
                self.pending = self.started + s["double_window"]
            else:
                self.pending = None
        if self.pending is not None:
            if name not in ("point", "neutral"):
                self.pending = None
            elif now >= self.pending:
                self.pending = None
                self.cool_until = now + s["cooldown"]
                return [Action("left_click")]
            else:
                self.state = State.CLICK_PENDING
                return []
        if name == "middle_pinch" and changed and now >= self.cool_until:
            self.cool_until = now + s["cooldown"]
            return [Action("right_click")]
        if name == "point":
            return [Action("move", self.filter.update(pose.tip, now))]
        if name == "two":
            self.state = State.SCROLLING
            if self.anchor is None:
                self.anchor = pose.tip[1]
            steps = int((self.anchor - pose.tip[1]) * s["scroll_speed"])
            if steps:
                self.anchor = pose.tip[1]
                return [Action("scroll", amount=max(-6, min(6, steps)))]
        return []
