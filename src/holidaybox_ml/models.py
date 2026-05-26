from __future__ import annotations

from datetime import datetime

from sqlalchemy import Date, DateTime, Float, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from holidaybox_ml.config.settings import settings


def _table_args() -> dict[str, str]:
    if settings.pg_conn:
        return {"schema": settings.pg_schema}
    return {}


class Base(DeclarativeBase):
    pass


class WalmartTrain(Base):
    __tablename__ = "walmart_train"
    __table_args__ = _table_args()

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    dept: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    date: Mapped[Date] = mapped_column(Date, index=True, nullable=False)
    weekly_sales: Mapped[float] = mapped_column(Float, nullable=False)
    is_holiday: Mapped[int] = mapped_column(Integer, nullable=False)


class WalmartTest(Base):
    __tablename__ = "walmart_test"
    __table_args__ = _table_args()

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    dept: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    date: Mapped[Date] = mapped_column(Date, index=True, nullable=False)
    is_holiday: Mapped[int] = mapped_column(Integer, nullable=False)


class WalmartFeature(Base):
    __tablename__ = "walmart_features"
    __table_args__ = _table_args()

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    date: Mapped[Date] = mapped_column(Date, index=True, nullable=False)
    temperature: Mapped[float | None] = mapped_column(Float)
    fuel_price: Mapped[float | None] = mapped_column(Float)
    markdown1: Mapped[float | None] = mapped_column(Float)
    markdown2: Mapped[float | None] = mapped_column(Float)
    markdown3: Mapped[float | None] = mapped_column(Float)
    markdown4: Mapped[float | None] = mapped_column(Float)
    markdown5: Mapped[float | None] = mapped_column(Float)
    cpi: Mapped[float | None] = mapped_column(Float)
    unemployment: Mapped[float | None] = mapped_column(Float)
    is_holiday: Mapped[int] = mapped_column(Integer, nullable=False)


class WalmartStore(Base):
    __tablename__ = "walmart_stores"
    __table_args__ = _table_args()

    store: Mapped[int] = mapped_column(Integer, primary_key=True)
    type: Mapped[str] = mapped_column(String(8), nullable=False)
    size: Mapped[int] = mapped_column(Integer, nullable=False)


class TrainingResult(Base):
    __tablename__ = "store_training_results"
    __table_args__ = _table_args()

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    store_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(128))
    mae: Mapped[float | None] = mapped_column(Float)
    smape: Mapped[float | None] = mapped_column(Float)
    model_path: Mapped[str | None] = mapped_column(String(512))
    model_version: Mapped[str | None] = mapped_column(String(64), index=True)


class ForecastRequestRecord(Base):
    __tablename__ = "store_forecast_requests"
    __table_args__ = _table_args()

    request_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    store_ids: Mapped[str] = mapped_column(String(2048), nullable=False)
    horizon_start_date: Mapped[Date] = mapped_column(Date, nullable=False)
    horizon_end_date: Mapped[Date] = mapped_column(Date, nullable=False)
    requested_stores: Mapped[int] = mapped_column(Integer, nullable=False)
    success_stores: Mapped[int] = mapped_column(Integer, nullable=False)
    failed_stores: Mapped[int] = mapped_column(Integer, nullable=False)


class ForecastResultRecord(Base):
    __tablename__ = "store_forecast_results"
    __table_args__ = _table_args()

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    request_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    store_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    forecast_date: Mapped[Date] = mapped_column(Date, nullable=False)
    units: Mapped[int] = mapped_column(Integer, nullable=False)


class ForecastErrorRecord(Base):
    __tablename__ = "store_forecast_errors"
    __table_args__ = _table_args()

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    request_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    store_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(String(1024), nullable=False)


WALMART_TABLE_MODELS = {
    "train": WalmartTrain,
    "stores": WalmartStore,
    "features": WalmartFeature,
    "test": WalmartTest,
}
