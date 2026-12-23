import ctypes
from ctypes import wintypes

from PyQt6.QtCore import QAbstractNativeEventFilter


class Hotkeys(QAbstractNativeEventFilter):
    """Register system shortcuts for the lifetime of the visible application."""
    def __init__(self, app, stop, pause):
        super().__init__()
        self.app = app
        self.callbacks = {}
        self.failures = []
        for code, letter, callback in [(21841, "Q", stop), (21842, "P", pause)]:
            # MOD_NOREPEAT | MOD_CONTROL | MOD_ALT
            if ctypes.windll.user32.RegisterHotKey(None, code, 0x4003, ord(letter)):
                self.callbacks[code] = callback
            else:
                self.failures.append(f"Ctrl+Alt+{letter}")
        app.installNativeEventFilter(self)

    def nativeEventFilter(self, event_type, message):
        msg = wintypes.MSG.from_address(int(message))
        if msg.message == 0x0312 and msg.wParam in self.callbacks:
            self.callbacks[msg.wParam]()
            return True, 0
        return False, 0

    def close(self):
        self.app.removeNativeEventFilter(self)
        for code in self.callbacks:
            ctypes.windll.user32.UnregisterHotKey(None, code)
        self.callbacks.clear()
