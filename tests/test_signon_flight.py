"""Joining a ship from ashore: where the journey began (city and a rounded position) is kept with the
contract, and the sign-on card draws the flight from there to the sign-on port."""
import pytest

from app.services.flight import distance_km, great_circle

IZMIR = {"city": "Izmir", "lat": 38.42387, "lon": 27.14283}


def contract(ports, **extra):
    return {
        "company": "Blue Line",
        "rank": "Second Engineer",
        "start_date": "2025-03-01",
        "vessel": {"name": "MV AEGEAN"},
        "sign_on_port_id": ports["istanbul"].id,
        **extra,
    }


def test_the_position_is_rounded_before_it_is_kept(auth_client, ports):
    response = auth_client.post("/contracts", json=contract(ports, departure=IZMIR))

    assert response.status_code == 201
    # About 10 km: enough for a chart, never an address
    assert response.json()["departure"] == {"city": "Izmir", "lat": 38.4, "lon": 27.1}


def test_a_contract_needs_no_departure(auth_client, ports):
    response = auth_client.post("/contracts", json=contract(ports))

    assert response.status_code == 201
    assert response.json()["departure"] is None


@pytest.mark.parametrize("departure", [
    {"city": "Izmir"},
    {"lat": 38.4, "lon": 27.1},
    {"city": "  ", "lat": 38.4, "lon": 27.1},
    {"city": "Izmir", "lat": 91, "lon": 27.1},
    {"city": "Izmir", "lat": 38.4, "lon": 181},
])
def test_a_half_or_impossible_departure_is_refused(auth_client, ports, departure):
    response = auth_client.post("/contracts", json=contract(ports, departure=departure))

    assert response.status_code == 422


def test_it_can_be_added_later_and_removed(auth_client, ports):
    contract_id = auth_client.post("/contracts", json=contract(ports)).json()["id"]

    added = auth_client.patch(f"/contracts/{contract_id}", json={"departure": IZMIR})
    assert added.json()["departure"]["city"] == "Izmir"

    # Changing something else leaves it alone
    other = auth_client.patch(f"/contracts/{contract_id}", json={"company": "Red Line"})
    assert other.json()["departure"]["city"] == "Izmir"

    removed = auth_client.patch(f"/contracts/{contract_id}", json={"departure": None})
    assert removed.status_code == 200
    assert removed.json()["departure"] is None


def test_the_card_shows_the_flight_from_the_city_to_the_port(auth_client, ports):
    contract_id = auth_client.post("/contracts", json=contract(ports, departure=IZMIR)).json()["id"]

    card = auth_client.get(f"/share-cards/contracts/{contract_id}/sign-on").json()

    assert card["from_city"] == "Izmir"
    assert 300 < card["flight_km"] < 360
    assert "IZMIR" in card["map_svg"] and "ISTANBUL" in card["map_svg"]
    assert 'class="flight"' in card["map_svg"] and 'class="plane"' in card["map_svg"]
    # The position itself is nowhere on the card
    assert "38.4" not in str({k: v for k, v in card.items() if k != "map_svg"})


def test_without_a_departure_the_card_is_as_before(auth_client, ports):
    contract_id = auth_client.post("/contracts", json=contract(ports)).json()["id"]

    card = auth_client.get(f"/share-cards/contracts/{contract_id}/sign-on").json()

    assert card["from_city"] is None and card["flight_km"] is None
    assert 'class="plane"' not in card["map_svg"]


def test_already_in_the_port_there_is_no_flight_to_draw(auth_client, ports):
    here = {"city": "Istanbul", "lat": 41.0, "lon": 29.0}
    contract_id = auth_client.post("/contracts", json=contract(ports, departure=here)).json()["id"]

    card = auth_client.get(f"/share-cards/contracts/{contract_id}/sign-on").json()

    assert card["from_city"] is None
    assert 'class="plane"' not in card["map_svg"]


def test_the_shortest_way_over_the_globe_bends_north(auth_client):
    # London to Tokyo: about 9 560 km, over the far north, not along the parallels
    london, tokyo = (-0.13, 51.5), (139.7, 35.7)
    points = great_circle(london, tokyo, 64)

    assert points[0] == pytest.approx(london, abs=1e-6)
    assert points[-1] == pytest.approx(tokyo, abs=1e-6)
    assert max(lat for _, lat in points) > 65
    assert distance_km(london, tokyo) == pytest.approx(9560, rel=0.01)


def test_a_flight_across_the_pacific_does_not_jump_across_the_map(auth_client):
    points = great_circle((139.7, 35.7), (-122.4, 37.8), 64)

    steps = [abs(b[0] - a[0]) for a, b in zip(points, points[1:])]
    assert max(steps) < 10
