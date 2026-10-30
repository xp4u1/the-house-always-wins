"""Empirical check of the slot's win rate and return to player.

Spins the slot in-process through the app's route function, opening a fresh session
every 50 spins so the start balance never runs out. The exact values are computed from
the payout rules and printed next to the simulated ones.

Run: uv run python scripts/simulate_slot.py [spins]
"""

import itertools
import sys

from the_house_always_wins.app import SPIN_COST_CENTS, create_session, spin_reels
from the_house_always_wins.payout import payline_payout_cents
from the_house_always_wins.symbols import REEL_COUNT, SYMBOLS

SPINS = int(sys.argv[1]) if len(sys.argv) > 1 else 20_000
SPINS_PER_SESSION = 50


def exact_win_rate_and_rtp():
    """Exact per-spin return, and the win chance assuming the three paylines are independent.

    Each row's symbols are independent and uniform over SYMBOLS, so enumerating every
    payline (len(SYMBOLS) ** REEL_COUNT of them) gives its exact expected payout. Three
    paylines are summed by linearity of expectation. Paylines share reels, so the win
    chance is an approximation.
    """
    alphabet = len(SYMBOLS)
    payouts = [
        payline_payout_cents([SYMBOLS[i] for i in line], SPIN_COST_CENTS)
        for line in itertools.product(range(alphabet), repeat=REEL_COUNT)
    ]
    win_rate_per_line = sum(payout > 0 for payout in payouts) / len(payouts)
    expected_per_line = sum(payouts) / len(payouts)
    return (
        1 - (1 - win_rate_per_line) ** 3,
        3 * expected_per_line / SPIN_COST_CENTS,
    )  # return as fraction of stake


def main():
    """Spin the slot SPINS times and print the simulated and exact win rate and return."""
    wins = 0
    paid = 0
    session_id = None
    for spin in range(SPINS):
        if spin % SPINS_PER_SESSION == 0:
            session_id = create_session()["session_id"]
        win = spin_reels(session_id)["win"]
        wins += win > 0
        paid += win

    exact_rate, exact_return = exact_win_rate_and_rtp()
    print(f"spins:          {SPINS}")
    print(f"win rate:       {wins / SPINS:.4%} (1 in {SPINS / wins:.1f} spins)")
    print(f"exact win rate: {exact_rate:.4%} (1 in {1 / exact_rate:.1f} spins)")
    print(f"return:         {paid / (SPINS * SPIN_COST_CENTS):.2%} of stake")
    print(f"exact return:   {exact_return:.2%} of stake")
    jackpot_eur = payline_payout_cents(["7️⃣"] * 5, SPIN_COST_CENTS) / 100
    print(
        f"Large variance: a single 5-of-a-kind on 7 pays {jackpot_eur:,.0f} EUR, so short runs swing."
    )


if __name__ == "__main__":
    main()
