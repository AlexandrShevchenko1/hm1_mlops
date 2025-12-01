# ML Ops Homework Service

## Структура
- `src/app` – FastAPI сервис, вспомогательные функции, Streamlit дашборд.
- `src/mlops_grpc` – gRPC сервер и сгенерированные артефакты.
- `proto/model_service.proto` – определение gRPC.
- `scripts/grpc_client.py` – клиент для проверки gRPC.
- `data/` – локальное хранилище датасетов и моделей.
- `Makefile` – основные команды.
- `manifests/` – манифесты для Minikube (api, dashboard, minio, clearml).

## Старт локально

1. Создайте окружение и установите зависимости:
   ```bash
   make install
   source .venv/bin/activate
   ```
2. 
   ```bash
   make proto
   ```
3. Запустите REST API:
   ```bash
   make run-api
   ```
4. В новом терминале запустите gRPC сервис:
   ```bash
   make run-grpc
   ```
5. В отдельном терминале запустите Streamlit:
   ```bash
   make run-dashboard
   ```

6. Откройте дашборд http://localhost:8501. REST доступен на http://localhost:8000. gRPC слушает 50051.

### Работа с датасетами и моделями
- Загрузите CSV/JSON через дашборд или REST `POST /datasets?name=mydata`.
- Обучение: `POST /train` с телом `{"dataset_name": "mydata", "target_column": "target", "model_type": "logreg", "hyperparameters": {"max_iter": 200}}`.
- Инференс: `POST /predict` с `model_id` и списком объектов.
- Перечень классов моделей: `GET /model-classes`.
- Удаление датасета: `DELETE /datasets/{name}`.
- Удаление модели: `DELETE /models/{model_id}`.

### gRPC проверка
1. Убедитесь, что gRPC сервер запущен (`make run-grpc`).
2. Выполните клиент:
   ```bash
   PYTHONPATH=src python scripts/grpc_client.py
   ```
3. Добавьте свои параметры в `grpc_client.py` для обучения/инференса.

## DVC + MinIO/S3
1. Инициализируйте DVC:
   ```bash
   dvc init
   dvc remote add -d s3remote s3://mlops-bucket
   dvc remote modify s3remote endpointurl http://minio:9000
   dvc remote modify s3remote access_key_id bWlubWluaw==
   dvc remote modify s3remote secret_access_key bWlubWlua2V5
   dvc remote modify s3remote use_ssl false
   ```
2. Добавьте датасеты `dvc add data/datasets/*.csv` и запушьте `dvc push`.

## ClearML
- Эксперименты логируются в проект `mlops-homework`. Настройте `.env` с `CLEARML_API_ACCESS_KEY`, `CLEARML_API_SECRET_KEY`, `CLEARML_API_HOST`, `CLEARML_WEB_HOST`, `CLEARML_FILES_HOST`.
- По умолчанию ошибки ClearML логгируются как предупреждения, поэтому сервис работает даже без сервера ClearML.

## Запуск в Minikube (driver=docker)
Прописал автосборку в Makefile
1. Поднимите кластер:
   ```bash
   minikube start --driver=docker
   ```
2. Создайте образы в Minikube Docker:
   ```bash
   eval $(minikube -p minikube docker-env)
   docker build -t mlops-api -f manifests/Dockerfile.api .
   docker build -t mlops-dashboard -f manifests/Dockerfile.dashboard .
   ```
3. Примените манифесты:
   ```bash
   kubectl apply -f manifests/minio.yaml
   kubectl apply -f manifests/api.yaml
   kubectl apply -f manifests/dashboard.yaml
   kubectl apply -f manifests/clearml.yaml
   ```
4. Пробросьте порты:
   ```bash
   kubectl port-forward svc/api 8000:80
   kubectl port-forward svc/dashboard 8501:8501
   kubectl port-forward svc/minio 9000:9000
   ```
5. Проверьте `/health` и откройте дашборд. ClearML можно открыть через проброшенный веб‑порт.

## Логирование и обработка ошибок
- Все операции регистрируются через `loguru` (смотри `src/app/service.py` и `src/app/main.py`).
- Ошибки валидации возвращают 400, остальные ловятся глобальным обработчиком и отдают 500.

## Стайлгайд и документация
- Везде использованы docstring-и и типы. Swagger доступен на `/docs`, OpenAPI на `/openapi.json`.

## Пример данных
`tests/sample.csv` можно использовать для быстрого старта (двойной класс + целевая колонка `target`).
