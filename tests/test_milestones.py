from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.services.continents import continent_of
from app.services.profile_stats import MILESTONES, continent_timelines


def port(id, country, lat, lon):
    return SimpleNamespace(id=id, country_code=country, lat=lat, lon=lon)


def voyage(frm, to, eosp, cosp=None):
    # A finished voyage left three days before it arrived
    return SimpleNamespace(from_port=frm, to_port=to, cosp_at=cosp or eosp - timedelta(days=3), eosp_at=eosp)


@pytest.mark.parametrize(
    "country,lat,lon,expected",
    [
        ("GB", 51.5, 0.1, "europe"),
        ("CN", 31.2, 121.5, "asia"),
        ("ZA", -33.9, 18.4, "africa"),
        ("US", 29.7, -95.0, "north_america"),
        ("BR", -23.9, -46.3, "south_america"),
        ("AU", -33.8, 151.2, "oceania"),
        ("AQ", -77.8, 166.7, "antarctica"),
        ("TR", 36.8, 34.6, "asia"),  # Mersin
        ("TR", 40.97, 28.68, "europe"),  # Ambarli, the European side of Istanbul
        ("RU", 59.9, 30.3, "europe"),  # St Petersburg
        ("RU", 43.1, 131.9, "asia"),  # Vladivostok
        ("XX", 0, 0, None),
    ],
)
def test_continent_of_a_port(country, lat, lon, expected):
    assert continent_of(port(1, country, lat, lon)) == expected


def test_sea_time_comes_in_shorter_steps():
    targets = [target for key, category, title, metric, target in MILESTONES if metric == "sea_days"]
    for step in (30, 50, 100, 150, 200, 365, 500, 750, 1000):
        assert step in targets
    assert targets == sorted(targets)


def test_every_continent_has_a_milestone_and_continental_needs_six():
    keys = {key: (metric, target) for key, category, title, metric, target in MILESTONES}
    for name in ("europe", "asia", "africa", "north_america", "south_america", "oceania", "antarctica"):
        assert keys[f"continent_{name}"] == (f"continent:{name}", 1)
    assert keys["continental"] == ("continents", 6)


def test_continents_are_counted_on_the_day_of_arrival_and_antarctica_is_not_one_of_the_six():
    mersin = port(1, "TR", 36.8, 34.6)
    rotterdam = port(2, "NL", 51.9, 4.5)
    santos = port(3, "BR", -23.9, -46.3)
    mcmurdo = port(4, "AQ", -77.8, 166.7)
    voyages = [
        voyage(rotterdam, santos, datetime(2025, 3, 10, tzinfo=timezone.utc)),
        voyage(mersin, rotterdam, datetime(2025, 2, 1, tzinfo=timezone.utc)),
        voyage(santos, mcmurdo, None, cosp=datetime(2025, 5, 20, tzinfo=timezone.utc)),  # still under way: counted today
    ]
    timelines = continent_timelines(voyages, today=date(2025, 6, 1))
    assert timelines["continent:asia"] == [(date(2025, 2, 1), 1)]
    assert timelines["continent:europe"] == [(date(2025, 2, 1), 1)]
    assert timelines["continent:south_america"] == [(date(2025, 3, 10), 1)]
    assert timelines["continent:antarctica"] == [(date(2025, 6, 1), 1)]
    assert timelines["continents"][-1] == (date(2025, 6, 1), 3)
