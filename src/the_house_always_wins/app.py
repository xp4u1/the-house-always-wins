import hashlib
import os
import threading
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StrictInt

MASK = (1 << 64) - 1

# --- Virtual reel strip -------------------------------------------------------
# A real slot reel is a fixed strip of "virtual stops". The machine shows a
# window of several symbols per reel (the payline plus the rows above/below), and
# the strip is public (printed on the glass / in the paytable). We build the strip
# as a de Bruijn sequence over SYMBOLS so that every WINDOW-long run of symbols
# occurs exactly once: seeing the visible window therefore identifies the exact
# stop. No number or float is ever exposed -- only symbols.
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
]  # 16 symbols
WINDOW = 3  # rows visible per reel
REELS = 5  # reels per spin


def _de_bruijn(k: int, n: int) -> list[int]:
    a = [0] * k * n
    seq: list[int] = []

    def db(t: int, p: int) -> None:
        if t > n:
            if n % p == 0:
                seq.extend(a[1 : p + 1])
        else:
            a[t] = a[t - p]
            db(t + 1, p)
            for j in range(a[t - p] + 1, k):
                a[t] = j
                db(t + 1, t)

    db(1, 1)
    return seq


# STRIP is a sequence of symbol indices; len == len(SYMBOLS) ** WINDOW (a power of
# two when len(SYMBOLS) is), so `rng.next() % STRIP_LEN` is an unbiased stop index.
_STRIP_IDX = _de_bruijn(len(SYMBOLS), WINDOW)
STRIP = [SYMBOLS[i] for i in _STRIP_IDX]
STRIP_LEN = len(STRIP)  # 16**3 = 4096 virtual stops
STRIP_BITS = STRIP_LEN.bit_length() - 1  # 12 bits; requires len(SYMBOLS) a power of 2
assert (1 << STRIP_BITS) == STRIP_LEN, "len(SYMBOLS) must be a power of two"

# Paytable: three-of-a-kind on the centre payline, tuned for ~8% house edge.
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
SPIN_COST = 100  # cents
TABLE_LIMIT = 500_000  # cents, €5,000
START_BALANCE = 10_000  # cents, €100
FLAG_THRESHOLD = 1_000_000_000  # cents, €1,000,000
FLAG = os.environ.get("FLAG", "CTF{dev_flag}")

# shortcut: in-memory state, single process only, move to Redis before running multiple workers
sessions: dict[str, "Session"] = {}
lock = threading.Lock()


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
        # Plain xorshift128 output (no "+"): every output bit is linear in the
        # state, so z3 can invert it. shortcut: linear generator, not secure, keep for CTF only
        return s1


class Session:
    def __init__(self):
        self.rng = HouseRNG(os.urandom(16))
        self.balance = START_BALANCE


class BetIn(BaseModel):
    bet: StrictInt = Field(ge=1, le=TABLE_LIMIT)
    number: StrictInt = Field(ge=0, le=36)


app = FastAPI()


def get_session(session_id: str) -> Session:
    session = sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "unknown session")
    return session


@app.get("/api/strip")
def strip():
    # The reel strip is public, like the glass on a cabinet.
    return {"symbols": SYMBOLS, "strip": STRIP, "window": WINDOW, "reels": REELS}


@app.post("/api/session")
def create_session():
    session_id = uuid.uuid4().hex
    with lock:
        sessions[session_id] = Session()
    return {"session_id": session_id, "balance": START_BALANCE}


@app.post("/api/slot/{session_id}")
def spin(session_id: str):
    with lock:
        s = get_session(session_id)
        if s.balance < SPIN_COST:
            raise HTTPException(400, "insufficient balance")
        s.balance -= SPIN_COST

        # One draw per reel picks a stop; the player sees a WINDOW-high column.
        # Use the HIGH bits of the draw for the stop index.
        windows = []
        centre = []
        for _ in range(REELS):
            stop = s.rng.next() >> (64 - STRIP_BITS)
            col = [STRIP[(stop + row) % STRIP_LEN] for row in range(WINDOW)]
            windows.append(col)
            centre.append(col[WINDOW // 2])

        win = 0
        if len(set(centre)) == 1:
            win = SPIN_COST * PAYOUTS[centre[0]]
            s.balance += win
        # `windows` is what a cabinet shows: REELS columns of WINDOW symbols each.
        return {"reels": windows, "win": win, "balance": s.balance}


@app.post("/api/roulette/{session_id}")
def roulette(session_id: str, body: BetIn):
    with lock:
        s = get_session(session_id)
        if body.bet > s.balance:
            raise HTTPException(400, "insufficient balance")
        s.balance -= body.bet
        # ball bounce: a variable number of extra draws before the result
        for _ in range(s.rng.next() & 3):
            s.rng.next()
        pocket = (s.rng.next() >> 32) % 37
        won = pocket == body.number
        if won:
            s.balance += body.bet * 36  # stake back plus 35:1
        return {"pocket": pocket, "won": won, "balance": s.balance}


@app.get("/vip")
def vip(session_id: str):
    with lock:
        s = get_session(session_id)
        if s.balance < FLAG_THRESHOLD:
            raise HTTPException(403, "VIP only: reach €1,000,000")
        return {"flag": FLAG}
