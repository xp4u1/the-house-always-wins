"""Empirical check of the slot's win rate and return to player.

Spins the slot in-process through the app's route function, opening a fresh session
every 50 spins so the start balance never runs out. The exact values are computed from
the payout rules and printed next to the simulated ones.

Run: uv run python scripts/simulate_slot.py [spins]
"""

import sys

from the_house_always_wins.app import SPIN_COST_CENTS, create_session, spin_reels
from the_house_always_wins.payout import MATCH_MULTIPLIERS
from the_house_always_wins.symbols import PAYOUTS, SYMBOLS

SPINS = int(sys.argv[1]) if len(sys.argv) > 1 else 20_000
SPINS_PER_SESSION = 50


def exact_win_rate_and_rtp():
    """Exact per-spin win chance and return, assuming each payline is five independent symbols.

    A left-anchored run of length exactly k on one payline has probability
    (1/16)**k * (15/16) for k < 5 and (1/16)**5 for k = 5 per symbol. Three paylines
    are summed by linearity of expectation.
    """
    alphabet = len(SYMBOLS)
    win_rate_per_line = 0.0
    expected_per_line = 0.0
    for run_length, multiplier in MATCH_MULTIPLIERS.items():
        tail = (1 / alphabet) ** run_length * (
            (1 - 1 / alphabet) if run_length < 5 else 1
        )
        win_rate_per_line += alphabet * tail
        expected_per_line += sum(PAYOUTS.values()) * tail * multiplier
    return (
        1 - (1 - win_rate_per_line) ** 3,
        3 * expected_per_line,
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
    print(
        "Large variance: a single 5-of-a-kind on 7 pays 10,000 EUR, so short runs swing."
    )


if __name__ == "__main__":
    main()
