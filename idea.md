**The PRNG.** Use xorshift128+, the same family as V8’s old `Math.random`. It is a good fit for z3 for two reasons:

- The final `s0 + s1` addition makes the output non-linear over GF(2), so simple Gaussian elimination doesn’t work. Z3 handles it fine.
- There is no ready-made tool like `randcrack`, as long as you change the shift constants slightly.

```python
MASK = (1 << 64) - 1

class HouseRNG:
    def __init__(self, seed: bytes):
        h = hashlib.sha256(seed).digest()
        self.s0 = int.from_bytes(h[:8], "little") or 1
        self.s1 = int.from_bytes(h[8:16], "little") or 2

    def next(self) -> int:
        s1, s0 = self.s0, self.s1
        self.s0 = s0
        s1 ^= (s1 << 23) & MASK
        s1 ^= s1 >> 17
        s1 ^= s0
        s1 ^= s0 >> 26
        self.s1 = s1
        return (self.s0 + self.s1) & MASK
```

Seed each session with `os.urandom(16)`. That rules out seed brute-forcing, so players have to recover the state.

**Leak channel: the slot machine** (cheap bets, €1 per spin, house edge around 8%):

- Each spin draws 3 outputs. Each reel shows `STRIP[out >> 60]`.
- The reel strip is _weighted_, so one symbol maps to several indices:

```python
STRIP = ["🍒"]*5 + ["🍋"]*4 + ["🔔"]*3 + ["🍉"]*2 + ["7️⃣", "💎"]  # 16 entries
```

Players see “🍒”, not “index 3”. Each observation therefore becomes an `Or(...)` constraint carrying about 3 bits of information on average. That is the first tinkering layer. With 128 bits of state they need roughly 15–20 spins, which €100 easily covers.

**Payout channel: roulette** (straight-up pays 35:1):

- Before the result is drawn, a “ball bounce” consumes `next() & 3` extra draws. The consumption is variable, but deterministic once the state is known.
- Then `pocket = (next() >> 32) % 37`.

#### Making sure honest play can’t win, and brute force doesn’t either

This needs some care. Suppose the bet were capped only by the balance: 100 → 3,600 → 129,600 → 4.6M takes just **3 lucky spins**, a probability of 1/50,653. Scripting fresh sessions would make that brute-forceable.

Fixes:

- **Table limit of €5,000 per spin.** You win at most €175k per spin, so you need about 8–9 correct predictions in a row. The odds of doing that by luck, (1/37)^9, are negligible.
- Rate-limit session creation, or add a small proof-of-work at signup.
- All slots and roulette bets have a negative expected value, so grinding never works.

#### Intended solve path

1. Read the source and spot the xorshift128+ generator and the reel strip.
2. Play about 20 slot spins and record the symbols.
3. Model this in z3:

python

```python
from z3 import *
s0, s1 = BitVecs("s0 s1", 64)
a, b = s0, s1
S = Solver()

def step(a, b):
    x, y = a, b
    x ^= x << 23
    x ^= LShR(x, 17)      # NOT >>  (arithmetic shift in z3!)
    x ^= y
    x ^= LShR(y, 26)
    return y, x, y + x    # new s0, new s1, output

for sym in observed_symbols:   # in draw order
    a, b, out = step(a, b)
    top = Extract(63, 60, out)
    S.add(Or([top == i for i in range(16) if STRIP[i] == sym]))

assert S.check() == sat
```

4. Check that the model is unique by adding a blocking clause. If it isn’t, spin a few more times.
5. Clone the RNG locally, simulate the ball bounce, predict the pocket, and bet the maximum. Repeat about 9 times to reach the flag.

#### Built-in “tinkering” pitfalls (all intentional)

- Python’s `>>` on a z3 `BitVec` is an _arithmetic_ shift, so `LShR` is required.
- Draw order: the 3 reels per spin, plus the `s0`/`s1` swap.
- Many-to-one symbol mapping, so `Or` constraints are needed.
- Variable RNG consumption in roulette.
- Optionally, `/api/history` shows the last N results only in a _shuffled_ order, or with timestamps. That adds a bit of reconstruction work.

#### Avoiding unintended solutions

- **Store the RNG state and balance server-side** (Redis, keyed by session ID). Never put them in a cookie, even an encrypted one, because cookie replay would rewind the balance.
- Use a per-session lock or atomic Redis transactions, so parallel bets can’t race.
- Store money as integer cents. Validate `1 ≤ bet ≤ 5000`, reject floats, negatives, booleans and huge ints, and check `bet ≤ balance`.
- Read the flag from an env var and serve it only from `/vip`.

#### Difficulty variants

- **Easier:** reels show the raw 4-bit index (unique constraints), and there is no ball bounce.
- **Harder:** the only leak is the roulette pocket itself, `(out >> 32) % 37`. That requires `URem` constraints, which are slow in z3, so players need clever bit-slicing or many observations.
