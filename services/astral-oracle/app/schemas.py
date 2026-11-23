from datetime import date, time
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ChartRequest(BaseModel):
    mode: Literal["full", "quick"]
    birth_date: date
    birth_time: time | None = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    timezone: str = Field(min_length=1)

    @model_validator(mode="after")
    def full_mode_requires_birth_time(self):
        if self.mode == "full" and self.birth_time is None:
            raise ValueError("full mode requires birth_time")
        return self


class Placement(BaseModel):
    longitude: float
    sign: str
    degree_in_sign: float


class ChartResult(BaseModel):
    precision: Literal["exact", "approximate"]
    placements: dict[str, Placement]
    rising: Placement | None
    houses: list[float]
    aspects: list[dict[str, str | float]]
