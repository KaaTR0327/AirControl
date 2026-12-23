import ctypes


class KeyboardController:
    def __init__(self, api):
        self.api = api
        self.ctrl = False

    def press(self, key):
        self.api.press(key, _pause=False)

    def zoom(self, amount):
        self.ctrl = True
        try:
            self.api.keyDown("ctrl", _pause=False)
            self.api.scroll(amount, _pause=False)
        finally:
            self.release()

    def release(self):
        if self.ctrl:
            try:
                self.api.keyUp("ctrl", _pause=False)
            except Exception:
                ctypes.windll.user32.keybd_event(0x11, 0, 0x0002, 0)
            self.ctrl = False
