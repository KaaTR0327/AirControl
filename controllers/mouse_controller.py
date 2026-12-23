import ctypes

from core.smoothing import screen_point


class MouseController:
    def __init__(self, api):
        self.api = api
        self.held = False

    def move(self, point):
        self.api.moveTo(*screen_point(point, *self.api.size()), _pause=False)

    def down(self, button='left'):
        self.held = button
        self.api.mouseDown(button=self.held, _pause=False)

    def release(self):
        if self.held:
            try:
                self.api.mouseUp(button=self.held, _pause=False)
            except Exception:
                # A cursor at a fail-safe corner blocks even mouseUp. Release only.
                ctypes.windll.user32.mouse_event(0x0004 if self.held == "left" else 0x0010, 0, 0, 0, 0)
            self.held = False

    def click(self, kind: str):
        self.api.click(button="right" if kind == "right_click" else "left",
                       clicks=2 if kind == "double_click" else 1,
                       interval=0.035 if kind == "double_click" else 0, _pause=False)
