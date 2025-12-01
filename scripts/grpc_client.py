"""Simple gRPC client for manual testing."""
from __future__ import annotations

import grpc
from pathlib import Path
import sys
from grpc_tools import protoc

GEN_DIR = Path(__file__).parent.parent / "src/mlops_grpc/generated"
PROTO_PATH = Path(__file__).parent.parent / "proto/model_service.proto"

if not (GEN_DIR / "model_service_pb2.py").exists():
    protoc.main([
        "",
        f"-I{PROTO_PATH.parent}",
        f"--python_out={GEN_DIR}",
        f"--grpc_python_out={GEN_DIR}",
        str(PROTO_PATH),
    ])

sys.path.append(str(Path(__file__).parent.parent / "src"))
sys.path.append(str(GEN_DIR))

from mlops_grpc.generated import model_service_pb2, model_service_pb2_grpc  # type: ignore  # noqa: E402


def main() -> None:
    channel = grpc.insecure_channel("localhost:50051")
    client = model_service_pb2_grpc.ModelServiceStub(channel)
    print(client.Health(model_service_pb2.HealthRequest()))
    print(client.ListModelClasses(model_service_pb2.Empty()))

    datasets = client.ListDatasets(model_service_pb2.Empty())
    print("Datasets:", datasets.names)

    # Provide your dataset/model params below when testing manually

    # ---- TRAIN MODEL ----
    print("\n=== TRAIN MODEL ===")
    train_request = model_service_pb2.TrainRequest(
        dataset_name="toy_binary",
        target_column="target",
        model_type="logreg",
        hyperparameters_json='{"penalty": "l2", "C": 1.0}'
    )
    train_response = client.TrainModel(train_request)
    print("TrainModel response:", train_response)

    # ---- PREDICT ----
    print("\n=== PREDICT ===")
    predict_request = model_service_pb2.PredictRequest(
        model_id=train_response.model_id,
        records_json='[{"feature1": 5.0, "feature2": 6.0}]'
    )
    predict_response = client.Predict(predict_request)
    print("Prediction:", predict_response.predictions)

if __name__ == "__main__":
    main()

