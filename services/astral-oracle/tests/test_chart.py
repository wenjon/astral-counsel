from datetime import date, time

import pytest
from pydantic import ValidationError

from app import chart as chart_module
from app.chart import ChartError, compute_chart
from app.schemas import ChartRequest, ChartResult


PLANET_NAMES = {
    "Sun",
    "Moon",
    "Mercury",
    "Venus",
    "Mars",
    "Jupiter",
    "Saturn",
    "Uranus",
    "Neptune",
    "Pluto",
}
MAJOR_ASPECTS = {"conjunction", "sextile", "square", "trine", "opposition"}


def test_equinox_sun_is_zero_aries():
    result = compute_chart(
        ChartRequest(
            mode="full",
            birth_date=date(2000, 3, 20),
            birth_time=time(7, 35),
            latitude=51.4779,
            longitude=0.0,
            timezone="UTC",
        )
    )

    assert result.placements["Sun"].sign == "Aries"
    assert abs(result.placements["Sun"].longitude % 30) < 0.2


def test_full_chart_contains_all_required_facts():
    result = compute_chart(
        ChartRequest(
            mode="full",
            birth_date=date(2000, 1, 1),
            birth_time=time(12, 0),
            latitude=51.4779,
            longitude=0.0,
            timezone="UTC",
        )
    )

    assert set(result.placements) == PLANET_NAMES
    assert result.precision == "exact"
    assert result.rising is not None
    assert len(result.houses) == 12
    assert all(0 <= house < 360 for house in result.houses)
    assert all(aspect["type"] in MAJOR_ASPECTS for aspect in result.aspects)
    assert all(abs(aspect["orb"]) <= 3 for aspect in result.aspects)


def test_quick_mode_has_no_rising_or_houses():
    result = compute_chart(
        ChartRequest(
            mode="quick",
            birth_date=date(1990, 5, 14),
            birth_time=None,
            latitude=30.2672,
            longitude=-97.7431,
            timezone="America/Chicago",
        )
    )

    assert result.precision == "approximate"
    assert result.rising is None
    assert result.houses == []
    assert result.aspects == []
    assert result.placements["Sun"].sign == "Taurus"


def test_quick_mode_uses_local_noon_even_when_time_is_supplied():
    without_time = compute_chart(
        ChartRequest(
            mode="quick",
            birth_date=date(1990, 5, 14),
            birth_time=None,
            latitude=30.2672,
            longitude=-97.7431,
            timezone="America/Chicago",
        )
    )
    with_time = compute_chart(
        ChartRequest(
            mode="quick",
            birth_date=date(1990, 5, 14),
            birth_time=time(23, 59),
            latitude=30.2672,
            longitude=-97.7431,
            timezone="America/Chicago",
        )
    )

    for name in PLANET_NAMES:
        assert with_time.placements[name].longitude == pytest.approx(
            without_time.placements[name].longitude, abs=0.000001
        )


def test_full_mode_without_birth_time_is_rejected():
    with pytest.raises(ValidationError, match="full mode requires birth_time"):
        ChartRequest(
            mode="full",
            birth_date=date(1990, 5, 14),
            birth_time=None,
            latitude=30.2672,
            longitude=-97.7431,
            timezone="America/Chicago",
        )


def test_dst_local_time_matches_same_utc_instant():
    local = compute_chart(
        ChartRequest(
            mode="full",
            birth_date=date(2024, 7, 1),
            birth_time=time(12, 0),
            latitude=40.7128,
            longitude=-74.0060,
            timezone="America/New_York",
        )
    )
    utc = compute_chart(
        ChartRequest(
            mode="full",
            birth_date=date(2024, 7, 1),
            birth_time=time(16, 0),
            latitude=40.7128,
            longitude=-74.0060,
            timezone="UTC",
        )
    )

    for name in PLANET_NAMES:
        assert local.placements[name].longitude == pytest.approx(
            utc.placements[name].longitude, abs=0.000001
        )


def test_hemispheres_do_not_change_geocentric_planets():
    north = compute_chart(
        ChartRequest(
            mode="full",
            birth_date=date(2000, 1, 1),
            birth_time=time(12, 0),
            latitude=51.4779,
            longitude=0.0,
            timezone="UTC",
        )
    )
    south = compute_chart(
        ChartRequest(
            mode="full",
            birth_date=date(2000, 1, 1),
            birth_time=time(23, 0),
            latitude=-33.8688,
            longitude=151.2093,
            timezone="Australia/Sydney",
        )
    )

    for name in PLANET_NAMES:
        assert north.placements[name].longitude == pytest.approx(
            south.placements[name].longitude, abs=0.000001
        )
    assert north.rising is not None
    assert south.rising is not None
    assert north.rising.longitude != pytest.approx(
        south.rising.longitude, abs=0.001
    )


def test_invalid_iana_timezone_has_domain_error():
    with pytest.raises(ChartError, match="invalid_timezone"):
        compute_chart(
            ChartRequest(
                mode="quick",
                birth_date=date(2000, 1, 1),
                birth_time=None,
                latitude=0.0,
                longitude=0.0,
                timezone="Mars/Olympus_Mons",
            )
        )


def test_nonexistent_local_time_has_domain_error():
    with pytest.raises(ChartError, match="unsupported_birth_time"):
        compute_chart(
            ChartRequest(
                mode="full",
                birth_date=date(2024, 3, 10),
                birth_time=time(2, 30),
                latitude=40.7128,
                longitude=-74.0060,
                timezone="America/New_York",
            )
        )


def test_ambiguous_dst_local_time_has_domain_error():
    with pytest.raises(ChartError, match="unsupported_birth_time"):
        compute_chart(
            ChartRequest(
                mode="full",
                birth_date=date(2024, 11, 3),
                birth_time=time(1, 30),
                latitude=40.7128,
                longitude=-74.0060,
                timezone="America/New_York",
            )
        )


def test_unsupported_house_calculation_has_domain_error():
    with pytest.raises(ChartError, match="unsupported_chart"):
        compute_chart(
            ChartRequest(
                mode="full",
                birth_date=date(2000, 1, 1),
                birth_time=time(12, 0),
                latitude=90.0,
                longitude=0.0,
                timezone="UTC",
            )
        )

@pytest.mark.parametrize(
    "timezone_name",
    ["    ", "America/Chicago\n\x08z", "America Chicago", "Etc/GMT+5 "],
)
def test_a_timezone_that_is_not_a_zone_name_has_domain_error(timezone_name):
    # A zone name is looked up as a file name: a name holding whitespace or a
    # control character is not a zone, and must not reach the zone database.
    with pytest.raises(ChartError, match="invalid_timezone"):
        compute_chart(
            ChartRequest(
                mode="quick",
                birth_date=date(2000, 1, 1),
                birth_time=None,
                latitude=0.0,
                longitude=0.0,
                timezone=timezone_name,
            )
        )


def test_a_zone_name_with_a_sign_in_it_is_a_real_zone():
    result = compute_chart(
        ChartRequest(
            mode="quick",
            birth_date=date(2000, 1, 1),
            birth_time=None,
            latitude=0.0,
            longitude=0.0,
            timezone="Etc/GMT+5",
        )
    )

    assert result.placements



def test_a_cusp_a_hair_below_zero_is_a_degree_not_a_full_turn(monkeypatch):
    # Round 24: the wheel can hand back a cusp a hair below zero, and the
    # modulo that brings it onto the wheel returns a full 360.0 for it. That is
    # the same place as 0.0, and 360.0 is not a degree this service publishes.
    def stub(julian_day, latitude, longitude, house_system):
        cusps = [-1e-15] + [12.0 + index for index in range(11)]
        return cusps, [15.0, 20.0]

    monkeypatch.setattr(chart_module.swe, "houses_ex", stub)
    result = compute_chart(
        ChartRequest(
            mode="full",
            birth_date=date(1990, 5, 14),
            birth_time=time(14, 30),
            latitude=48.85,
            longitude=2.35,
            timezone="Europe/Paris",
        )
    )

    assert result.houses[0] == 0.0
    assert all(0.0 <= cusp < 360.0 for cusp in result.houses)


def test_a_house_cusp_written_as_a_full_turn_is_not_a_chart():
    with pytest.raises(ValidationError):
        ChartResult(
            precision="exact",
            placements={},
            rising=None,
            houses=[360.0],
            aspects=[],
        )


def test_a_birth_time_the_zone_cannot_place_on_the_calendar_is_refused():
    # Round 25: the zone database gives a year-1 wall time in Europe/Berlin a
    # historical offset that pushes the same instant into year 0, below the
    # calendar the service can name. The conversion has to answer as the birth
    # field it is, not escape as an arithmetic error.
    with pytest.raises(ChartError, match="unsupported_birth_time"):
        compute_chart(
            ChartRequest(
                mode="full",
                birth_date=date(1, 1, 1),
                birth_time=time(0, 0),
                latitude=52.0,
                longitude=13.0,
                timezone="Europe/Berlin",
            )
        )


def test_a_birth_time_a_positive_offset_zone_cannot_hold_is_refused():
    with pytest.raises(ChartError, match="unsupported_birth_time"):
        compute_chart(
            ChartRequest(
                mode="full",
                birth_date=date(1, 1, 1),
                birth_time=time(0, 0),
                latitude=31.23,
                longitude=121.47,
                timezone="Asia/Shanghai",
            )
        )
