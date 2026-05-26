"""Downloader for public Hugging Face CSV datasets."""

from __future__ import annotations

import logging
from pathlib import Path
from urllib.request import urlretrieve

from holidaybox_ml.config.settings import settings


class HuggingFaceSalesDownloader:
    def __init__(self) -> None:
        self.settings = settings
        self.raw_dir: Path = self.settings.raw_data_dir
        self.dataset_dir: Path = self.raw_dir / "huggingface" / "walmart_sales"

        self.logger = logging.getLogger(self.__class__.__name__)
        self._configure_logger()

    def _configure_logger(self) -> None:
        if not self.logger.handlers:
            handler = logging.FileHandler("pipeline.log", mode="a", encoding="utf-8")
            formatter = logging.Formatter(
                "%(asctime)s | %(name)s | %(levelname)s | %(message)s"
            )
            handler.setFormatter(formatter)

            self.logger.setLevel(logging.INFO)
            self.logger.addHandler(handler)
            self.logger.propagate = False

    def download(self) -> None:
        self.dataset_dir.mkdir(parents=True, exist_ok=True)

        for filename in ("train.csv", "stores.csv", "features.csv", "test.csv"):
            target_path = self.dataset_dir / filename
            if target_path.exists():
                self.logger.info("HF file already exists, skipping: %s", target_path)
                continue

            url = (
                "https://huggingface.co/datasets/"
                f"{self.settings.hf_dataset_repo}/resolve/"
                f"{self.settings.hf_dataset_revision}/{filename}"
            )
            self.logger.info("Downloading %s to %s", url, target_path)
            urlretrieve(url, target_path)
