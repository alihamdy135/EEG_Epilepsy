# Model training

Open `train_full_model.ipynb` with Jupyter. It expects a prepared EEG feature CSV at `../data/eeg_features.csv`; the dataset is intentionally not included. The notebook evaluates a Random Forest pipeline, supports patient-grouped holdout when a patient column is available, and writes deployment artifacts to `../python_app/backend/models/`.

The notebook uses the repository's `rf_features.json` order when present. It trains from precomputed features; raw EEG feature extraction is outside this notebook.
