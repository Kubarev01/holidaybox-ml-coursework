import asyncio

from holidaybox_ml.pipelines.forecast_pipeline import ForecastPipeline


def main() -> None:
    try:
        results = asyncio.run(ForecastPipeline().run())
    except Exception as exc:
        raise SystemExit(str(exc)) from None

    trained = sum(1 for result in results if result.status == "trained")
    skipped = sum(1 for result in results if result.status == "skipped")
    print(f"Training finished: trained={trained}, skipped={skipped}")


if __name__ == "__main__":
    main()
