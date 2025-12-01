"""gRPC server exposing the same training and inference features."""
from __future__ import annotations

import json
from concurrent import futures
from pathlib import Path
import sys

import grpc
from grpc_tools import protoc
from loguru import logger

from app import service

BASE_DIR = Path(__file__).resolve().parent
GEN_DIR = BASE_DIR / "generated"
PROTO_PATH = BASE_DIR.parent.parent / "proto" / "model_service.proto"


def ensure_proto_compiled() -> None:
    """Compile protobuf definitions on demand."""
    GEN_DIR.mkdir(parents=True, exist_ok=True)
    output = protoc.main(
        [
            "",
            f"-I{PROTO_PATH.parent}",
            f"--python_out={GEN_DIR}",
            f"--grpc_python_out={GEN_DIR}",
            str(PROTO_PATH),
        ]
    )
    if output != 0:
        raise RuntimeError("Failed to compile proto files")


ensure_proto_compiled()

sys.path.append(str(GEN_DIR))

from .generated import model_service_pb2, model_service_pb2_grpc  # noqa: E402


class ModelService(model_service_pb2_grpc.ModelServiceServicer):
    """Implementation of gRPC service bindings."""

    def Health(self, request, context):  # noqa: N802
        return model_service_pb2.HealthResponse(status="ok")

    def ListModelClasses(self, request, context):  # noqa: N802
        classes = {name: json.dumps(params) for name, params in service.available_models().items()}
        return model_service_pb2.ModelClassesResponse(classes=classes)

    def ListDatasets(self, request, context):  # noqa: N802
        return model_service_pb2.DatasetsResponse(names=list(service.metadata_store.list_datasets().keys()))

    def TrainModel(self, request, context):  # noqa: N802
        try:
            params = json.loads(request.hyperparameters_json or "{}")
            meta = service.train_model(request.dataset_name, request.target_column, request.model_type, params)
            return model_service_pb2.ModelMeta(
                model_id=meta["model_id"],
                model_type=meta["model_type"],
                dataset_name=meta["dataset_name"],
                metrics_json=json.dumps(meta["metrics"]),
            )
        except Exception as exc:  # pragma: no cover - mapped to gRPC status
            context.set_details(str(exc))
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            return model_service_pb2.ModelMeta()

    def Predict(self, request, context):  # noqa: N802
        try:
            records = json.loads(request.records_json)
            preds = service.predict(request.model_id, records)
            return model_service_pb2.PredictResponse(predictions=[str(p) for p in preds])
        except Exception as exc:  # pragma: no cover
            context.set_details(str(exc))
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            return model_service_pb2.PredictResponse()


def serve(address: str = "0.0.0.0:50051") -> None:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    model_service_pb2_grpc.add_ModelServiceServicer_to_server(ModelService(), server)
    server.add_insecure_port(address)
    logger.info("gRPC server listening on %s", address)
    server.start()
    server.wait_for_termination()


if __name__ == "__main__":
    serve()

