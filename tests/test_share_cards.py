from app.services.share_cards import MAX_PLAUSIBLE_KN, plausible_speed


def test_an_ordinary_passage_gets_its_average_speed():
    assert plausible_speed(3620, 290) == 12.5


def test_a_speed_no_ship_can_make_is_left_off_the_card():
    # 3,620 nm in 41 h would be 88 kn: the times were entered wrong
    assert plausible_speed(3620, 41) is None
    assert plausible_speed(MAX_PLAUSIBLE_KN * 10, 10) == MAX_PLAUSIBLE_KN


def test_no_distance_or_no_time_means_no_speed():
    assert plausible_speed(None, 10) is None
    assert plausible_speed(100, 0) is None
