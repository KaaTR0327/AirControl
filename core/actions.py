"""Value object shared between the temporal engine and action adapters."""
from dataclasses import dataclass

from core.hand_detector import Point


@dataclass(frozen=True, slots=True)
class Action:
    name: str
    point: Point | None = None
    amount: int = 0
