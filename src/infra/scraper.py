import re
import threading
import time
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import polars as pl
import requests
from bs4 import BeautifulSoup

from src.core import ScraperInterface
from src.infra.logger import get_logger


class EnkaScraper(ScraperInterface):
    def __init__(
        self,
        base_url: str,
        start_page: int,
        end_page: int,
        thread_id: int,
        crash_event: threading.Event,
        delay_seconds: float = 30.0,
    ):
        self.base_url = base_url
        self.start_page = start_page
        self.end_page = end_page
        self.thread_id = thread_id
        self.logger = get_logger()
        self.crash_event = crash_event
        self.delay_seconds = delay_seconds

    def _generate_url_for_page(self, page_num: int) -> str:
        parts = urlparse(self.base_url)
        query_params = parse_qs(parts.query)
        query_params["page"] = [str(page_num)]
        new_query = urlencode(query_params, doseq=True)
        return urlunparse(parts._replace(query=new_query))

    def scrape(self) -> pl.DataFrame:
        all_ids, all_georgian, all_english, all_source_urls = (
            [],
            [],
            [],
            [],
        )

        for page_num in range(self.start_page, self.end_page):
            self.logger.info(f"Thread {self.thread_id} begins scraping page {page_num}")
            page_url = self._generate_url_for_page(page_num=page_num)

            for attempt in range(3):
                try:
                    if self.crash_event.is_set():
                        return pl.DataFrame()
                    response = requests.get(page_url, timeout=60)
                    response.raise_for_status()
                    break
                except requests.RequestException as e:
                    self.logger.error(
                        f"Thread {self.thread_id} (Attempt {attempt + 1}/3) failed for page {page_num}. Reason: {e}"
                    )
                    if attempt < 2:
                        time.sleep(self.delay_seconds)
                    else:
                        self.logger.critical(
                            f"All retries failed for page {page_num}. Signaling main thread to terminate."
                        )
                        self.crash_event.set()
                        return pl.DataFrame()

            soup = BeautifulSoup(response.text, "html.parser")
            record_containers = soup.select("div.inline-flex.pl-5.pr-10.py-5")

            for container in record_containers:
                id_element = container.select_one("div.text-gray-400.justify-end.w-6")
                sentence_pair_container = container.select_one(
                    'div[class="flex grid grid-flow-row space-y-4"]'
                )

                if not (id_element and sentence_pair_container):
                    self.logger.warning(
                        f"Thread {self.thread_id} skipped a record on {page_url} due to missing ID or sentence container."
                    )
                    continue

                try:
                    record_id = int(id_element.get_text(strip=True).replace(".", ""))
                except (ValueError, AttributeError):
                    self.logger.warning(
                        f"Thread {self.thread_id} could not parse ID from text: '{id_element.text}'"
                    )
                    continue

                sentences = container.select("span.highlightable")
                if len(sentences) == 2:
                    text1 = sentences[0].get_text(strip=True)
                    text2 = sentences[1].get_text(strip=True)

                    if re.search(r"[\u10A0-\u10FF]", text1):
                        georgian_sentence = text1
                        english_sentence = text2
                    else:
                        georgian_sentence = text2
                        english_sentence = text1

                    all_ids.append(record_id)
                    all_georgian.append(georgian_sentence)
                    all_english.append(english_sentence)
                    all_source_urls.append(page_num)
                else:
                    self.logger.warning(
                        f"Thread {self.thread_id} found a container on {page_url} without exactly two sentences, skipping."
                    )

            time.sleep(self.delay_seconds)
            if self.crash_event.is_set():
                return pl.DataFrame()

        self.logger.info(
            f"Thread {self.thread_id} finished scraping. Creating DataFrame with {len(all_georgian)} entries."
        )

        return pl.DataFrame(
            {
                "id": all_ids,
                "georgian": all_georgian,
                "english": all_english,
                "source_page": all_source_urls,
            }
        )

    def storedata(self) -> None:
        df = self.scrape()
        df.write_parquet("my_dataframe.parquet")
