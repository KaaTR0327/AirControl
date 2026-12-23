MEDIA_KEYS = {"play_pause": "playpause", "seek_forward": "right", "seek_backward": "left"}


class MediaController:
    def __init__(self, keyboard):
        self.keyboard = keyboard

    def perform(self, name: str):
        self.keyboard.press(MEDIA_KEYS[name])
