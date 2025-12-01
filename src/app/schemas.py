"""Pydantic schemas for API payloads."""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DatasetInfo(BaseModel):
    name: str
    rows: int
    target: Optional[str]


class TrainRequest(BaseModel):
    dataset_name: str = Field(..., description="Registered dataset name")
    target_column: str
    model_type: str = Field(..., description="logreg or random_forest")
    hyperparameters: Dict[str, Any] = Field(default_factory=dict)


class PredictRequest(BaseModel):
    model_id: str
    records: List[Dict[str, Any]]


class RetrainRequest(BaseModel):
    model_id: str
    hyperparameters: Dict[str, Any] = Field(default_factory=dict)


class ModelInfo(BaseModel):
    model_id: str
    model_type: str
    dataset_name: str
    metrics: Dict[str, Any]


class HealthResponse(BaseModel):
    status: str

