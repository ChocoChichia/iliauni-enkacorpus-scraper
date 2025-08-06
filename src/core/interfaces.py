import abc

import polars as pl


class ScraperInterface(abc.ABC):
    @abc.abstractmethod
    def scrape(self) -> pl.DataFrame:
        pass
