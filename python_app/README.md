# Python application

The backend contains the FastAPI classifier API. The frontend is a static page served at the API root. The classifier expects the complete ordered EEG feature vector published in `rf_features.json`; the Raspberry Pi ECG stream is a separate telemetry path.
