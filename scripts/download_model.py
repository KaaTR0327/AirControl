"""Fetch Google's versioned MediaPipe model once during setup."""
from hashlib import file_digest
from pathlib import Path
import shutil
import sys
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

MODEL = Path(__file__).resolve().parents[1] / "models" / "hand_landmarker.task"
URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
       "hand_landmarker/float16/1/hand_landmarker.task")


SHA256 = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"


def validate(file: Path) -> bool:
    try:
        with file.open("rb") as data:
            if file_digest(data, "sha256").hexdigest() != SHA256:
                return False
        with ZipFile(file) as bundle:
            return ({"hand_detector.tflite", "hand_landmarks_detector.tflite"}
                    <= set(bundle.namelist()) and bundle.testzip() is None)
    except (OSError, BadZipFile):
        return False


def download() -> None:
    if validate(MODEL):
        print("Hand Landmarker model ready.")
        return
    MODEL.parent.mkdir(exist_ok=True)
    temp = MODEL.with_suffix(".part")
    try:
        with urlopen(URL, timeout=60) as response, temp.open("wb") as output:
            shutil.copyfileobj(response, output)
        if not validate(temp):
            raise ValueError("Invalid or incomplete model archive")
        temp.replace(MODEL)
        print("Downloaded and verified Hand Landmarker.")
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        download()
    except (OSError, ValueError) as error:
        sys.exit(f"Model setup failed ({error}). Check internet access and retry setup.bat.")
