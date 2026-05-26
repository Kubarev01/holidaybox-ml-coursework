from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd
from sqlalchemy import delete, inspect, select, text
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from holidaybox_ml.config.settings import settings
from holidaybox_ml.models import Base


def _normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    if url.startswith("sqlite:///"):
        return url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
    return url


_engine: AsyncEngine | None = None
AsyncSessionLocal: async_sessionmaker[AsyncSession] | None = None


def create_database_engine() -> AsyncEngine:
    if not settings.pg_conn:
        settings.database_path.parent.mkdir(parents=True, exist_ok=True)

    return create_async_engine(
        _normalize_database_url(settings.database_url),
        pool_pre_ping=True,
    )


def get_engine() -> AsyncEngine:
    global _engine

    if _engine is None:
        _engine = create_database_engine()
    return _engine


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    global AsyncSessionLocal

    if AsyncSessionLocal is None:
        AsyncSessionLocal = async_sessionmaker(
            bind=get_engine(),
            expire_on_commit=False,
            autoflush=False,
        )
    return AsyncSessionLocal


async def get_db() -> AsyncIterator[AsyncSession]:
    async with get_sessionmaker()() as db:
        yield db


def is_postgres() -> bool:
    return bool(settings.pg_conn)


def database_label() -> str:
    return "Postgres" if is_postgres() else "SQLite"


def _schema() -> str | None:
    return settings.pg_schema if is_postgres() else None


async def ensure_schema() -> None:
    schema = _schema()
    if not schema:
        return

    async with get_engine().begin() as conn:
        await conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))


async def create_tables() -> None:
    await ensure_schema()
    async with get_engine().begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def table_exists(table_name: str) -> bool:
    await ensure_schema()
    async with get_engine().connect() as conn:
        return await conn.run_sync(
            lambda sync_conn: inspect(sync_conn).has_table(
                table_name,
                schema=_schema(),
            )
        )


async def write_dataframe(
    table_name: str,
    df: pd.DataFrame,
    if_exists: str = "replace",
) -> None:
    await ensure_schema()

    def _write(sync_conn) -> None:
        df.to_sql(
            table_name,
            sync_conn,
            schema=_schema(),
            if_exists=if_exists,
            index=False,
            method="multi",
            chunksize=1_000,
        )

    async with get_engine().begin() as conn:
        await conn.run_sync(_write)


async def replace_model_dataframe(
    model: type[DeclarativeBase],
    df: pd.DataFrame,
) -> None:
    await create_tables()
    async with get_engine().begin() as conn:
        await conn.execute(delete(model))

        def _append(sync_conn) -> None:
            df.to_sql(
                model.__tablename__,
                sync_conn,
                schema=_schema(),
                if_exists="append",
                index=False,
                method="multi",
                chunksize=1_000,
            )

        await conn.run_sync(_append)


async def read_model_dataframe(model: type[DeclarativeBase]) -> pd.DataFrame:
    await create_tables()

    def _read(sync_conn) -> pd.DataFrame:
        return pd.read_sql_query(select(model), sync_conn)

    async with get_engine().connect() as conn:
        return await conn.run_sync(_read)


async def read_dataframe(table_name: str) -> pd.DataFrame:
    await ensure_schema()

    def _read(sync_conn) -> pd.DataFrame:
        return pd.read_sql_query(text(_select_all_sql(table_name)), sync_conn)

    async with get_engine().connect() as conn:
        return await conn.run_sync(_read)


async def save_snapshot(table_name: str, snapshot_path: Path) -> pd.DataFrame:
    df = await read_dataframe(table_name)
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(snapshot_path, index=False)
    return df


async def save_training_results(results: list[Any]) -> None:
    if not results:
        return

    await create_tables()
    run_id = str(uuid4())
    created_at = datetime.now(timezone.utc)
    rows = [
        {
            "run_id": run_id,
            "created_at": created_at,
            "store_id": result.store_id,
            "status": result.status,
            "reason": result.reason,
            "mae": result.mae,
            "smape": result.smape,
            "model_path": str(result.model_path) if result.model_path else None,
            "model_version": result.model_version,
        }
        for result in results
    ]
    await write_dataframe("store_training_results", pd.DataFrame(rows), if_exists="append")


async def save_forecast_response(response: Any) -> None:
    await create_tables()
    request_id = str(uuid4())
    created_at = datetime.now(timezone.utc)

    await write_dataframe(
        "store_forecast_requests",
        pd.DataFrame(
            [
                {
                    "request_id": request_id,
                    "created_at": created_at,
                    "model_version": response.model_version,
                    "store_ids": ",".join(map(str, response.store_ids)),
                    "horizon_start_date": response.horizon.start_date,
                    "horizon_end_date": response.horizon.end_date,
                    "requested_stores": response.meta.requested_stores,
                    "success_stores": response.meta.success_stores,
                    "failed_stores": response.meta.failed_stores,
                }
            ]
        ),
        if_exists="append",
    )

    result_rows = [
        {
            "request_id": request_id,
            "created_at": created_at,
            "model_version": response.model_version,
            "store_id": result.store_id,
            "forecast_date": item.forecast_week,
            "units": item.units,
        }
        for result in response.results
        for item in result.forecast
    ]
    if result_rows:
        await write_dataframe(
            "store_forecast_results",
            pd.DataFrame(result_rows),
            if_exists="append",
        )

    error_rows = [
        {
            "request_id": request_id,
            "created_at": created_at,
            "model_version": response.model_version,
            "store_id": error.store_id,
            "code": error.code,
            "message": error.message,
        }
        for error in response.errors
    ]
    if error_rows:
        await write_dataframe(
            "store_forecast_errors",
            pd.DataFrame(error_rows),
            if_exists="append",
        )


def _select_all_sql(table_name: str) -> str:
    schema = _schema()
    if schema:
        return f'SELECT * FROM "{schema}"."{table_name}"'
    return f'SELECT * FROM "{table_name}"'
