from __future__ import annotations

import io
import logging
from pathlib import Path

import chardet
import pandas as pd

from holidaybox_ml import db
from holidaybox_ml.config.settings import settings
from holidaybox_ml.models import WALMART_TABLE_MODELS
from holidaybox_ml.sources import HuggingFaceSalesDownloader


class RawDataExtractor:

    def __init__(self) -> None:
        self.settings = settings
        self.raw_dir: Path = self.settings.raw_data_dir
        self.hf_sales_raw_dir: Path = self.raw_dir / "huggingface" / "walmart_sales"
        self.snapshots_dir: Path = self.settings.snapshots_dir
        self.database_path: Path = self.settings.database_path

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

    def _log_df_info(self, df: pd.DataFrame, name: str) -> None:
        self.logger.info("=== %s ===", name)
        with io.StringIO() as buffer:
            df.info(buf=buffer)
            self.logger.info("\n%s", buffer.getvalue())

    def _detect_encoding(self, file_path: Path) -> str:
        with open(file_path, "rb") as f:
            detected = chardet.detect(f.read())

        encoding = detected.get("encoding") or "utf-8"
        self.logger.info("Detected encoding for %s: %s", file_path.name, encoding)
        return encoding

    def _find_csv_for_table(self, table_name: str) -> Path:
        candidates = list(self.hf_sales_raw_dir.glob("*.csv"))
        normalized = table_name.lower()

        for file_path in candidates:
            stem = file_path.stem.lower()
            if stem == normalized or stem.startswith(f"{normalized}_"):
                return file_path

        raise FileNotFoundError(
            f"CSV for Walmart table '{table_name}' was not found in {self.hf_sales_raw_dir}"
        )

    def _try_find_csv_for_table(self, table_name: str) -> Path | None:
        try:
            return self._find_csv_for_table(table_name)
        except FileNotFoundError:
            return None

    def _get_parse_dates(self, table_name: str) -> list[str] | None:
        if table_name in {"train", "test", "features"}:
            return ["Date"]
        return None

    def _normalize_walmart_df(
        self,
        df: pd.DataFrame,
        table_name: str,
    ) -> pd.DataFrame:
        column_maps = {
            "train": {
                "Store": "store",
                "Dept": "dept",
                "Date": "date",
                "Weekly_Sales": "weekly_sales",
                "IsHoliday": "is_holiday",
            },
            "test": {
                "Store": "store",
                "Dept": "dept",
                "Date": "date",
                "IsHoliday": "is_holiday",
            },
            "features": {
                "Store": "store",
                "Date": "date",
                "Temperature": "temperature",
                "Fuel_Price": "fuel_price",
                "MarkDown1": "markdown1",
                "MarkDown2": "markdown2",
                "MarkDown3": "markdown3",
                "MarkDown4": "markdown4",
                "MarkDown5": "markdown5",
                "CPI": "cpi",
                "Unemployment": "unemployment",
                "IsHoliday": "is_holiday",
            },
            "stores": {
                "Store": "store",
                "Type": "type",
                "Size": "size",
            },
        }

        normalized = df.rename(columns=column_maps[table_name]).copy()
        model = WALMART_TABLE_MODELS[table_name]
        model_columns = [
            column.name for column in model.__table__.columns if column.name != "id"
        ]
        normalized = normalized[
            [column for column in model_columns if column in normalized.columns]
        ]

        if "date" in normalized.columns:
            normalized["date"] = pd.to_datetime(
                normalized["date"],
                errors="coerce",
            ).dt.date
        if "is_holiday" in normalized.columns:
            normalized["is_holiday"] = normalized["is_holiday"].astype(int)

        return normalized

    def read_table(self, table_name: str) -> pd.DataFrame:
        file_path = self._find_csv_for_table(table_name)
        encoding = self._detect_encoding(file_path)

        df = pd.read_csv(
            file_path,
            encoding=encoding,
            parse_dates=self._get_parse_dates(table_name),
        )
        self._log_df_info(df, f"{table_name.upper()} RAW")
        return df

    async def _load_walmart_tables_to_database(
        self,
        tables: dict[str, pd.DataFrame],
    ) -> None:
        for table_name, df in tables.items():
            model = WALMART_TABLE_MODELS[table_name]
            normalized = self._normalize_walmart_df(df, table_name)
            print(
                f"Loading Hugging Face table '{model.__tablename__}' into "
                f"{db.database_label()} ({len(normalized)} rows)..."
            )
            await db.replace_model_dataframe(model, normalized)
            print(f"Loaded Hugging Face table '{model.__tablename__}'.")
            self.logger.info(
                "Loaded Hugging Face table %s into %s database",
                model.__tablename__,
                db.database_label(),
            )

    async def _snapshot_walmart_tables_from_database(
        self,
        table_names: list[str],
    ) -> dict[str, pd.DataFrame]:
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)
        snapshots: dict[str, pd.DataFrame] = {}

        for table_name in table_names:
            model = WALMART_TABLE_MODELS[table_name]
            df = await db.read_model_dataframe(model)
            snapshot_path = self.snapshots_dir / f"{model.__tablename__}.csv"
            df.to_csv(snapshot_path, index=False)

            if "date" in df.columns:
                df["date"] = pd.to_datetime(df["date"], errors="coerce")

            self.logger.info("Saved snapshot: %s", snapshot_path)
            snapshots[table_name] = df

        return snapshots

    async def load_huggingface_to_database(self) -> list[str]:
        if not db.is_postgres():
            raise RuntimeError(
                "Hugging Face sales data must be loaded into Postgres. Set PG_CONN "
                "before running holidaybox-ml-load-huggingface."
            )

        print(f"Using {db.database_label()} as target database.")
        print(
            f"Downloading Hugging Face dataset {self.settings.hf_dataset_repo} "
            "if it is not available locally..."
        )
        HuggingFaceSalesDownloader().download()

        print("Reading Hugging Face Walmart CSV files...")
        tables = {
            table_name: self.read_table(table_name)
            for table_name in self.settings.hf_sales_tables
            if self._try_find_csv_for_table(table_name) is not None
        }
        if "train" not in tables:
            raise FileNotFoundError(
                f"No Walmart train.csv found in {self.hf_sales_raw_dir}"
            )

        print(f"Found source tables: {', '.join(tables)}")
        await self._load_walmart_tables_to_database(tables)
        return [WALMART_TABLE_MODELS[table_name].__tablename__ for table_name in tables]

    async def _extract_walmart(self) -> dict[str, pd.DataFrame]:
        required_model = WALMART_TABLE_MODELS["train"]
        if not await db.table_exists(required_model.__tablename__):
            raise RuntimeError(
                "Required Hugging Face source table is missing in the configured "
                f"database ({db.database_label()}): {required_model.__tablename__}. "
                "Load data once with `holidaybox-ml-load-huggingface` before "
                "calling /train."
            )

        tables = [
            table_name
            for table_name in self.settings.hf_sales_tables
            if await db.table_exists(WALMART_TABLE_MODELS[table_name].__tablename__)
        ]
        return await self._snapshot_walmart_tables_from_database(tables)

    async def extract(self) -> dict[str, pd.DataFrame]:
        self.logger.info("Start Walmart raw data extraction")
        return await self._extract_walmart()
