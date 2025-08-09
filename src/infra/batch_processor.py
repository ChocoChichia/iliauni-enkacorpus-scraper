import math
import threading
from logging import Logger

import polars as pl

from src.infra.scraper import EnkaScraper


class BatchProcessor:
    def __init__(
        self,
        base_url: str,
        num_threads: int,
        crash_event: threading.Event,
        batch_file_path: str,
        batch_num: int,
        logger: Logger,
    ):
        self.base_url = base_url
        self.num_threads = num_threads
        self.crash_event = crash_event
        self.batch_file_path = batch_file_path
        self.batch_num = batch_num
        self.logger = logger

    def worker(
        self,
        start_page: int,
        end_page: int,
        thread_id: int,
        results_list: list[pl.DataFrame],
    ) -> None:
        scraper = EnkaScraper(
            base_url=self.base_url,
            start_page=start_page,
            end_page=end_page,
            thread_id=thread_id,
            crash_event=self.crash_event,
        )

        if self.crash_event.is_set():
            return

        df = scraper.scrape()
        if not df.is_empty():
            results_list.append(df)

    def process_batch(self, batch_start_page: int, batch_end_page: int) -> None:
        threads = []
        batch_results: list[pl.DataFrame] = []
        pages_per_thread = math.ceil(
            (batch_end_page - batch_start_page + 1) / self.num_threads
        )

        for t in range(self.num_threads):
            chunk_start = batch_start_page + (t * pages_per_thread)
            chunk_end = min(chunk_start + pages_per_thread, batch_end_page + 1)

            if chunk_start > batch_end_page:
                break

            thread = threading.Thread(
                target=self.worker,
                args=(
                    chunk_start,
                    chunk_end,
                    t + 1,
                    batch_results,
                ),
            )
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()

        if self.crash_event.is_set():
            self.logger.critical(
                "A worker thread encountered a critical error. Terminating the process."
            )
            exit(1)

        if batch_results:
            self.logger.info(f"Consolidating results for Batch {self.batch_num}...")
            batch_df = pl.concat(batch_results)
            batch_df.write_parquet(self.batch_file_path)
            self.logger.info(
                f"Successfully saved {self.batch_file_path} with {len(batch_df)} rows."
            )
        else:
            self.logger.warning(f"No data collected for Batch {self.batch_num}.")
