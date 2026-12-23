from collections import deque
from math import dist
from statistics import median

from core.gesture_recognizer import Pose
from core.smoothing import Smoother, clamp
from utils.helpers import validate_settings

STEPS = (
    ("Show your palm", "Face the camera with all five fingers spread."),
    ("Measure your palm", "Hold that position at your normal working distance."),
    ("Point", "Extend just your index finger."),
    ("Pinch", "Touch thumb to index. Keep the other fingers extended."),
    ("Top left", "Point at the top left of your comfortable reach."),
    ("Top right", "Reach to the top right with your index finger."),
    ("Bottom right", "Now point at the bottom right."),
    ("Bottom left", "Finish the rectangle at the bottom left."),
    ("Try the pointer", "Move your index finger and follow the purple ring. No system input is sent."),
    ("Save calibration", "Save these measurements or restart to try again."),
)
CORNERS = ((0.16, 0.16), (0.84, 0.16), (0.84, 0.84), (0.16, 0.84))


class Calibration:
    def __init__(self, settings):
        self.settings = settings.copy()
        self.step = 0
        self.samples = deque(maxlen=12)
        self.corners = []
        self.pointer = self.origin = None
        self.ready = False
        self.smoother = Smoother(self.settings)
        self.message = "Waiting for a hand"

    def feed(self, pose: Pose | None, now: float):
        if self.step == 9 or (self.ready and self.step < 8):
            # Latch a completed sample so the user can reach the Continue button.
            return
        if pose is None:
            self.samples.clear()
            self.ready = False
            self.message = "Show your selected hand"
            self.pointer = self.origin = None
            return
        i = self.step
        valid = (pose.name == "palm" if i < 2 else
                 pose.pinch < 0.45 and any(pose.fingers[1:]) if i == 3 else
                 pose.name == "point")
        if not valid:
            self.samples.clear()
            self.ready = False
            self.message = "Adjust your fingers to match the instruction"
            return
        if i == 8:
            self.pointer = self.smoother.update(pose.tip, now)
            self.origin = self.origin or self.pointer
            self.ready |= dist(self.origin, self.pointer) > 0.16
            self.message = "Movement detected" if self.ready else "Move a little farther"
            return
        sample = (pose.size, pose.pinch, *pose.tip)
        if i in range(4, 8) and self.samples and dist(self.samples[0][2:], pose.tip) > 0.045:
            self.samples.clear()
        self.samples.append(sample)
        self.ready = len(self.samples) >= 8
        self.message = "Ready to continue" if self.ready else f"Hold still · {len(self.samples)}/8"
        if i == 1:
            self.message += f"   Palm {pose.size:.1%} of frame height"
        if i == 3:
            self.message += f"   Gap {pose.pinch:.2f} palms"

    def advance(self):
        if not self.ready or self.step == 9:
            return
        i = self.step
        if i == 1:
            self.settings["palm_size"] = round(median(v[0] for v in self.samples), 4)
        if i == 3:
            self.settings["pinch"] = round(clamp(median(v[1] for v in self.samples) + 0.14,
                                                  0.20, 0.45), 3)
        if 4 <= i < 8:
            self.corners.append(tuple(median(v[j] for v in self.samples) for j in (2, 3)))
            if i == 7:
                a, b, c, d = self.corners
                region = [(a[0]+d[0])/2, (a[1]+b[1])/2, (b[0]+c[0])/2, (c[1]+d[1])/2]
                self.settings["region"] = [round(clamp(x), 3) for x in region]
                try:
                    validate_settings(self.settings)
                except ValueError:
                    self.step = 4
                    self.corners.clear()
                    self.samples.clear()
                    self.ready = False
                    self.message = "Region too small or reversed. Try all four corners again."
                    return
        self.samples.clear()
        self.step += 1
        self.ready = self.step == 9
        self.message = "Ready to save" if self.ready else "Follow the next instruction"
