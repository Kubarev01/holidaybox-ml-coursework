from __future__ import annotations

import logging

from holidaybox_ml import db
from holidaybox_ml.config.settings import settings
from holidaybox_ml.data.ingest import RawDataExtractor
from holidaybox_ml.data.preprocess import DataTransformer
from holidaybox_ml.learn.evaluation_service import EvaluationService
from holidaybox_ml.learn.feature_service import ForecastFeatureService
from holidaybox_ml.learn.model_registry import ModelRegistry
from holidaybox_ml.learn.training_service import TrainingService

logger = logging.getLogger(__name__)


class ForecastPipeline:
    def __init__(self) -> None:
        self.extractor = RawDataExtractor()
        self.data_transformer = DataTransformer()
        self.feature_service = ForecastFeatureService()
        self.evaluation_service = EvaluationService()
        self.registry = ModelRegistry(settings.model_latest_dir)
        self.training_service = TrainingService(
            registry=self.registry,
            evaluation_service=self.evaluation_service,
            feature_service=self.feature_service,
            min_weeks=settings.horizon_weeks,
        )

    async def run(self):
        tables = await self.extractor.extract()

        # Perform EDA
        self.data_transformer.perform_eda(tables)

        weekly_sales = self.feature_service.build_weekly_sales_from_tables(tables)

        results = []
        for store_id in sorted(weekly_sales["store_id"].unique()):
            result = self.training_service.train_one_store(
                weekly_sales=weekly_sales,
                store_id=int(store_id),
            )
            results.append(result)

        await db.save_training_results(results)
        return results
