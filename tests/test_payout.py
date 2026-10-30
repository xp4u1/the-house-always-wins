import pytest

from the_house_always_wins.payout import (
    MATCH_MULTIPLIERS,
    payline_payout_cents,
    spin_payout_cents,
)
from the_house_always_wins.symbols import PAYOUTS

CHERRY = "🍒"
LEMON = "🍋"
SEVEN = "7️⃣"
STAKE = 100


def reels_from_rows(top, middle, bottom):
    """Build reel columns from the three visible rows, each five symbols long."""
    return [[top[j], middle[j], bottom[j]] for j in range(5)]


@pytest.mark.parametrize("run_length", [3, 4, 5])
def test_paying_run_pays_symbol_payout_times_multiplier(run_length):
    symbols = [SEVEN] * run_length + [LEMON] * (5 - run_length)
    assert payline_payout_cents(symbols, STAKE) == (
        STAKE * PAYOUTS[SEVEN] * MATCH_MULTIPLIERS[run_length] // 100
    )


@pytest.mark.parametrize("symbols", [
    [CHERRY, CHERRY, LEMON, CHERRY, LEMON],
    [CHERRY, CHERRY, LEMON, CHERRY, CHERRY],
    [LEMON, CHERRY, LEMON, CHERRY, LEMON],
])
def test_runs_that_are_too_short_do_not_pay(symbols):
    assert payline_payout_cents(symbols, STAKE) == 0


@pytest.mark.parametrize("start, run_length", [(0, 3), (1, 3), (2, 3), (0, 4), (1, 4), (0, 5)])
def test_run_pays_wherever_it_starts(start, run_length):
    symbols = [LEMON] * start + [SEVEN] * run_length
    symbols += [CHERRY] * (5 - len(symbols))
    assert payline_payout_cents(symbols, STAKE) == (
        STAKE * PAYOUTS[SEVEN] * MATCH_MULTIPLIERS[run_length] // 100
    )


def test_spin_with_no_wins_pays_nothing():
    reels = reels_from_rows(
        [CHERRY, LEMON, SEVEN, CHERRY, LEMON],
        [LEMON, SEVEN, CHERRY, LEMON, SEVEN],
        [SEVEN, CHERRY, LEMON, SEVEN, CHERRY],
    )
    assert spin_payout_cents(reels, STAKE) == 0


def test_single_win_on_the_middle_payline():
    reels = reels_from_rows(
        [CHERRY, LEMON, SEVEN, CHERRY, LEMON],
        [SEVEN, SEVEN, SEVEN, LEMON, CHERRY],
        [LEMON, CHERRY, LEMON, SEVEN, SEVEN],
    )
    assert spin_payout_cents(reels, STAKE) == (
        STAKE * PAYOUTS[SEVEN] * MATCH_MULTIPLIERS[3] // 100
    )


def test_simultaneous_wins_on_top_and_bottom_paylines_are_summed():
    reels = reels_from_rows(
        [CHERRY, CHERRY, CHERRY, LEMON, SEVEN],
        [LEMON, SEVEN, CHERRY, SEVEN, LEMON],
        [SEVEN] * 5,
    )
    assert spin_payout_cents(reels, STAKE) == (
        STAKE * PAYOUTS[CHERRY] * MATCH_MULTIPLIERS[3] // 100
        + STAKE * PAYOUTS[SEVEN] * MATCH_MULTIPLIERS[5] // 100
    )


def test_all_three_paylines_win():
    reels = reels_from_rows(
        [LEMON] * 3 + [CHERRY] * 2,
        [CHERRY] * 4 + [LEMON],
        [SEVEN] * 3 + [CHERRY] * 2,
    )
    assert spin_payout_cents(reels, STAKE) == (
        STAKE * PAYOUTS[LEMON] * MATCH_MULTIPLIERS[3] // 100
        + STAKE * PAYOUTS[CHERRY] * MATCH_MULTIPLIERS[4] // 100
        + STAKE * PAYOUTS[SEVEN] * MATCH_MULTIPLIERS[3] // 100
    )


def test_each_payline_pays_once_for_its_longest_run():
    reels = reels_from_rows([SEVEN] * 5, [LEMON] * 5, [CHERRY] * 5)
    assert spin_payout_cents(reels, STAKE) == (
        STAKE * PAYOUTS[SEVEN] * MATCH_MULTIPLIERS[5] // 100
        + STAKE * PAYOUTS[LEMON] * MATCH_MULTIPLIERS[5] // 100
        + STAKE * PAYOUTS[CHERRY] * MATCH_MULTIPLIERS[5] // 100
    )


def test_payout_is_whole_cents():
    reels = reels_from_rows([CHERRY] * 3 + [LEMON] * 2, [LEMON] * 5, [LEMON] * 5)
    assert isinstance(spin_payout_cents(reels, 1), int)
