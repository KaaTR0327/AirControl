from controllers.keyboard_controller import KeyboardController
from controllers.media_controller import MediaController, MEDIA_KEYS
from controllers.mouse_controller import MouseController
from controllers.presentation_controller import PresentationController, SLIDE_KEYS
from controllers.volume_controller import VolumeController


class Router:
    def __init__(self, api=None):
        if api is None:
            import pyautogui as api
            api.FAILSAFE = True
        self.api = api
        self.mouse = MouseController(api)
        self.keyboard = KeyboardController(api)
        self.slides = PresentationController(self.keyboard)
        self.media = MediaController(self.keyboard)
        self.volume = VolumeController()

    def dispatch(self, event):
        name = event.name
        if name == "move":
            self.mouse.move(event.point)
        elif name in ("drag_start", "right_drag"):
            self.mouse.down("right" if name == "right_drag" else "left")
        elif name == "drop":
            self.mouse.release()
        elif name in {"left_click", "double_click", "right_click"}:
            self.mouse.click(name)
        elif name == "scroll":
            self.api.scroll(event.amount, _pause=False)
        elif name == "zoom":
            self.keyboard.zoom(event.amount)
        elif name in SLIDE_KEYS:
            self.slides.perform(name)
        elif name in MEDIA_KEYS:
            self.media.perform(name)
        elif name in ("mute", "volume_up", "volume_down"):
            self.volume.perform(name)
        elif name not in ("draw", "erase", "lift"):
            raise ValueError("Unrecognized desktop action")

    def release(self):
        try:
            self.mouse.release()
        finally:
            self.keyboard.release()
