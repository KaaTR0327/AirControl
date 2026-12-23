import logging
from logging.handlers import RotatingFileHandler

from utils.constants import LOCAL

log = logging.getLogger("AirControl")


def configure(folder=LOCAL):
    if log.handlers:
        return
    log.propagate = False
    log.setLevel(logging.INFO)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(folder / "aircontrol.log", maxBytes=256 * 1024,
                                      backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(handler)
    except OSError:
        log.addHandler(logging.NullHandler())
