SLIDE_KEYS = {"start_show": "f5", "end_show": "esc", "next_slide": "right", "previous_slide": "left"}


class PresentationController:
    def __init__(self, keyboard):
        self.keyboard = keyboard

    def perform(self, name: str):
        self.keyboard.press(SLIDE_KEYS[name])
