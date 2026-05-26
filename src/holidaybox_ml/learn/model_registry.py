import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd
import logging


class ModelRegistry:

    def __init__(self, artifacts_dir: Path) -> None:
        self.artifacts_dir = artifacts_dir
        self.logger = logging.getLogger(__name__)

    def save_model(
            self,
            model,
            store_id: int,
            mae: float,
            smape_value: float,
            train_start: Optional[pd.Timestamp] = None,
            train_end: Optional[pd.Timestamp] = None,
    ) -> tuple[Path, str]:
        """
        формат вывода
        latest:
          artifacts/latest/by_store/<store_id>/model.pkl
          artifacts/latest/by_store/<store_id>/meta.json

        legacy:
          artifacts/legacy/by_store/<store_id>/<timestamp>-model.pkl
          artifacts/legacy/by_store/<store_id>/<timestamp>-meta.json
        """
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        latest_dir = self.artifacts_dir / "by_store" / str(store_id)
        latest_dir.mkdir(parents=True, exist_ok=True)

        latest_model_path = latest_dir / "model.pkl"
        latest_meta_path = latest_dir / "meta.json"

        legacy_root = self.artifacts_dir.parent / "legacy"  # artifacts/latest -> artifacts/legacy
        legacy_dir = legacy_root / "by_store" / str(store_id)
        legacy_dir.mkdir(parents=True, exist_ok=True)

        legacy_model_path = legacy_dir / f"{timestamp}-model.pkl"
        legacy_meta_path = legacy_dir / f"{timestamp}-meta.json"

        if latest_model_path.exists():
            prev_version = None
            if latest_meta_path.exists():
                try:
                    prev_version = json.loads(
                        latest_meta_path.read_text(encoding="utf-8")
                    ).get("model_version")
                except Exception:
                    prev_version = None

            if not prev_version:
                prev_version = str(int(latest_model_path.stat().st_mtime))

            prev_legacy_model = legacy_dir / f"{prev_version}-model.pkl"
            prev_legacy_meta = legacy_dir / f"{prev_version}-meta.json"

            shutil.move(str(latest_model_path), str(prev_legacy_model))
            self.logger.info("Последняя актуальная модель вынесена в /legacy | store_id=%s | to=%s", store_id, prev_legacy_model)

            if latest_meta_path.exists():
                shutil.move(str(latest_meta_path), str(prev_legacy_meta))
                self.logger.info("Последние актуальные мета-данные модели вынесены в /legacy | store_id=%s | to=%s", store_id,
                            prev_legacy_meta)

        joblib.dump(model, latest_model_path)

        meta = {
            "store_id": store_id,
            "model_version": timestamp,
            "created_at": timestamp,
            "metrics": {
                "mae": float(mae),
                "smape": float(smape_value),
            },
            "train_range": {
                "start_date": train_start.date().isoformat() if train_start is not None else None,
                "end_date": train_end.date().isoformat() if train_end is not None else None,
            },
            "paths": {
                "latest_model": str(latest_model_path),
            },
        }

        latest_meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

        self.logger.info(
            "Сохранены последние model+meta | store_id=%s | version=%s | model=%s | meta=%s",
            store_id, timestamp, latest_model_path, latest_meta_path
        )

        # (опционально) сохраняем копию меты в legacy для новой версии
        # чтобы legacy было полностью самодостаточным:
        shutil.copy2(str(latest_model_path), str(legacy_model_path))
        legacy_meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

        return latest_model_path, timestamp
