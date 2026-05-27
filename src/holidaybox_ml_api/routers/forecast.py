from fastapi import APIRouter, Depends, HTTPException
from holidaybox_ml_api.dependencies import current_user
from holidaybox_ml_api.schemas.forecast import (
    ForecastRequest,
    ForecastResponse,
    TrainResponse,
)
from holidaybox_ml_api.services.forecast_service import ForecastService
from holidaybox_ml.pipelines.forecast_pipeline import ForecastPipeline

router = APIRouter(dependencies=[Depends(current_user)])

forecast_service = ForecastService()


@router.post(
    "/forecast",
    description="прогноз продаж на указанный период",
    response_model=ForecastResponse,
)
async def forecast(request: ForecastRequest) -> ForecastResponse:
    return await forecast_service.forecast(request)


@router.get("/train", description="обучение модели", response_model=TrainResponse)
async def train() -> TrainResponse:
    try:
        pipeline = ForecastPipeline()
        results = await pipeline.run()

        # считаем количество обученных моделей и метрики
        trained_stores = sum(1 for r in results if r.status == "trained")
        mae_list = [r.mae for r in results if r.mae is not None]
        smape_list = [r.smape for r in results if r.smape is not None]

        metrics_summary = {}
        if mae_list:
            metrics_summary["mae_avg"] = sum(mae_list) / len(mae_list)
        if smape_list:
            metrics_summary["smape_avg"] = sum(smape_list) / len(smape_list)

        # Get latest model version from trained results
        model_versions = [r.model_version for r in results if r.model_version]
        model_version = model_versions[-1] if model_versions else "unknown"

        return TrainResponse(
            success=True,
            model_version=model_version,
            trained_stores=trained_stores,
            metrics_summary=metrics_summary,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
