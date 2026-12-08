from enum import StrEnum
from typing import Literal

WorkoutCategory = Literal["walk", "run", "bike", "gym"]


class WorkoutStatus(StrEnum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    FINISHED = "FINISHED"
    CANCELLED = "CANCELLED"
