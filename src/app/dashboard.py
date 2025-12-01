"""Streamlit dashboard interacting with REST API."""
from __future__ import annotations

import json
import os
from typing import Any, Dict

import pandas as pd
import requests
import streamlit as st


def load_api_url() -> str:
    
    try:
        return st.secrets["api_url"]
    except FileNotFoundError:
        return os.getenv("API_URL", "http://localhost:8000")
    except KeyError:
        return os.getenv("API_URL", "http://localhost:8000")


API_URL = load_api_url()


def call_api(method: str, path: str, **kwargs) -> Dict[str, Any]:
    resp = requests.request(method, f"{API_URL}{path}", **kwargs)
    if resp.status_code >= 400:
        st.error(resp.text)
        resp.raise_for_status()
    return resp.json()


def datasets_tab():
    st.header("Datasets")
    datasets = call_api("GET", "/datasets")
    st.json(datasets)
    uploaded = st.file_uploader("Upload CSV or JSON", type=["csv", "json"])
    name = st.text_input("Dataset name")
    if st.button("Upload") and uploaded and name:
        files = {"file": (uploaded.name, uploaded.getvalue())}
        resp = requests.post(f"{API_URL}/datasets", params={"name": name}, files=files)
        st.write(resp.json())

    delete_name = st.text_input("Dataset to delete")
    if st.button("Delete dataset") and delete_name:
        resp = requests.delete(f"{API_URL}/datasets/{delete_name}")
        st.write(resp.json())


def training_tab():
    st.header("Training")
    classes = call_api("GET", "/model-classes")
    st.json(classes)
    dataset = st.text_input("Dataset name for training")
    target = st.text_input("Target column")
    model_type = st.selectbox("Model type", list(classes.keys()))
    hyper_json = st.text_area("Hyperparameters (JSON)", value=json.dumps(classes[model_type]))
    if st.button("Train"):
        payload = {
            "dataset_name": dataset,
            "target_column": target,
            "model_type": model_type,
            "hyperparameters": json.loads(hyper_json or "{}"),
        }
        resp = requests.post(f"{API_URL}/train", json=payload)
        st.write(resp.json())


def inference_tab():
    st.header("Inference")
    models = call_api("GET", "/models")
    st.json(models)
    model_id = st.text_input("Model ID")
    records = st.text_area("Records JSON list", value="[]")
    if st.button("Predict"):
        payload = {"model_id": model_id, "records": json.loads(records)}
        resp = requests.post(f"{API_URL}/predict", json=payload)
        st.write(resp.json())


def main():
    st.title("ML Ops Dashboard")
    tab1, tab2, tab3 = st.tabs(["Datasets", "Training", "Inference"])
    with tab1:
        datasets_tab()
    with tab2:
        training_tab()
    with tab3:
        inference_tab()


if __name__ == "__main__":
    main()

