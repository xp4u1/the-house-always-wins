import hashlib
import os
import threading
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StrictInt

MASK = (1 << 64) - 1
STRIP = ["🍒"] * 5 + ["🍋"] * 4 + ["🔔"] * 3 + ["🍉"] * 2 + ["7️⃣", "💎"]
# Three-of-a-kind multipliers, tuned for roughly 8% house edge per €1 spin.
PAYOUTS = {"🍒": 20, "🍋": 10, "🔔": 5, "🍉": 10, "7️⃣": 250, "💎": 150}
SPIN_COST = 100  # cents
TABLE_LIMIT = 500_000  # cents, €5,000
START_BALANCE = 10_000  # cents, €100
FLAG_THRESHOLD = 1_000_000  # cents, €10,000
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
        return (self.s0 + self.s1) & MASK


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
        reels = [STRIP[s.rng.next() >> 60] for _ in range(3)]
        win = 0
        if reels[0] == reels[1] == reels[2]:
            win = SPIN_COST * PAYOUTS[reels[0]]
            s.balance += win
        return {"reels": reels, "win": win, "balance": s.balance}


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
            raise HTTPException(403, "VIP only: reach €10,000")
        return {"flag": FLAG}
