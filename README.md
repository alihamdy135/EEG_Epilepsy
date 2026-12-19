# EEG Epilepsy Research Prototype

A research codebase with an EEG feature classifier, Raspberry Pi ECG acquisition scripts, and a Python API with a small browser interface.

## Signal paths

The repository has two separate signal paths:

- **Classifier:** the training notebook and prediction API use a pre-engineered EEG feature vector. The public repository includes the existing Random Forest artifact and its feature order.
- **Pi telemetry:** the Raspberry Pi scripts read ECG-front-end output through an ADS1115 and send sample batches to the telemetry endpoint configured in `device.env`.

ECG is not converted into real EEG by these scripts, and the ECG telemetry path is not an epilepsy diagnosis. The classifier is a research prototype and must not guide medical decisions.

## Repository layout

```text
model_training/
  train_full_model.ipynb     # Train and evaluate from a prepared EEG feature CSV
pi_scripts/
  ads1115.py                 # ADS1115 I2C reader
  check_ads1115_response.py  # Bench response check
  stream_ecg.py              # Continuous sample acquisition and queued uploads
  telemetry.py               # Authenticated telemetry client
  ecg-stream.service         # systemd user service
python_app/
  backend/
    main.py                  # FastAPI prediction and health endpoints
    requirements.txt
  frontend/
    index.html               # JSON feature-input form
main.py                      # Legacy deployment entry point
rf_model.joblib              # Existing model artifact
rf_features.json             # Feature order expected by the existing model
```

## Train the model

1. Prepare a CSV of already extracted EEG features and a binary target column. Expected labels are `0 = non-epileptic` and `1 = epileptic`; update the notebook's label map if your dataset uses other names.
2. Keep the CSV outside Git. The notebook expects `data/eeg_features.csv` at the repository root.
3. Open `model_training/train_full_model.ipynb`. Set `TARGET_COLUMN` and, if available, `GROUP_COLUMN` to a patient identifier.
4. Run the notebook. It reports held-out metrics and saves the final pipeline plus feature order under `python_app/backend/models/`.

The notebook trains on pre-engineered features; it does not perform raw EEG signal processing. Patient-separated evaluation is recommended. If patient IDs are unavailable, the notebook warns that a row-wise split may overstate performance.

## Run the Python app

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r python_app/backend/requirements.txt
uvicorn python_app.backend.main:app --host 0.0.0.0 --port 8000
```

Open `http://127.0.0.1:8000`. The app serves the frontend at `/`, lists required feature names at `/features`, reports model availability at `/health`, and accepts predictions at `/predict`. The backend looks for artifacts under `python_app/backend/models/` first, then uses the existing root-level model files as a fallback.

The original root-level `main.py` and `Dockerfile` are retained for the existing deployment entry point.

## Raspberry Pi ECG stream

1. Enable I2C and confirm the ADS1115 appears at address `0x48` on bus 1.
2. Install `smbus2` on the Pi.
3. Copy `pi_scripts/*.py` and `pi_scripts/ecg-stream.service` into `~/ecg-monitor/`.
4. Copy `pi_scripts/device.env.example` to `~/ecg-monitor/device.env`. Set the dashboard origin, device ID, and device token on the Pi only; protect the file with `chmod 600 ~/ecg-monitor/device.env`.
5. Confirm the ECG front end's output and supply labels before connecting it. With the ADC powered at 3.3 V, A0 must remain between GND and VDD. The ±4.096 V gain setting does not permit input above the supply.
6. Install and start the user service:

```bash
mkdir -p ~/.config/systemd/user
install -m 644 ~/ecg-monitor/ecg-stream.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now ecg-stream.service
journalctl --user -u ecg-stream.service -f
```

The example telemetry payload and token header may need alignment with the deployed endpoint's API contract. Never commit the real device token or Wi-Fi credentials.

## Data and safety

- EEG datasets and patient identifiers are excluded; obtain and use data under its applicable license and ethics approvals.
- Do not commit private datasets, credentials, `.env` files, or private keys.
- This is bench/research software, not a medical device. A model output cannot diagnose epilepsy or replace a qualified clinician.
- Verify sensor module pin labels and analog output range before powering or attaching electrodes.
