"""Core service functions for training and inference."""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import pandas as pd
from clearml import Model as ClearMLModel, Task
from loguru import logger
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

from .config import get_settings
from .storage import MetadataStore


settings = get_settings()
metadata_store = MetadataStore(settings.data_dir / "metadata.json")


def save_dataset(name: str, content: bytes, suffix: str) -> Tuple[str, pd.DataFrame]:
    """Persist uploaded dataset and register metadata."""
    target_path = settings.datasets_dir / f"{name}{suffix}"
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_bytes(content)
    if suffix == ".json":
        df = pd.read_json(target_path)
    else:
        df = pd.read_csv(target_path)
    metadata_store.add_dataset(name, {"path": str(target_path), "rows": len(df)})
    logger.info("Dataset %s saved to %s", name, target_path)
    return str(target_path), df


def load_dataset(name: str) -> pd.DataFrame:
    datasets = metadata_store.list_datasets()
    info = datasets.get(name)
    if not info:
        raise ValueError(f"Dataset {name} not found")
    path = Path(info["path"])
    if path.suffix == ".json":
        return pd.read_json(path)
    return pd.read_csv(path)


def available_models() -> Dict[str, Dict[str, Any]]:
    return {
        "logreg": {"penalty": "l2", "C": 1.0},
        "random_forest": {"n_estimators": 100, "max_depth": None},
    }


def _create_model(model_type: str, hyperparameters: Dict[str, Any]):
    if model_type == "logreg":
        return LogisticRegression(**hyperparameters)
    if model_type == "random_forest":
        return RandomForestClassifier(**hyperparameters)
    raise ValueError("Unsupported model type")


def _log_clearml(task_name: str, parameters: Dict[str, Any], model_path: Path) -> None:
    try:
        task = Task.init(project_name=settings.clearml_project, task_name=task_name)
        task.connect(parameters)
        ClearMLModel.upload(model_id=None, name=model_path.name, local_model_path=str(model_path))
        task.close()
        logger.info("Logged model to ClearML")
    except Exception as exc:  # pragma: no cover - optional dependency
        logger.warning("ClearML logging skipped: %s", exc)


def train_model(dataset_name: str, target_column: str, model_type: str, hyperparameters: Dict[str, Any]) -> Dict[str, Any]:
    df = load_dataset(dataset_name)
    if target_column not in df.columns:
        raise ValueError("Target column missing from dataset")
    X = df.drop(columns=[target_column])
    y = df[target_column]
    model = _create_model(model_type, hyperparameters)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    accuracy = float(accuracy_score(y_test, preds))
    model_id = str(uuid.uuid4())
    model_path = settings.models_dir / f"{model_id}.joblib"
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "columns": list(X.columns)}, model_path)
    meta = {
        "model_id": model_id,
        "model_type": model_type,
        "dataset_name": dataset_name,
        "target": target_column,
        "metrics": {"accuracy": accuracy},
        "path": str(model_path),
    }
    metadata_store.add_model(model_id, meta)
    _log_clearml(f"{settings.clearml_task_name}-{model_type}", meta, model_path)
    logger.info("Model %s trained with accuracy %.3f", model_id, accuracy)
    return meta


def predict(model_id: str, records: List[Dict[str, Any]]) -> List[Any]:
    meta = metadata_store.get_model(model_id)
    if not meta:
        raise ValueError("Model not found")
    payload = joblib.load(meta["path"])
    model = payload["model"]
    columns = payload["columns"]
    df = pd.DataFrame(records)
    missing = set(columns) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    df = df[columns]
    return model.predict(df).tolist()


def retrain(model_id: str, hyperparameters: Dict[str, Any]) -> Dict[str, Any]:
    meta = metadata_store.get_model(model_id)
    if not meta:
        raise ValueError("Model not found")
    dataset_name = meta["dataset_name"]
    model_type = meta["model_type"]
    logger.info("Retraining model %s", model_id)
    new_meta = train_model(dataset_name, meta["target"], model_type, hyperparameters)
    metadata_store.update_model(model_id, new_meta)
    return new_meta


def remove_model(model_id: str) -> None:
    meta = metadata_store.get_model(model_id)
    if meta:
        Path(meta["path"]).unlink(missing_ok=True)
    metadata_store.remove_model(model_id)

