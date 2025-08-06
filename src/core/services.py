from .interfaces import ScraperInterface, StorageInterface
from logger import get_logger
import logging

class ScrapeAndStoreService:
    def __init__(self, scraper: ScraperInterface, storage: StorageInterface, logger: logging, thread_id: int):
        self._scraper = scraper
        self._storage = storage
        self.logger = get_logger()
        self.thread_id = thread_id

    def execute(self):
        print(f"thread {self.thread_id} Starting the scraping process...")
        try:
            df = self._scraper.scrape()

            if df.is_empty():
                self.logger.info(f"thread {self.thread_id} found no sentences")
                return

            self._storage.save(df)
            self.logger.info(f"thread {self.thread_id} ending the scraping process...")

        except Exception as e:
            print(f"An error occurred: {e}")


