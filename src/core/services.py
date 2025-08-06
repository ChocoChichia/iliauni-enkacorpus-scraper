from .interfaces import ScraperInterface, StorageInterface

class ScrapeAndStoreService:
    def __init__(self, scraper: ScraperInterface, storage: StorageInterface):
        self._scraper = scraper
        self._storage = storage

    def execute(self):
        print("Starting the scraping process...")
        try:
            df = self._scraper.scrape()

            if df.is_empty():
                print("No sentences were found. Nothing to save.")
                return

            print(f"Scraping complete. Found {len(df)} sentences.")
            print("Sample data:")
            print(df.head(5))

            print("Saving data to Parquet file...")
            self._storage.save(df)
            print("Successfully saved all data.")

        except Exception as e:
            print(f"An error occurred: {e}")