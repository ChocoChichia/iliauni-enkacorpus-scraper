import abc
import polars as pl


class ScraperInterface(abc.ABC):
    @abc.abstractmethod
    def scrape(self) -> pl.DataFrame:
        pass


class StorageInterface(abc.ABC):
    @abc.abstractmethod
    def save(self, data: pl.DataFrame):
        pass
