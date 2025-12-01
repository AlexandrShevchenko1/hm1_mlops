"""FastAPI application exposing training and inference endpoints."""
from __future__ import annotations

from typing import Any, Dict, List

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from loguru import logger

from .schemas import HealthResponse, PredictRequest, RetrainRequest, TrainRequest
from .service import (
    available_models,
    metadata_store,
    predict,
    remove_model,
    retrain,
    save_dataset,
    train_model,
)

app = FastAPI(title="ML Ops Homework Service", version="1.0.0")


@app.get("/")
def root() -> Dict[str, Any]:
    return {
        "message": "ML Ops service is running. Use /docs for interactive REST reference.",
        "health": "/health",
        "docs": "/docs",
    }


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Liveness probe endpoint."""
    return HealthResponse(status="ok")


@app.get("/model-classes")
def list_model_classes() -> Dict[str, Dict[str, Any]]:
    """Return available model classes and their default hyperparameters."""
    return available_models()


@app.get("/datasets")
def list_datasets() -> Dict[str, Any]:
    """List registered datasets."""
    return metadata_store.list_datasets()


@app.post("/datasets")
def upload_dataset(name: str, file: UploadFile = File(...)) -> Dict[str, Any]:
    """Upload a dataset in CSV or JSON format."""
    suffix = Path(file.filename).suffix
    if suffix not in {".csv", ".json"}:
        raise HTTPException(status_code=400, detail="Only CSV or JSON supported")
    content = file.file.read()
    path, df = save_dataset(name, content, suffix)
    return {"path": path, "rows": len(df)}


@app.delete("/datasets/{name}")
def delete_dataset(name: str) -> Dict[str, str]:
    metadata_store.remove_dataset(name)
    return {"status": "deleted", "dataset": name}


@app.get("/models")
def list_models() -> Dict[str, Any]:
    """List trained models."""
    return metadata_store.list_models()


@app.post("/train")
def train(request: TrainRequest) -> Dict[str, Any]:
    """Train a model on a registered dataset."""
    try:
        meta = train_model(request.dataset_name, request.target_column, request.model_type, request.hyperparameters)
        return meta
    except ValueError as exc:
        logger.exception("Training failed")
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/predict")
def predict_endpoint(request: PredictRequest) -> Dict[str, Any]:
    """Run inference with a stored model."""
    try:
        preds = predict(request.model_id, request.records)
        return {"predictions": preds}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/retrain")
def retrain_endpoint(request: RetrainRequest) -> Dict[str, Any]:
    """Retrain an existing model with new hyperparameters."""
    try:
        meta = retrain(request.model_id, request.hyperparameters)
        return meta
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/models/{model_id}")
def delete_model(model_id: str) -> Dict[str, str]:
    remove_model(model_id)
    return {"status": "deleted", "model": model_id}


@app.exception_handler(Exception)
async def fallback_exception_handler(request, exc):
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})

