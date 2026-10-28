from collections import Counter

from the_house_always_wins.symbols import (
    PAYOUTS,
    REEL_COUNT,
    STRIP,
    STRIP_INDEX_BIT_COUNT,
    STRIP_LENGTH,
    SYMBOLS,
    VISIBLE_ROWS_PER_REEL,
    _de_bruijn_sequence,
)


def windows(strip, length):
    """Every cyclic run of `length` symbols on the strip."""
    return [
        tuple(strip[(start + offset) % len(strip)] for offset in range(length))
        for start in range(len(strip))
    ]


def test_symbols_are_distinct():
    assert len(SYMBOLS) == 16
    assert len(set(SYMBOLS)) == 16


def test_paytable_has_a_payout_for_every_symbol():
    assert set(PAYOUTS) == set(SYMBOLS)


def test_strip_is_addressed_by_twelve_bits():
    assert STRIP_LENGTH == 16 ** VISIBLE_ROWS_PER_REEL == 4096
    assert STRIP_INDEX_BIT_COUNT == 12


def test_every_visible_window_occurs_exactly_once_on_the_strip():
    found = windows(STRIP, VISIBLE_ROWS_PER_REEL)
    assert len(set(found)) == STRIP_LENGTH


def test_every_symbol_is_the_centre_symbol_equally_often():
    centre = Counter(window[VISIBLE_ROWS_PER_REEL // 2] for window in windows(STRIP, VISIBLE_ROWS_PER_REEL))
    assert set(centre.values()) == {STRIP_LENGTH // len(SYMBOLS)}


def test_reel_count_is_five():
    assert REEL_COUNT == 5


def test_de_bruijn_sequence_contains_every_window_once():
    sequence = _de_bruijn_sequence(2, 3)
    assert len(sequence) == 8
    assert len(set(windows(sequence, 3))) == 8
