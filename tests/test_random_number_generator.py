import pytest

from the_house_always_wins import random_number_generator as rng_module
from the_house_always_wins.random_number_generator import BIT_MASK, HouseRNG


def test_same_seed_gives_same_stream():
    first, second = HouseRNG(b"seed"), HouseRNG(b"seed")
    assert [first.next() for _ in range(10)] == [second.next() for _ in range(10)]


def test_different_seeds_give_different_streams():
    assert HouseRNG(b"a").next() != HouseRNG(b"b").next()


def test_outputs_are_unsigned_64_bit():
    generator = HouseRNG(b"seed")
    assert all(0 <= generator.next() <= BIT_MASK for _ in range(1000))


def test_state_is_never_zero_even_if_the_digest_is_zero(monkeypatch):
    class ZeroDigest:
        def digest(self):
            return bytes(32)

    monkeypatch.setattr(rng_module.hashlib, "sha256", lambda seed: ZeroDigest())
    generator = HouseRNG(b"ignored")
    assert (generator.first_state_word, generator.second_state_word) == (1, 2)
    assert any(generator.next() for _ in range(4))


@pytest.mark.parametrize("seed", [b"", b"x" * 16])
def test_accepts_any_seed_bytes(seed):
    assert 0 <= HouseRNG(seed).next() <= BIT_MASK
