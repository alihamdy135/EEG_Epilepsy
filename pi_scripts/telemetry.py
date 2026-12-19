"""Authenticated batch telemetry uploader. Keep device.env private."""
import json
import os
import urllib.error
import urllib.request


def publish_batch(samples, measured_rate_hz):
    origin = os.environ["DASHBOARD_ORIGIN"].rstrip("/")
    token = os.environ["DEVICE_TOKEN"]
    path = os.getenv("TELEMETRY_PATH", "/api/telemetry")
    device_id = os.getenv("DEVICE_ID", "ecg-pi")

    header_name = os.getenv("DEVICE_TOKEN_HEADER", "Authorization")
    token_prefix = os.getenv("DEVICE_TOKEN_PREFIX", "Bearer").strip()
    if token_prefix:
        token_prefix += " "
    payload = {
        "deviceId": device_id,
        "signal": "ECG",
        "sampleRateHz": round(float(measured_rate_hz), 3),
        "samples": samples,
    }
    request = urllib.request.Request(
        origin + path,
        data=json.dumps(payload, separators=(",", ":")).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            header_name: token_prefix + token,
        },
        method="POST",
    )
    timeout = float(os.getenv("UPLOAD_TIMEOUT_SECONDS", "6"))
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status, response.read().decode("utf-8", errors="replace")
