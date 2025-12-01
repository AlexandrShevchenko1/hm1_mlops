"""Local storage helpers for datasets and models."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from loguru import logger


class MetadataStore:
    """Simple JSON-backed metadata store for datasets and models."""

    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write({"datasets": {}, "models": {}})
            logger.debug("Created new metadata store at %s", self.path)

    def _read(self) -> Dict[str, Any]:
        with self.path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _write(self, data: Dict[str, Any]) -> None:
        with self.path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

    def list_datasets(self) -> Dict[str, Any]:
        return self._read()["datasets"]

    def list_models(self) -> Dict[str, Any]:
        return self._read()["models"]

    def add_dataset(self, name: str, meta: Dict[str, Any]) -> None:
        data = self._read()
        data["datasets"][name] = meta
        self._write(data)
        logger.info("Dataset '%s' registered", name)

    def remove_dataset(self, name: str) -> None:
        data = self._read()
        info = data["datasets"].pop(name, None)
        self._write(data)
        if info:
            path = Path(info.get("path", ""))
            try:
                if path.exists():
                    path.unlink()
                    logger.info("Dataset file '%s' removed", path)
            except OSError as exc:
                logger.warning("Failed to remove dataset file %s: %s", path, exc)
        logger.info("Dataset '%s' removed", name)

    def add_model(self, model_id: str, meta: Dict[str, Any]) -> None:
        data = self._read()
        data["models"][model_id] = meta
        self._write(data)
        logger.info("Model '%s' registered", model_id)

    def update_model(self, model_id: str, meta: Dict[str, Any]) -> None:
        data = self._read()
        data["models"][model_id] = meta
        self._write(data)
        logger.info("Model '%s' updated", model_id)

    def remove_model(self, model_id: str) -> None:
        data = self._read()
        data["models"].pop(model_id, None)
        self._write(data)
        logger.info("Model '%s' removed", model_id)

    def get_model(self, model_id: str) -> Optional[Dict[str, Any]]:
        return self._read()["models"].get(model_id)

