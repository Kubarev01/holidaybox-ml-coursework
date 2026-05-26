from fastapi import FastAPI, HTTPException

from holidaybox_ml.pipelines.forecast_pipeline import ForecastPipeline

app = FastAPI(title="HolidayBox ML Service")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/train")
@app.get("/train")
async def train() -> dict:
    try:
        results = await ForecastPipeline().run()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    trained_stores = sum(1 for result in results if result.status == "trained")
    skipped_stores = sum(1 for result in results if result.status == "skipped")
    mae_values = [result.mae for result in results if result.mae is not None]
    smape_values = [result.smape for result in results if result.smape is not None]
    model_versions = [
        result.model_version for result in results if result.model_version
    ]

    metrics_summary = {}
    if mae_values:
        metrics_summary["mae_avg"] = sum(mae_values) / len(mae_values)
    if smape_values:
        metrics_summary["smape_avg"] = sum(smape_values) / len(smape_values)

    return {
        "success": True,
        "model_version": model_versions[-1] if model_versions else "unknown",
        "trained_stores": trained_stores,
        "skipped_stores": skipped_stores,
        "metrics_summary": metrics_summary,
    }
