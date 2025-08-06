import math
import os
import threading
from typing import Annotated

import polars as pl
import typer
from tqdm import tqdm

from src.infra import get_logger
from src.infra import EnkaScraper

BASE_URL = "https://enkacorpus.iliauni.edu.ge/text_blocks/advanced_search?exact_match=0&locale=ka&original_language=both&page=1&search_text_block_pair%5Bsupergroup_ids%5D%5B%5D=1"
TOTAL_PAGES = 30
BATCH_SIZE = 10
NUM_THREADS = 4
OUTPUT_DIR = "output"
PARTIAL_DIR = os.path.join(OUTPUT_DIR, "partial")
FINAL_FILE = os.path.join(OUTPUT_DIR, "iliauni_corpus.parquet")


def worker(start_page: int, end_page: int, thread_id: int, results_list: list):
    scraper = EnkaScraper(
        base_url=BASE_URL,
        start_page=start_page,
        end_page=end_page,
        thread_id=thread_id,
        delay_seconds=0.5,
    )
    df = scraper.scrape()
    if not df.is_empty():
        results_list.append(df)


cli = typer.Typer()


@cli.command(name="run")
def run(
    start_at_batch: Annotated[
        int, typer.Option(help="Batch number to start from. Useful for resuming.")
    ] = 0,
) -> None:
    os.makedirs(PARTIAL_DIR, exist_ok=True)
    logger = get_logger()

    num_batches = math.ceil(TOTAL_PAGES / BATCH_SIZE)
    for i in tqdm(range(start_at_batch, num_batches), desc="Overall Progress"):
        batch_start_page = (i * BATCH_SIZE) + 1
        batch_end_page = min((i + 1) * BATCH_SIZE, TOTAL_PAGES)

        batch_file_path = os.path.join(PARTIAL_DIR, f"batch_{i:04d}.parquet")
        if os.path.exists(batch_file_path):
            logger.warning(f"\nBatch {i} already scraped. Skipping.")
            continue

        logger.info(
            f"\nProcessing Batch {i}: Pages {batch_start_page} to {batch_end_page}"
        )

        threads = []
        batch_results = []
        pages_per_thread = math.ceil(
            (batch_end_page - batch_start_page + 1) / NUM_THREADS
        )

        for t in range(NUM_THREADS):
            chunk_start = batch_start_page + (t * pages_per_thread)
            chunk_end = min(chunk_start + pages_per_thread, batch_end_page + 1)

            if chunk_start > batch_end_page:
                break

            thread = threading.Thread(
                target=worker, args=(chunk_start, chunk_end, t + 1, batch_results)
            )
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()

        if batch_results:
            logger.info(f"Consolidating results for Batch {i}...")
            batch_df = pl.concat(batch_results)
            batch_df.write_parquet(batch_file_path)
            logger.info(
                f"Successfully saved {batch_file_path} with {len(batch_df)} rows."
            )
        else:
            logger.warning(f"No data collected for Batch {i}.")
