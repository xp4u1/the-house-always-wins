import uvicorn


def main() -> None:
    uvicorn.run("the_house_always_wins.app:app", reload=False)
