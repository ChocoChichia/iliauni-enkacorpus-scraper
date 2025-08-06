from typer import Typer

cli = Typer()


@cli.command(name="run")
def run() -> None:
    print("lol")
