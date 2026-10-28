"""Entry point for the House Always Wins CTF server."""

import uvicorn


def main() -> None:
    """Start the uvicorn server for the FastAPI app.

    Runs without auto-reload, so the process keeps its in-memory sessions.
    """
    uvicorn.run("the_house_always_wins.app:app", reload=False)
