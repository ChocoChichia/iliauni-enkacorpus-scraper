import glob
import math
import os
import threading
from typing import Annotated

import polars as pl
import typer
from tqdm import tqdm

from src.infra import BatchProcessor, get_logger

BASE_URL = "https://endddkacorpus.iliauni.edu.ge/text_blocks/advanced_search?exact_match=0&locale=ka&original_language=both&page=1&search_text_block_pair%5Bsupergroup_ids%5D%5B%5D=1"
TOTAL_PAGES = 30
BATCH_SIZE = 10
NUM_THREADS = 4
OUTPUT_DIR = "output"
PARTIAL_DIR = os.path.join(OUTPUT_DIR, "partial")
FINAL_FILE = os.path.join(OUTPUT_DIR, "iliauni_corpus.parquet")


cli = typer.Typer()
logger = get_logger()


@cli.command(name="run")
def run(
    start_at_batch: Annotated[
        int, typer.Option(help="Batch number to start from. Useful for resuming.")
    ] = 0,
) -> None:
    os.makedirs(PARTIAL_DIR, exist_ok=True)
    crash_event = threading.Event()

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

        batch_workers = BatchProcessor(
            base_url=BASE_URL,
            num_threads=NUM_THREADS,
            crash_event=crash_event,
            batch_file_path=batch_file_path,
            batch_num=i,
            logger=logger,
        )
        batch_workers.process_batch(
            batch_start_page=batch_start_page, batch_end_page=batch_end_page
        )


@cli.command(name="combine")
def combine_partials() -> None:
    partial_files = sorted(glob.glob(os.path.join(PARTIAL_DIR, "*.parquet")))

    if not partial_files:
        logger.warning("No partial files found to combine.")
        return

    logger.info(f"Found {len(partial_files)} partial files. Combining...")

    df_list = [
        pl.read_parquet(f) for f in tqdm(partial_files, desc="Reading partial files")
    ]

    logger.info("Concatenating all DataFrames...")
    final_df = pl.concat(df_list)
    final_df = final_df.sort("id")
    final_df.write_parquet(FINAL_FILE)

    logger.info("Schema:")
    logger.info(final_df.schema)
