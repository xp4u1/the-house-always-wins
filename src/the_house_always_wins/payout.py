"""Payout rules for the slot machine: three paylines, match lengths and multipliers.

The visible window has a top, middle and bottom row, and each row is a payline. A payline
pays for its longest unbroken run of identical symbols, wherever it starts. Five reels can
hold at most one run of three or more, so each payline pays at most once.

Payouts are whole cents: stake * PAYOUTS[symbol] * MATCH_MULTIPLIERS[run length] // 100.
With these multipliers the slot returns about 95% of the stake in the long run.
"""

from the_house_always_wins.symbols import PAYOUTS, VISIBLE_ROWS_PER_REEL

# Multiplier on the symbol's PAYOUTS value in hundredths (82 = 0.82x), keyed by run length.
MATCH_MULTIPLIERS = {3: 82, 4: 410, 5: 4100}


def payline_payout_cents(symbols: list[str], stake_cents: int) -> int:
    """Pay for the longest run of identical symbols on one payline.

    Args:
        symbols: The payline's symbols, from the leftmost reel to the rightmost.
        stake_cents: The stake of the spin, in cents.

    Returns:
        The payout in cents, or 0 if the longest run is shorter than the shortest paying run.
    """
    best_length, best_symbol = 1, symbols[0]
    run_length = 1
    for index in range(1, len(symbols)):
        run_length = run_length + 1 if symbols[index] == symbols[index - 1] else 1
        if run_length > best_length:
            best_length, best_symbol = run_length, symbols[index]
    multiplier = MATCH_MULTIPLIERS.get(best_length, 0)
    return stake_cents * PAYOUTS[best_symbol] * multiplier // 100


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
