from datetime import date
from types import SimpleNamespace

from app.services.share_cards import homeward_card


def contract(port=None):
    return SimpleNamespace(
        vessel=SimpleNamespace(name="JSJS"), rank="Second Officer", start_date=date(2026, 11, 25), end_date=date(2026, 11, 26), sign_on_port=port
    )


def test_a_contract_without_voyages_still_gets_a_chart_at_its_sign_on_port():
    card = homeward_card(contract(SimpleNamespace(name="Mersin", lon=34.64, lat=36.8)), [])
    assert card["map_svg"] and "MERSIN" in card["map_svg"]


def test_without_voyages_or_a_port_the_card_gets_the_open_chart():
    card = homeward_card(contract(), [])
    assert card["map_svg"] and "<path" in card["map_svg"]
