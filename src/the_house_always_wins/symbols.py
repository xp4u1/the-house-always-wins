"""Symbols, paytable and the public reel strip of the slot machine.

A real slot reel is a fixed strip of "virtual stops". The machine shows a window of
several symbols per reel (the payline plus the rows above and below), and the strip is
public: it is printed on the glass or in the paytable. The strip is a de Bruijn sequence
over SYMBOLS, so every run of VISIBLE_ROWS_PER_REEL symbols occurs exactly once. Seeing
the visible window therefore identifies the exact stop. No number or float is ever
exposed, only symbols.

The alphabet has 16 symbols and the window is 3 rows, so the strip has 16 ** 3 = 4096
virtual stops, and a 12-bit stop index addresses it exactly.

The paytable pays for three of a kind on the centre payline and is tuned for an
approximately 8% house edge.
"""

SYMBOLS = [
    "🍒",
    "🍋",
    "🍊",
    "🍉",
    "🍇",
    "🔔",
    "⭐",
    "✨",
    "🍀",
    "🃏",
    "👑",
    "🪙",
    "💵",
    "💰",
    "💎",
    "7️⃣",
]
VISIBLE_ROWS_PER_REEL = 3
REEL_COUNT = 5

PAYOUTS = {
    "🍒": 5,
    "🍋": 5,
    "🍊": 6,
    "🍉": 8,
    "🍇": 10,
    "🔔": 10,
    "⭐": 15,
    "✨": 15,
    "🍀": 20,
    "🃏": 25,
    "👑": 30,
    "🪙": 35,
    "💵": 40,
    "💰": 50,
    "💎": 75,
    "7️⃣": 100,
}


def _de_bruijn_sequence(alphabet_size: int, window_length: int) -> list[int]:
    """Build a de Bruijn sequence B(alphabet_size, window_length) using the FKM algorithm.

    Args:
        alphabet_size: Number of distinct symbol indices.
        window_length: Length of the runs that must each occur exactly once in the
            cyclic sequence.

    Returns:
        The sequence as a list of indices in range(alphabet_size), of length
        alphabet_size ** window_length.
    """
    necklace = [0] * alphabet_size * window_length
    sequence: list[int] = []

    def _extend_necklace(position: int, period: int) -> None:
        """Extend the necklace prefix up to position, recording it when it is complete.

        Args:
            position: Index in necklace to fill next.
            period: Current period of the prefix.
        """
        if position > window_length:
            if window_length % period == 0:
                sequence.extend(necklace[1 : period + 1])
        else:
            necklace[position] = necklace[position - period]
            _extend_necklace(position + 1, period)
            for symbol_index in range(necklace[position - period] + 1, alphabet_size):
                necklace[position] = symbol_index
                _extend_necklace(position + 1, position)

    _extend_necklace(1, 1)
    return sequence


_strip_symbol_indices = _de_bruijn_sequence(len(SYMBOLS), VISIBLE_ROWS_PER_REEL)

STRIP = [SYMBOLS[symbol_index] for symbol_index in _strip_symbol_indices]
STRIP_LENGTH = len(STRIP)
STRIP_INDEX_BIT_COUNT = STRIP_LENGTH.bit_length() - 1
assert (
    1 << STRIP_INDEX_BIT_COUNT
) == STRIP_LENGTH, "len(SYMBOLS) must be a power of two"
