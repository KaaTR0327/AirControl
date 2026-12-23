"""Only compatible built-in actions can be selected. No dynamic evaluation."""
import json

from utils.constants import ROOT

DEFAULTS = json.loads((ROOT / "config/gestures.json").read_text(encoding="utf-8"))
NAMES = {
    "move": ("Index finger", "point"), "left_click": ("Index pinch", "pinch"),
    "right_click": ("Middle pinch", "middle_pinch"),
    "double_click": ("Double pinch", "pinch"), "drag_start": ("Hold pinch", "pinch"),
    "scroll": ("Two fingers vertically", "two"), "zoom": ("Two open hands", "palms"),
    "next_slide": ("Swipe right", "right"), "previous_slide": ("Swipe left", "left"),
    "start_show": ("Thumbs up", "thumb_up"), "end_show": ("Hold fist", "fist"),
    "play_pause": ("Open palm to fist", "fist"), "seek_forward": ("Swipe right", "right"),
    "seek_backward": ("Swipe left", "left"), "volume_up": ("Thumbs up", "thumb_up"),
    "volume_down": ("Thumbs down", "thumb_down"), "mute": ("Index pinch", "pinch"),
    "draw": ("Index finger", "point"), "lift": ("Two fingers", "two"),
    "erase": ("Closed fist", "fist"),
}


def options(mode: str, source: str) -> tuple[str, ...]:
    if source == "move":
        return ("move", "mirror_move")
    if source in ("zoom", "scroll"):
        return (source, "reverse_" + source)
    if source == "drag_start":
        return ("drag_start", "right_drag")
    if mode == "Desktop":
        return ("left_click", "double_click", "right_click")
    if mode == "Presentation":
        return ("next_slide", "previous_slide", "start_show", "end_show")
    if mode == "Media" and source.startswith("volume_"):
        return ("volume_up", "volume_down")
    return tuple(DEFAULTS[mode])
