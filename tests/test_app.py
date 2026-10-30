import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from the_house_always_wins import app as app_module
from the_house_always_wins.app import (
    FLAG,
    FLAG_THRESHOLD_CENTS,
    ROULETTE_PAYOUT_MULTIPLIER,
    START_BALANCE_CENTS,
    SPIN_COST_CENTS,
    TABLE_LIMIT_CENTS,
    RouletteBetRequest,
    create_session,
    get_reel_strip,
    get_session,
    get_vip_flag,
    place_roulette_bet,
    spin_reels,
)
from the_house_always_wins.payout import MATCH_MULTIPLIERS, spin_payout_cents
from the_house_always_wins.symbols import (
    PAYOUTS,
    REEL_COUNT,
    STRIP,
    STRIP_INDEX_BIT_COUNT,
    SYMBOLS,
    VISIBLE_ROWS_PER_REEL,
)

SEVEN = "7️⃣"


class FakeRNG:
    """Returns a fixed list of 64-bit draws, in order."""

    def __init__(self, draws):
        self.draws = iter(draws)

    def next(self):
        return next(self.draws)


@pytest.fixture
def session_id():
    new_id = create_session()["session_id"]
    yield new_id
    app_module.sessions.pop(new_id, None)


def stop_draw(stop_index):
    """A draw whose high bits select the given stop on the strip."""
    return stop_index << (64 - STRIP_INDEX_BIT_COUNT)


def test_strip_endpoint_publishes_symbols_strip_window_and_reels():
    info = get_reel_strip()
    assert info == {
        "symbols": SYMBOLS,
        "strip": STRIP,
        "window": VISIBLE_ROWS_PER_REEL,
        "reels": REEL_COUNT,
    }


def test_create_session_returns_id_and_starting_balance(session_id):
    assert app_module.sessions[session_id].balance_cents == START_BALANCE_CENTS
    assert create_session()["balance"] == START_BALANCE_CENTS


def test_unknown_session_is_404():
    with pytest.raises(HTTPException) as error:
        get_session("nope")
    assert error.value.status_code == 404


def test_spin_charges_cost_and_credits_the_payout(session_id):
    result = spin_reels(session_id)
    assert result["win"] == spin_payout_cents(result["reels"], SPIN_COST_CENTS)
    assert result["balance"] == START_BALANCE_CENTS - SPIN_COST_CENTS + result["win"]
    assert app_module.sessions[session_id].balance_cents == result["balance"]


def test_spin_returns_one_column_per_reel(session_id):
    reels = spin_reels(session_id)["reels"]
    assert len(reels) == REEL_COUNT
    assert all(len(column) == VISIBLE_ROWS_PER_REEL for column in reels)


def test_forced_top_payline_win_is_credited(session_id):
    seven_stops = [index for index, symbol in enumerate(STRIP) if symbol == SEVEN][:REEL_COUNT]
    app_module.sessions[session_id].random_number_generator = FakeRNG(
        [stop_draw(index) for index in seven_stops]
    )
    result = spin_reels(session_id)
    assert [column[0] for column in result["reels"]] == [SEVEN] * REEL_COUNT
    assert result["win"] >= SPIN_COST_CENTS * PAYOUTS[SEVEN] * MATCH_MULTIPLIERS[5] // 100
    assert result["balance"] == START_BALANCE_CENTS - SPIN_COST_CENTS + result["win"]


def test_spin_with_insufficient_balance_is_400(session_id):
    app_module.sessions[session_id].balance_cents = SPIN_COST_CENTS - 1
    with pytest.raises(HTTPException) as error:
        spin_reels(session_id)
    assert error.value.status_code == 400
    assert app_module.sessions[session_id].balance_cents == SPIN_COST_CENTS - 1


def test_spin_with_unknown_session_is_404():
    with pytest.raises(HTTPException) as error:
        spin_reels("nope")
    assert error.value.status_code == 404


@pytest.mark.parametrize("body", [
    {"bet": 0, "number": 1},
    {"bet": TABLE_LIMIT_CENTS + 1, "number": 1},
    {"bet": 5, "number": 37},
    {"bet": 5, "number": -1},
    {"bet": "5", "number": 1},
    {"bet": 5.0, "number": 1},
])
def test_bet_request_rejects_invalid_values(body):
    with pytest.raises(ValidationError):
        RouletteBetRequest(**body)


def test_winning_roulette_bet_pays_thirty_six_times_the_stake(session_id):
    # One bounce count of 0, then a pocket draw that lands on pocket 5.
    app_module.sessions[session_id].random_number_generator = FakeRNG([0, 5 << 32])
    result = place_roulette_bet(session_id, RouletteBetRequest(bet=1_000, number=5))
    assert result["pocket"] == 5
    assert result["won"] is True
    assert result["balance"] == START_BALANCE_CENTS - 1_000 + 1_000 * ROULETTE_PAYOUT_MULTIPLIER


def test_losing_roulette_bet_loses_the_stake(session_id):
    app_module.sessions[session_id].random_number_generator = FakeRNG([0, 5 << 32])
    result = place_roulette_bet(session_id, RouletteBetRequest(bet=1_000, number=4))
    assert result["won"] is False
    assert result["balance"] == START_BALANCE_CENTS - 1_000


def test_roulette_consumes_bounce_draws_before_the_pocket(session_id):
    # Two bounces: the draw of 2 is followed by two discarded draws, then the pocket draw.
    app_module.sessions[session_id].random_number_generator = FakeRNG([2, 111, 222, 7 << 32])
    result = place_roulette_bet(session_id, RouletteBetRequest(bet=10, number=7))
    assert result["pocket"] == 7
    assert result["won"] is True


def test_roulette_with_bet_above_balance_is_400(session_id):
    app_module.sessions[session_id].balance_cents = 99
    with pytest.raises(HTTPException) as error:
        place_roulette_bet(session_id, RouletteBetRequest(bet=100, number=1))
    assert error.value.status_code == 400


def test_vip_flag_below_threshold_is_403(session_id):
    with pytest.raises(HTTPException) as error:
        get_vip_flag(session_id)
    assert error.value.status_code == 403


def test_vip_flag_at_threshold_returns_flag(session_id):
    app_module.sessions[session_id].balance_cents = FLAG_THRESHOLD_CENTS
    assert get_vip_flag(session_id) == {"flag": FLAG}


def test_vip_flag_with_unknown_session_is_404():
    with pytest.raises(HTTPException) as error:
        get_vip_flag("nope")
    assert error.value.status_code == 404
