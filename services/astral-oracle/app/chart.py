from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import swisseph as swe

from app.chart_terms import MAJOR_ASPECT_ANGLES, MAX_ASPECT_ORB
from app.policy import is_valid_timezone_name
from app.schemas import ChartRequest, ChartResult, Placement


SIGNS = [
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
]

PLANETS = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mercury": swe.MERCURY,
    "Venus": swe.VENUS,
    "Mars": swe.MARS,
    "Jupiter": swe.JUPITER,
    "Saturn": swe.SATURN,
    "Uranus": swe.URANUS,
    "Neptune": swe.NEPTUNE,
    "Pluto": swe.PLUTO,
}

# One table says which angles the chart measures aspects at, and the schema
# reads the same table, so the two cannot drift apart.
MAJOR_ASPECTS = [(angle, name) for name, angle in MAJOR_ASPECT_ANGLES.items()]


def _wheel_degree(value: float) -> float:
    """A degree on the wheel, never a full turn past its start."""
    # A cusp a hair below zero comes out of the modulo as 360.0, which is the
    # same place on the wheel as 0.0 and is not a degree this service publishes.
    degree = float(value) % 360
    return 0.0 if degree >= 360 else degree


class ChartError(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _placement(longitude: float) -> Placement:
    normalized = _wheel_degree(round(longitude, 3))
    sign_index = int(normalized // 30)
    return Placement(
        longitude=normalized,
        sign=SIGNS[sign_index],
        degree_in_sign=normalized % 30,
    )


def _julian_day(request: ChartRequest) -> float:
    if not is_valid_timezone_name(request.timezone):
        # A zone name is opened as a file by the zone database, so a name holding
        # a space or a control character raises an operating system error instead
        # of answering. It is refused as the birth field it is.
        raise ChartError("invalid_timezone")
    try:
        zone = ZoneInfo(request.timezone)
    except (ValueError, ZoneInfoNotFoundError, OSError) as exc:
        raise ChartError("invalid_timezone") from exc

    local_time = time(12, 0) if request.mode == "quick" else request.birth_time
    local_dt = datetime.combine(request.birth_date, local_time)
    aware_fold_zero = local_dt.replace(tzinfo=zone, fold=0)
    aware_fold_one = local_dt.replace(tzinfo=zone, fold=1)
    try:
        utc = aware_fold_zero.astimezone(timezone.utc)
        utc_fold_one = aware_fold_one.astimezone(timezone.utc)
    except (OverflowError, ValueError) as exc:
        # The zone database carries offsets from before the calendar this
        # service can name: a year-1 wall time in Europe/Berlin or Asia/Shanghai
        # lands in year 0 UTC, which is no date at all. A birth time the zone
        # cannot place is the birth field it is, not a server failure.
        raise ChartError("unsupported_birth_time") from exc

    # ZoneInfo can attach an offset to a wall time that did not exist locally.
    if utc.astimezone(zone).replace(tzinfo=None) != local_dt:
        raise ChartError("unsupported_birth_time")

    if utc != utc_fold_one:
        raise ChartError("unsupported_birth_time")

    utc_hours = utc.hour + utc.minute / 60 + utc.second / 3600
    return swe.julday(utc.year, utc.month, utc.day, utc_hours)


def compute_chart(request: ChartRequest) -> ChartResult:
    julian_day = _julian_day(request)

    try:
        placements = {
            name: _placement(swe.calc_ut(julian_day, planet)[0][0])
            for name, planet in PLANETS.items()
        }
    except swe.Error as exc:
        raise ChartError("unsupported_chart") from exc

    if request.mode == "quick":
        return ChartResult(
            precision="approximate",
            placements=placements,
            rising=None,
            houses=[],
            aspects=[],
        )

    try:
        cusps, ascmc = swe.houses_ex(
            julian_day,
            request.latitude,
            request.longitude,
            b"P",
        )
    except swe.Error as exc:
        raise ChartError("unsupported_chart") from exc

    return ChartResult(
        precision="exact",
        placements=placements,
        rising=_placement(ascmc[0]),
        houses=[_wheel_degree(cusp) for cusp in cusps],
        aspects=_major_aspects(placements),
    )


def _major_aspects(
    placements: dict[str, Placement],
) -> list[dict[str, str | float]]:
    aspects = []
    names = list(placements)

    for left_index, left_name in enumerate(names):
        for right_name in names[left_index + 1 :]:
            raw_delta = abs(
                placements[left_name].longitude
                - placements[right_name].longitude
            )
            angle = min(raw_delta % 360, 360 - raw_delta % 360)

            for target, aspect_name in MAJOR_ASPECTS:
                if abs(angle - target) <= MAX_ASPECT_ORB:
                    aspects.append(
                        {
                            "left": left_name,
                            "right": right_name,
                            "type": aspect_name,
                            "orb": round(angle - target, 2),
                        }
                    )

    return aspects
