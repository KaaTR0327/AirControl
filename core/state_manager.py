"""Single authorization boundary for control, preview and emergency stop."""
from enum import Enum, auto


class State(Enum):
    IDLE = auto()
    TRACKING = auto()
    CLICK_PENDING = auto()
    DRAGGING = auto()
    SCROLLING = auto()
    PAUSED = auto()
    HAND_LOST = auto()


class StateManager:
    def __init__(self, engine, router):
        self.engine = engine
        self.router = router
        self.enabled = self.testing = False

    def activate(self, *, testing=False):
        self.stop()
        self.testing = testing
        self.enabled = not testing

    def stop(self):
        self.enabled = self.testing = False
        self.engine.reset()
        self.router.release()

    def toggle_pause(self):
        if self.enabled or self.testing:
            self.engine.pause(not self.engine.paused)
            self.router.release()

    def process(self, hands, now: float):
        if not (self.enabled or self.testing):
            return []
        try:
            events = self.engine.update(hands, now)
            for event in events:
                if event.name == "pause":
                    self.router.release()
                elif self.enabled and event.name != "resume":
                    self.router.dispatch(event)
            return events
        except Exception:
            self.stop()
            raise
