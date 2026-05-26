from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import date

class HorizonExceptRange(BaseModel):
    start_date: date
    end_date: date

class HorizonExcept(BaseModel):
    dates: List[date]
    ranges: List[HorizonExceptRange]

class Horizon(BaseModel):
    start_date: date
    end_date: date
    weeks: Optional[int] = Field(default=None, ge=1, le=52)
    except_: Optional[HorizonExcept] = Field(default=None, alias='except')

class ForecastRequest(BaseModel):
    model_version: str = "latest"
    store_ids: List[int]
    horizon: Horizon

class ForecastItem(BaseModel):
    forecast_week: date
    units: int

class ForecastResult(BaseModel):
    store_id: int
    forecast: List[ForecastItem]

class ForecastError(BaseModel):
    store_id: int
    code: str
    message: str

class ForecastMeta(BaseModel):
    requested_stores: int
    success_stores: int
    failed_stores: int

class ForecastResponse(BaseModel):
    model_version: str
    store_ids: List[int]
    horizon: Horizon
    results: List[ForecastResult]
    errors: List[ForecastError]
    meta: ForecastMeta

class TrainResponse(BaseModel):
    success: bool
    model_version: str
    trained_stores: int
    metrics_summary: Dict[str, Any]

class PipelineRunResponse(BaseModel):
    status: str
