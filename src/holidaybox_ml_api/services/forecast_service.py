import joblib
import logging
from typing import List
import pandas as pd
from datetime import date
from holidaybox_ml.pipelines.forecast_pipeline import ForecastPipeline
from holidaybox_ml import db
from holidaybox_ml.config.settings import settings
from holidaybox_ml.learn.feature_service import ForecastFeatureService
from holidaybox_ml_api.schemas.forecast import (
    ForecastRequest,
    ForecastResult,
    ForecastError,
    ForecastMeta,
    ForecastResponse,
)

logger = logging.getLogger(__name__)
EXPECTED_MODEL_TARGET = "average_weekly_sales_per_store_department"


class IncompatibleModelArtifactError(Exception):
    pass


class PipelineService:
    async def run(self):
        pipeline = ForecastPipeline()
        return await pipeline.run()


class ForecastService:
    def __init__(self):
        self.feature_service = ForecastFeatureService()
        self.model_dir = settings.model_latest_dir

    async def forecast(self, request: ForecastRequest) -> ForecastResponse:
        results = []
        errors = []

        forecast_weeks = self._generate_forecast_weeks(request.horizon)

        if not forecast_weeks:
            for store_id in request.store_ids:
                errors.append(
                    ForecastError(
                        store_id=store_id,
                        code="FORECAST_ERROR",
                        message="No forecast weeks: horizon fully excluded by except.dates / except.ranges.",
                    )
                )
        else:
            for store_id in request.store_ids:
                try:
                    forecast = self._forecast_one_store(store_id, forecast_weeks)
                    results.append(forecast)
                except Exception as e:
                    if isinstance(e, IncompatibleModelArtifactError):
                        code = "MODEL_REQUIRES_RETRAIN"
                    elif "model" in str(e).lower():
                        code = "MODEL_NOT_FOUND"
                    else:
                        code = "FORECAST_ERROR"
                    errors.append(
                        ForecastError(
                            store_id=store_id,
                            code=code,
                            message=str(e),
                        )
                    )

        meta = ForecastMeta(
            requested_stores=len(request.store_ids),
            success_stores=len(results),
            failed_stores=len(errors),
        )

        response = ForecastResponse(
            model_version=request.model_version,
            store_ids=request.store_ids,
            horizon=request.horizon,
            results=results,
            errors=errors,
            meta=meta,
        )

        try:
            await db.save_forecast_response(response)
        except Exception:
            logger.exception("Failed to persist forecast response")

        return response

    def _generate_forecast_weeks(self, horizon) -> List[date]:
        if horizon.weeks is not None:
            weeks = pd.date_range(
                start=horizon.start_date,
                periods=horizon.weeks,
                freq="W-FRI",
            )
        else:
            weeks = pd.date_range(
                start=horizon.start_date,
                end=horizon.end_date,
                freq="W-FRI",
            )
        exclude_dates = set()

        if horizon.except_:
            exclude_dates.update(horizon.except_.dates)

            for range_ in horizon.except_.ranges:
                range_dates = pd.date_range(
                    start=range_.start_date, end=range_.end_date, freq="D"
                )
                exclude_dates.update(d.date() for d in range_dates)

        return [week.date() for week in weeks if week.date() not in exclude_dates]

    def _forecast_one_store(
        self, store_id: int, forecast_weeks: List[date]
    ) -> ForecastResult:
        model_path = self.model_dir / "by_store" / str(store_id) / "model.pkl"
        if not model_path.exists():
            raise FileNotFoundError(
                f"No trained model for store {store_id}. Run /train."
            )

        model = joblib.load(model_path)

        if isinstance(model, dict):
            self._validate_model_artifact(model, store_id)
            predictions = self._forecast_with_history_artifact(model, forecast_weeks)
            forecast_items = [
                {"forecast_week": d, "units": max(0, int(round(pred)))}
                for d, pred in zip(forecast_weeks, predictions)
            ]
            return ForecastResult(store_id=store_id, forecast=forecast_items)

        raise IncompatibleModelArtifactError(
            f"Model artifact for store {store_id} was trained with an old format. "
            "Run /train to rebuild models with average weekly sales scale."
        )

    @staticmethod
    def _validate_model_artifact(artifact: dict, store_id: int) -> None:
        target = artifact.get("target")
        if target != EXPECTED_MODEL_TARGET:
            raise IncompatibleModelArtifactError(
                f"Model artifact for store {store_id} uses target={target!r}. "
                "Run /train to rebuild models with average weekly sales scale."
            )

    def _forecast_with_history_artifact(
        self,
        artifact: dict,
        forecast_weeks: List[date],
    ) -> list[float]:
        model = artifact["model"]
        feature_columns = artifact["feature_columns"]
        history = artifact["history"].copy()
        if "sale_date" in history.columns and "week_date" not in history.columns:
            history = history.rename(columns={"sale_date": "week_date"})
        history["week_date"] = pd.to_datetime(history["week_date"])

        predictions: list[float] = []
        for forecast_week in sorted(forecast_weeks):
            candidate = pd.concat(
                [
                    history,
                    pd.DataFrame(
                        {
                            "week_date": [pd.to_datetime(forecast_week)],
                            "units_sold": [0.0],
                        }
                    ),
                ],
                ignore_index=True,
            )
            features = self.feature_service.add_time_series_features(candidate)
            X = features.tail(1)[feature_columns]
            prediction = max(0.0, float(model.predict(X)[0]))
            predictions.append(prediction)

            history = pd.concat(
                [
                    history,
                    pd.DataFrame(
                        {
                            "week_date": [pd.to_datetime(forecast_week)],
                            "units_sold": [prediction],
                        }
                    ),
                ],
                ignore_index=True,
            )

        by_week = dict(zip(sorted(forecast_weeks), predictions))
        return [by_week[forecast_week] for forecast_week in forecast_weeks]
