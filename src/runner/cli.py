import requests
from bs4 import BeautifulSoup
from typer import Typer

cli = Typer()


@cli.command(name="run")
def run() -> None:
    response = requests.get(
        "https://www.geeksforgeeks.org/python/python-programming-language-tutorial/"
    )

    soup = BeautifulSoup(response.content, "html.parser")
    soup = soup.prettify()
    print(soup)
