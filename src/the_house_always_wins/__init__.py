"""Entry point for the House Always Wins CTF server."""

import uvicorn


def main() -> None:
    """Start the uvicorn server for the FastAPI app.

    Runs without auto-reload, so the process keeps its in-memory sessions.
    """
    uvicorn.run(
        app="the_house_always_wins.app:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
    )
