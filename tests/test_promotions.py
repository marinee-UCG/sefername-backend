from datetime import date
from types import SimpleNamespace

from app.services.profile_stats import contract_timelines


def contract(rank, start, vessel_id=1):
    return SimpleNamespace(rank=rank, start_date=start, vessel=SimpleNamespace(id=vessel_id, vessel_type="Bulk Carrier"))


def promotions(*ranks):
    contracts = [contract(rank, date(2020 + i, 1, 1), i) for i, rank in enumerate(ranks)]
    return contract_timelines(contracts)["promotions"][-1][1]


def test_third_to_second_officer_is_a_promotion_though_the_licence_is_the_same():
    assert promotions("Third Officer", "Second Officer") == 1


def test_up_the_engine_room_ladder_each_step_counts():
    assert promotions("Fourth Engineer", "Third Engineer", "Second Engineer", "Chief Engineer") == 3


def test_the_same_rank_again_or_a_lower_one_is_no_promotion():
    assert promotions("Second Officer", "Second Officer", "Third Officer") == 0


def test_a_rank_the_ladder_does_not_know_is_left_out():
    assert promotions("Bosun", "Chief Officer") == 0
