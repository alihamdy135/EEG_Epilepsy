"""FastAPI wrapper for the repository's EEG-feature Random Forest."""
import json
from pathlib import Path
from typing import Dict, Optional

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parent
FRONTEND_FILE = BACKEND_DIR.parent / "frontend" / "index.html"
ARTIFACT_DIRS = [BACKEND_DIR / "models", REPO_ROOT]

app = FastAPI(
    title="EEG Epilepsy Research API",
    version="1.0.0",
    description="Research API that classifies a pre-engineered EEG feature vector.",
)

model = None
feature_names = []
model_load_error: Optional[str] = None

for directory in ARTIFACT_DIRS:
    model_path = directory / "rf_model.joblib"
    features_path = directory / "rf_features.json"
    if model_path.is_file() and features_path.is_file():
        try:
            model = joblib.load(model_path)
            feature_names = json.loads(features_path.read_text(encoding="utf-8"))["features"]
            model_load_error = None
            break
        except Exception as exc:
            model_load_error = str(exc)

if model is None and model_load_error is None:
    model_load_error = "No rf_model.joblib and rf_features.json pair was found."


class PredictionInput(BaseModel):
    data: Dict[str, float] = Field(
        ..., description="All model features as a feature-name-to-number mapping."
    )


@app.get("/", include_in_schema=False)
def home():
    if not FRONTEND_FILE.is_file():
        raise HTTPException(status_code=404, detail="Frontend file is missing.")
    return FileResponse(FRONTEND_FILE)


@app.get("/health")
def health():
    return {
        "status": "ok" if model is not None else "model_unavailable",
        "model_loaded": model is not None,
        "feature_count": len(feature_names),
        "detail": model_load_error,
    }


@app.get("/features")
def get_features():
    if model is None:
        raise HTTPException(status_code=503, detail=model_load_error)
    return {"features": feature_names, "count": len(feature_names)}


@app.post("/predict")
def predict(payload: PredictionInput):
    if model is None:
        raise HTTPException(status_code=503, detail=model_load_error)
    missing = [name for name in feature_names if name not in payload.data]
    if missing:
        raise HTTPException(
            status_code=422,
            detail={"message": "Missing required model features.", "missing": missing},
        )
    try:
        frame = pd.DataFrame([[payload.data[name] for name in feature_names]],
                             columns=feature_names)
        predicted = int(model.predict(frame)[0])
        confidence = None
        if hasattr(model, "predict_proba"):
            confidence = float(model.predict_proba(frame).max())
        label = {0: "Non-Epileptic", 1: "Epileptic"}.get(predicted, str(predicted))
        return {
            "prediction": predicted,
            "label": label,
            "confidence": confidence,
            "disclaimer": "Research output only; not a diagnosis.",
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not evaluate feature vector: {exc}")
