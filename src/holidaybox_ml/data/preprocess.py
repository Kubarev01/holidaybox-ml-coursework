from __future__ import annotations

import logging
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path.cwd() / "artifacts" / "matplotlib"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf

from holidaybox_ml.config.settings import settings


class DataTransformer:

    def __init__(self) -> None:
        self.settings = settings
        self.processed_dir: Path = self.settings.processed_data_dir

        self.logger = logging.getLogger(self.__class__.__name__)
        self._configure_logger()

    def _configure_logger(self) -> None:
        self.processed_dir.mkdir(parents=True, exist_ok=True)

        if not self.logger.handlers:
            handler = logging.FileHandler("pipeline.log", mode="a", encoding="utf-8")
            formatter = logging.Formatter(
                "%(asctime)s | %(name)s | %(levelname)s | %(message)s"
            )
            handler.setFormatter(formatter)

            self.logger.setLevel(logging.INFO)
            self.logger.addHandler(handler)
            self.logger.propagate = False

    def perform_eda(self, tables: dict[str, pd.DataFrame]) -> None:
        eda_dir = Path("artifacts/eda")
        eda_dir.mkdir(parents=True, exist_ok=True)

        for name, df in tables.items():
            self.logger.info("EDA for %s", name)
            self.logger.info("Shape: %s", df.shape)
            self.logger.info("Columns: %s", list(df.columns))
            self.logger.info("Dtypes:\n%s", df.dtypes)
            self.logger.info("Describe:\n%s", df.describe(include="all"))

            missing = df.isnull().sum()
            if missing.sum() > 0:
                self.logger.info("Missing values:\n%s", missing[missing > 0])

        if "train" not in tables:
            self.logger.info("EDA skipped: train table is missing")
            return

        train = tables["train"].copy()
        train = train.rename(
            columns={
                "Date": "date",
                "Weekly_Sales": "weekly_sales",
            }
        )
        train["date"] = pd.to_datetime(train["date"], errors="coerce")
        train = train.dropna(subset=["date", "weekly_sales"])

        weekly_sales = (
            train.groupby("date", as_index=False)
            .agg(weekly_sales=("weekly_sales", "sum"))
            .sort_values("date")
        )

        self.logger.info("Walmart weekly sales shape: %s", weekly_sales.shape)

        plt.figure(figsize=(12, 6))
        plt.plot(weekly_sales["date"], weekly_sales["weekly_sales"])
        plt.title("Walmart Weekly Store Sales Over Time")
        plt.xlabel("Week")
        plt.ylabel("Weekly Sales")
        plt.savefig(eda_dir / "walmart_weekly_sales.png")
        plt.close()

        n = len(weekly_sales)
        lags = min(30, n // 2 - 1)
        if lags > 0:
            plt.figure(figsize=(12, 6))
            plt.subplot(1, 2, 1)
            plot_acf(weekly_sales["weekly_sales"], lags=lags, ax=plt.gca())
            plt.subplot(1, 2, 2)
            plot_pacf(weekly_sales["weekly_sales"], lags=lags, ax=plt.gca())
            plt.savefig(eda_dir / "walmart_acf_pacf.png")
            plt.close()

        self.logger.info("EDA completed. Plots saved in %s", eda_dir)
