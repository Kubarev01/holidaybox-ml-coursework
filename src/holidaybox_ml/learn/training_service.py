from dataclasses import dataclass
from pathlib import Path
import pandas as pd
from typing import Optional
from sklearn.metrics import mean_absolute_error
from sklearn.ensemble import HistGradientBoostingRegressor
from holidaybox_ml.learn.evaluation_service import EvaluationService
from holidaybox_ml.learn.feature_service import ForecastFeatureService
from holidaybox_ml.learn.model_registry import ModelRegistry


@dataclass
class TrainResult:
    store_id: int
    status: str  # "trained" | "skipped"
    reason: Optional[str] = None
    mae: Optional[float] = None
    smape: Optional[float] = None
    model_path: Optional[Path] = None
    model_version: Optional[str] = None


class TrainingService:
    def __init__(
        self,
        registry: ModelRegistry,
        evaluation_service: EvaluationService,
        feature_service: ForecastFeatureService,
        min_weeks: int = 5,
    ) -> None:
        self.registry = registry
        self.evaluation_service = evaluation_service
        self.feature_service = feature_service
        self.min_weeks = min_weeks

    def train_one_store(self, weekly_sales: pd.DataFrame, store_id: int) -> TrainResult:
        series = self.feature_service.build_store_series(weekly_sales, store_id)
        if series.empty:
            return TrainResult(store_id=store_id, status="skipped", reason="no_rows")

        if len(series) < self.min_weeks:
            return TrainResult(store_id=store_id, status="skipped", reason="not_enough_weeks")

        if float(series["units_sold"].sum()) == 0.0:
            return TrainResult(store_id=store_id, status="skipped", reason="no_sales")

        df = self.feature_service.add_time_series_features(series)

        feature_columns = self.feature_service.feature_columns()
        X = df[feature_columns]
        y = df["units_sold"].to_numpy()

        split_idx = max(int(len(df) * 0.8), 1)
        if len(df) - split_idx < 4:
            split_idx = max(len(df) - 4, 1)

        X_train = X.iloc[:split_idx]
        y_train = y[:split_idx]
        X_valid = X.iloc[split_idx:]
        y_valid = y[split_idx:]

        model = HistGradientBoostingRegressor(
            loss="absolute_error",
            learning_rate=0.05,
            max_iter=300,
            l2_regularization=0.05,
            random_state=42,
        )
        model.fit(X_train, y_train)

        if len(X_valid) > 0:
            preds = model.predict(X_valid)
            mae = float(mean_absolute_error(y_valid, preds))
            smape_value = self.evaluation_service.smape(y_valid, preds)
        else:
            preds = model.predict(X_train)
            mae = float(mean_absolute_error(y_train, preds))
            smape_value = self.evaluation_service.smape(y_train, preds)

        model.fit(X, y)

        artifact = {
            "model": model,
            "feature_columns": feature_columns,
            "history": series[["week_date", "units_sold"]].copy(),
            "frequency": "W-FRI",
            "target": "average_weekly_sales_per_store_department",
        }

        train_start = series["week_date"].min()
        train_end = series["week_date"].max()

        model_path, model_version = self.registry.save_model(
            model=artifact,
            store_id=store_id,
            mae=mae,
            smape_value=smape_value,
            train_start=train_start,
            train_end=train_end,
        )

        return TrainResult(
            store_id=store_id,
            status="trained",
            mae=mae,
            smape=smape_value,
            model_path=model_path,
            model_version=model_version,
        )
