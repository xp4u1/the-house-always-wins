# The House Always Wins

An online casino CTF challenge. Every player gets a session with €100, a slot machine and a roulette table. The flag is only handed out at the VIP lounge, which you need €1,000,000 to enter. Every game has a negative expected value, so honest play loses in the long run. The casino's "certified fair" random number generator is a plain xorshift128 without a non-linear step, though, and the slot machine shows enough of every draw to give its internal state away. Players watch a few spins, recover the generator state with z3, and then predict every roulette pocket until the house is broke.

## Running

```sh
# Install dependencies
$ uv sync

# Start the server
$ FLAG='CTF{...}' uv run the-house-always-wins

# Run unit tests
$ uv run pytest

# Run the exploit (you need to start a server in the background)
$ uv run --with z3-solver python scripts/exploit_z3.py
# or the z3-free alternative
$ uv run python scripts/exploit_gf2.py
```

Sessions live in memory, so restarting the server clears them.

## Design: From the original idea to the final challenge

The first draft used **xorshift128+**, the generator behind V8's old `Math.random`. It returns `s0 + s1`:

```python
s1 ^= (s1 << 23) & MASK
s1 ^= s1 >> 17
s1 ^= s0
s1 ^= s0 >> 26
self.s1 = s1
return (self.s0 + self.s1) & MASK   # removed in the final version
```

The plan was a 16-entry _weighted_ strip (`🍒×5, 🍋×4, …`) with three reels. Only the top 4 bits of each output picked a symbol, and because one symbol covered several indices, every reel became an `Or(...)` constraint worth about 3 bits.

### Why the `+` had to go

The addition is the only non-linear part of xorshift128+. Everything else (XOR, shifts) is linear over GF(2). That was the original reason to use it, since it rules out plain Gaussian elimination. It is also what makes the z3 model hard:

- **The carry chain.** The top bits of `s0 + s1` depend on the carry coming up from all 60 lower bits. A carry is an AND/OR of lower bits, so z3 has to bit-blast a 64-bit adder for every draw and search over carry combinations.
- **The leak only shows the top bits.** We never see the low bits that produce those carries, so each observation constrains the state only weakly, across a deep non-linear circuit.
- **Weak observations on top of that.** About 3 bits per reel, in a disjunction, means many draws are needed. Every extra draw adds another adder and another layer of state mixing for the solver to reason through.

Together, the solver did not finish in reasonable time, and a CTF challenge whose intended solve stalls in the solver isn't fun. So the final generator drops the addition and returns the new `s1` directly (plain xorshift128):

```python
output = old_first_word ^ ((old_first_word << 23) & BIT_MASK)
output ^= output >> 17
output ^= old_second_word
output ^= old_second_word >> 26
self.second_state_word = output
return output
```

Now every output bit is an XOR of state bits. Each observed bit is a linear equation over the 128 unknown state bits, and z3 handles that kind of system quickly.

### Providing enough bits to pin down the state

The state is 128 bits (`s0`, `s1`), so the player needs at least 128 independent observed bits to recover it uniquely. The weighted 3-reel strip from the draft leaked too little and too vaguely, so the leak was redesigned:

- **Exact stops instead of ambiguous symbols.** The strip is a de Bruijn sequence B(16, 3): 4096 stops in which every run of 3 consecutive symbols occurs exactly once. The machine shows a 3-row window per reel (top, middle, bottom, and each row is a payline), so the visible column identifies the exact stop. The strip is public via `/api/strip`, like the glass on a real cabinet. No `Or` constraints are needed anymore.
- **12 bits per draw.** The stop is `draw >> 52`, the top 12 bits of the output, and each one becomes an exact equation `Extract(63, 52, out) == stop`.
- **5 reels per spin.** One spin consumes 5 draws and leaks 5 × 12 = 60 bits.

Counting it up:

| Spins | Draws | Leaked bits | Enough for 128 bits of state?                          |
| ----- | ----- | ----------- | ------------------------------------------------------ |
| 2     | 10    | 120         | No, fewer equations than unknowns                      |
| 3     | 15    | 180         | Yes (what [exploit_z3.py](scripts/exploit_z3.py) uses) |

Three spins cost €3 out of the €100 start balance.

### Other design decisions

- **Brute force doesn't work.** The table limit is €5,000, so a straight-up win nets at most €175,000. Reaching €1,000,000 from €100 takes about eight correct predictions in a row, and the chance of doing that by luck is (1/37)^8.
- **Honest play loses.** The slot returns about 93.8% of the stake (see [simulate_slot.py](scripts/simulate_slot.py)), and roulette has the usual house edge of 1/37.
- **The ball bounce.** Before the pocket is drawn, the roulette consumes `next() & 3` extra draws. Once you know the state this is fully deterministic, but a solver that simply skips one draw per bet will predict the wrong pocket.
- **State stays on the server.** The generator and the balance never leave the process, so there's nothing to replay or tamper with. A global lock serializes requests, so parallel bets can't race the balance.

### Side effect: an alternative solve

Dropping the addition makes the generator fully linear over GF(2). Players who know this can skip z3 entirely: build the 180×128 bit matrix and solve it with Gaussian elimination. That's an accepted solution; it needs the same insight about how many bits leak per spin. A complete version is [scripts/exploit_gf2.py](scripts/exploit_gf2.py). It has no dependencies beyond the standard library:

```sh
uv run python scripts/exploit_gf2.py http://127.0.0.1:8000
```

## Intended solution

The reference solve is [scripts/exploit_z3.py](scripts/exploit_z3.py):

```sh
uv run --with z3-solver python scripts/exploit_z3.py http://127.0.0.1:8000
```

1. **Read the source.** Spot the xorshift128 in `HouseRNG`, that a stop is the top 12 bits of a draw (`random_draw >> (64 - STRIP_INDEX_BIT_COUNT)`), and that each spin draws once per reel, left to right.
2. **Build a decoder.** Fetch `/api/strip` and map every 3-symbol window to its stop index. Because the strip is a de Bruijn sequence, the map is one-to-one.
3. **Leak.** Open a session and spin 3 times. Decode each of the 5 columns, which gives 15 stop indices in draw order.
4. **Model it in z3** (`recover_state`). Use two symbolic 64-bit words, step them with a z3 copy of the generator and add `Extract(63, 52, out) == stop` for every draw. The pitfall: Python's `>>` on a z3 `BitVec` is an _arithmetic_ shift, so the right shifts must use `LShR`.
5. **Clone the generator.** Take the model's `s0`, `s1` and fast-forward a local copy past the 15 draws the slot already used.
6. **Predict the roulette.** For each bet, draw once and skip `out & 3` bounce draws, then the pocket is `(next() >> 32) % 37`. Bet `min(table limit, balance)` on that pocket.
7. **Repeat** until the balance reaches €1,000,000, then fetch `/api/vip/{session_id}` for the flag.

Any request that touches the session's generator between the spins and the bets (another spin, for example) shifts the stream. The local clone has to replay every draw the server makes, in order.
