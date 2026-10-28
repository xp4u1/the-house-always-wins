"""A xorshift128 random number generator, certified 100% fair by the house.

The house commissioned a thorough audit of this generator. The auditor has since retired
to a small island with a yacht and a very long holiday. The generator is fast, it is
elegant, and it is about as unpredictable as a Monday morning in the casino's accounting
department.
"""

import hashlib

BIT_MASK = (1 << 64) - 1


class HouseRNG:
    """xorshift128 generator seeded from SHA-256 of the given seed.

    Attributes:
        first_state_word: First 64-bit half of the 128-bit state.
        second_state_word: Second 64-bit half of the 128-bit state.
    """

    def __init__(self, seed: bytes):
        """Derive the initial state from the seed.

        Args:
            seed: Entropy to hash into the state. The state is never allowed to be zero,
                because xorshift would then output zeros forever.
        """
        digest = hashlib.sha256(seed).digest()
        self.first_state_word = int.from_bytes(digest[:8], "little") or 1
        self.second_state_word = int.from_bytes(digest[8:16], "little") or 2

    def next(self) -> int:
        """Advance the generator and return the next 64-bit output.

        Returns:
            An unsigned 64-bit integer.
        """
        old_first_word, old_second_word = self.first_state_word, self.second_state_word
        self.first_state_word = old_second_word
        output = old_first_word ^ ((old_first_word << 23) & BIT_MASK)
        output ^= output >> 17
        output ^= old_second_word
        output ^= old_second_word >> 26
        self.second_state_word = output
        return output
