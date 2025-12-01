.PHONY: install run-api run-grpc run-dashboard proto k8s-start k8s-build k8s-apply k8s-port-forward k8s-up

install:
	python3 -m venv .venv && . .venv/bin/activate && python3 -m pip install -r requirements.txt

run-api:
	uvicorn app.main:app --app-dir src --host 0.0.0.0 --port 8000

run-grpc:
	PYTHONPATH=src python -m mlops_grpc.server

run-dashboard:
	streamlit run src/app/dashboard.py --server.address 0.0.0.0 --server.port 8501

proto:
	python -m grpc_tools.protoc -Iproto --python_out=src/mlops_grpc/generated --grpc_python_out=src/mlops_grpc/generated proto/model_service.proto

k8s-start:
	minikube start --driver=docker

k8s-build:
	eval $$(minikube -p minikube docker-env) && \
	docker build -t mlops-api -f manifests/Dockerfile.api . && \
	docker build -t mlops-dashboard -f manifests/Dockerfile.dashboard .

k8s-apply:
	kubectl apply -f manifests/minio.yaml
	kubectl apply -f manifests/api.yaml
	kubectl apply -f manifests/dashboard.yaml
	kubectl apply -f manifests/clearml.yaml

k8s-up: k8s-start k8s-build k8s-apply
	@echo "Cluster and services are up. Now run: make k8s-port-forward"

k8s-port-forward:
	kubectl port-forward svc/api 8000:80 &
	kubectl port-forward svc/dashboard 8501:8501 &
	kubectl port-forward svc/minio 9000:9000 &
	kubectl port-forward svc/clearml 8080:8080 &
	@echo "Port-forwarding started. Open:"
	@echo "  API:      http://localhost:8000/health"
	@echo "  Dashboard: http://localhost:8501"
	@echo "  MinIO:    http://localhost:9000"
	@echo "  ClearML:  http://localhost:8080"
	