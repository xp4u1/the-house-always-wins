"""Payout rules for the slot machine: three paylines, match lengths and multipliers.

The visible window has a top, middle and bottom row, and each row is a payline. A payline
pays for an unbroken run of identical symbols that starts on the leftmost reel. Five reels
can hold at most one run of three or more, so each payline pays at most once.

Payouts are whole cents: stake * PAYOUTS[symbol] * MATCH_MULTIPLIERS[run length].
With these multipliers the slot returns above 90% of the stake in the long run.
"""

from the_house_always_wins.symbols import PAYOUTS, VISIBLE_ROWS_PER_REEL

# Multiplier on the symbol's PAYOUTS value, keyed by the run length on a payline.
MATCH_MULTIPLIERS = {3: 2, 4: 10, 5: 100}


def payline_payout_cents(symbols: list[str], stake_cents: int) -> int:
    """Pay for the left-anchored run of identical symbols on one payline.

    Args:
        symbols: The payline's symbols, from the leftmost reel to the rightmost.
        stake_cents: The stake of the spin, in cents.

    Returns:
        The payout in cents, or 0 if the run is shorter than the shortest paying run.
    """
    run_length = 1
    while run_length < len(symbols) and symbols[run_length] == symbols[0]:
        run_length += 1
    multiplier = MATCH_MULTIPLIERS.get(run_length, 0)
    return stake_cents * PAYOUTS[symbols[0]] * multiplier


def spin_payout_cents(reel_columns: list[list[str]], stake_cents: int) -> int:
    """Sum the payouts of the top, middle and bottom paylines of one spin.

    Args:
        reel_columns: One column per reel, each holding the visible symbols top to bottom.
        stake_cents: The stake of the spin, in cents.

    Returns:
        The total payout in cents.
    """
    return sum(
        payline_payout_cents([column[row] for column in reel_columns], stake_cents)
        for row in range(VISIBLE_ROWS_PER_REEL)
    )
