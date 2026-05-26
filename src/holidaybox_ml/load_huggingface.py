from __future__ import annotations

import asyncio


def main() -> None:
    try:
        print("Starting one-time Hugging Face -> database load...")
        from holidaybox_ml.data.ingest import RawDataExtractor

        table_names = asyncio.run(RawDataExtractor().load_huggingface_to_database())
    except Exception as exc:
        raise SystemExit(str(exc)) from None

    print(f"Loaded Hugging Face tables into database: {', '.join(table_names)}")


if __name__ == "__main__":
    main()
