"""FastAPI application for the House's slot and roulette machines.

Players open a session, spin the reels and place roulette bets. Reaching the VIP
threshold returns the flag. All money is in cents. Reel symbols and the public strip
live in `symbols`, and the random number generator lives in
`random_number_generator`.
"""

import os
import threading
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StrictInt
from starlette.exceptions import HTTPException as StarletteHTTPException

from the_house_always_wins.payout import spin_payout_cents
from the_house_always_wins.random_number_generator import HouseRNG
from the_house_always_wins.symbols import (
    REEL_COUNT,
    STRIP,
    STRIP_INDEX_BIT_COUNT,
    STRIP_LENGTH,
    SYMBOLS,
    VISIBLE_ROWS_PER_REEL,
)

SPIN_COST_CENTS = 100
TABLE_LIMIT_CENTS = 500_000
START_BALANCE_CENTS = 10_000
FLAG_THRESHOLD_CENTS = 100_000_000
FLAG = os.environ.get("FLAG", "CTF{dev_flag}")
ROULETTE_POCKET_COUNT = 37
ROULETTE_PAYOUT_MULTIPLIER = 36

sessions: dict[str, "Session"] = {}
session_lock = threading.Lock()


class Session:
    """Per-player state: a private random number generator and the balance in cents.

    Attributes:
        random_number_generator: Generator seeded from the operating system's entropy.
        balance_cents: Credit available to the player, in cents.
    """

    def __init__(self):
        """Create a session with a fresh generator and the starting balance."""
        self.random_number_generator = HouseRNG(os.urandom(16))
        self.balance_cents = START_BALANCE_CENTS


class RouletteBetRequest(BaseModel):
    """Request body for a roulette bet.

    Attributes:
        bet: Stake in cents, between 1 and TABLE_LIMIT_CENTS.
        number: Pocket to bet on, between 0 and ROULETTE_POCKET_COUNT - 1.
    """

    bet: StrictInt = Field(ge=1, le=TABLE_LIMIT_CENTS)
    number: StrictInt = Field(ge=0, le=ROULETTE_POCKET_COUNT - 1)


app = FastAPI()


def get_session(session_id: str) -> Session:
    """Look up a session by its id.

    Args:
        session_id: The id returned by `create_session`.

    Returns:
        The matching session.

    Raises:
        HTTPException: 404 if no session has this id.
    """
    session = sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "unknown session")
    return session


@app.get("/api/strip")
def get_reel_strip():
    """Publish the reel symbols and the strip, so players can decode the visible window.

    The reel strip is public, like the glass on a cabinet.

    Returns:
        A dict with the `symbols`, the full `strip`, the `window` height in rows and the
        `reels` count.
    """
    return {
        "symbols": SYMBOLS,
        "strip": STRIP,
        "window": VISIBLE_ROWS_PER_REEL,
        "reels": REEL_COUNT,
    }


@app.post("/api/session")
def create_session():
    """Open a new player session.

    Returns:
        A dict with the new `session_id` and the starting `balance`.
    """
    session_id = uuid.uuid4().hex
    with session_lock:
        sessions[session_id] = Session()
    return {"session_id": session_id, "balance": START_BALANCE_CENTS}


@app.get("/api/balance/{session_id}")
def get_balance(session_id: str):
    """Return the current balance of a session, so the client can check it is still valid.

    Args:
        session_id: The player's session id.

    Returns:
        A dict with the `balance` in cents.

    Raises:
        HTTPException: 404 if the session is unknown.
    """
    with session_lock:
        return {"balance": get_session(session_id).balance_cents}


@app.post("/api/slot/{session_id}")
def spin_reels(session_id: str):
    """Spin the reels once and pay out every winning payline (top, middle, bottom).

    Each reel takes one draw. The high bits of the draw select the stop, and the player
    sees a column of VISIBLE_ROWS_PER_REEL symbols starting at that stop.

    Args:
        session_id: The player's session id.

    Returns:
        A dict with `reels` (one column of symbols per reel), the `win` in cents and the
        new `balance`.

    Raises:
        HTTPException: 404 if the session is unknown, 400 if the balance cannot cover the
            spin cost.
    """
    with session_lock:
        session = get_session(session_id)
        if session.balance_cents < SPIN_COST_CENTS:
            raise HTTPException(400, "insufficient balance")
        session.balance_cents -= SPIN_COST_CENTS

        generator = session.random_number_generator
        reel_columns = []
        for _ in range(REEL_COUNT):
            random_draw = generator.next()
            stop_index = random_draw >> (64 - STRIP_INDEX_BIT_COUNT)
            column = [
                STRIP[(stop_index + row_offset) % STRIP_LENGTH]
                for row_offset in range(VISIBLE_ROWS_PER_REEL)
            ]
            reel_columns.append(column)

        win_cents = spin_payout_cents(reel_columns, SPIN_COST_CENTS)
        session.balance_cents += win_cents
        return {
            "reels": reel_columns,
            "win": win_cents,
            "balance": session.balance_cents,
        }


@app.post("/api/roulette/{session_id}")
def place_roulette_bet(session_id: str, body: RouletteBetRequest):
    """Place a roulette bet and spin the wheel.

    Before the result, the ball bounces a random 0 to 3 extra times. Each bounce consumes
    one draw. The pocket is taken from the high 32 bits of the final draw.

    Args:
        session_id: The player's session id.
        body: The stake and the pocket to bet on.

    Returns:
        A dict with the winning `pocket`, whether the bet `won` and the new `balance`.

    Raises:
        HTTPException: 404 if the session is unknown, 400 if the stake exceeds the
            balance.
    """
    with session_lock:
        session = get_session(session_id)
        if body.bet > session.balance_cents:
            raise HTTPException(400, "insufficient balance")
        session.balance_cents -= body.bet

        generator = session.random_number_generator
        for _ in range(generator.next() & 3):
            generator.next()
        pocket = (generator.next() >> 32) % ROULETTE_POCKET_COUNT
        won = pocket == body.number
        if won:
            session.balance_cents += body.bet * ROULETTE_PAYOUT_MULTIPLIER
        return {"pocket": pocket, "won": won, "balance": session.balance_cents}


@app.get("/api/vip/{session_id}")
def get_vip_flag(session_id: str):
    """Return the flag once the session's balance reaches the VIP threshold.

    Args:
        session_id: The player's session id.

    Returns:
        A dict with the `flag`.

    Raises:
        HTTPException: 404 if the session is unknown, 403 if the balance is below the
            threshold.
    """
    with session_lock:
        session = get_session(session_id)
        if session.balance_cents < FLAG_THRESHOLD_CENTS:
            raise HTTPException(403, "VIP only: reach €1,000,000")
        return {"flag": FLAG}


class SPAStaticFiles(StaticFiles):
    """Serve the React SPA: unknown paths get `index.html` so the client router can handle them."""

    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as error:
            if error.status_code != 404 or path.startswith("api/"):
                raise
            return await super().get_response("index.html", scope)


FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend" / "build" / "client"
if FRONTEND_DIR.is_dir():
    app.mount("/", SPAStaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
