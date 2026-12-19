#!/usr/bin/env python3
"""Continuous ADS1115 ECG bench capture with nonblocking batch uploads."""
import logging
import os
import queue
import signal
import threading
import time
from datetime import datetime, timezone

from ads1115 import ADS1115
from telemetry import publish_batch

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper(),
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("ecg-stream")
stop_event = threading.Event()
upload_queue = queue.Queue(maxsize=4)


def upload_worker():
    while not stop_event.is_set() or not upload_queue.empty():
        try:
            item = upload_queue.get(timeout=0.25)
        except queue.Empty:
            continue
        if item is None:
            upload_queue.task_done()
            break
        samples, measured_rate = item
        try:
            status, response = publish_batch(samples, measured_rate)
            log.info("Published %d samples (HTTP %s)", len(samples), status)
        except Exception as exc:
            log.error("Upload failed: %s", exc)
        finally:
            upload_queue.task_done()


def request_stop(_signum, _frame):
    stop_event.set()


def main():
    bus = int(os.getenv("I2C_BUS", "1"))
    address = int(os.getenv("ADS1115_ADDRESS", "0x48"), 0)
    channel = int(os.getenv("ADS1115_CHANNEL", "0"))
    requested_rate = max(1.0, min(float(os.getenv("SAMPLE_RATE_HZ", "100")), 250.0))
    publish_seconds = max(0.5, float(os.getenv("PUBLISH_INTERVAL_SECONDS", "2")))
    batch_size = max(1, round(requested_rate * publish_seconds))

    adc = ADS1115(bus, address, channel)
    worker = threading.Thread(target=upload_worker, daemon=True)
    worker.start()
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)

    log.info("ECG acquisition started: bus=%d address=0x%02X A%d target=%.1f Hz",
             bus, address, channel, requested_rate)
    samples = []
    sample_ticks = []
    next_tick = time.monotonic()
    try:
        while not stop_event.is_set():
            wait = next_tick - time.monotonic()
            if wait > 0:
                stop_event.wait(wait)
            if stop_event.is_set():
                break

            tick = time.monotonic()
            try:
                counts, volts = adc.read_voltage()
            except Exception:
                log.exception("ADC read failed; acquisition continues")
                next_tick = time.monotonic() + 1.0 / requested_rate
                continue

            timestamp_ms = int(time.time() * 1000)
            samples.append({
                "timestampMs": timestamp_ms,
                "rawCount": counts,
                "voltageV": round(volts, 7),
            })
            sample_ticks.append(tick)

            next_tick += 1.0 / requested_rate
            if next_tick <= time.monotonic():
                next_tick = time.monotonic() + 1.0 / requested_rate

            if len(samples) >= batch_size:
                elapsed = sample_ticks[-1] - sample_ticks[0]
                measured_rate = ((len(sample_ticks) - 1) / elapsed) if elapsed > 0 else requested_rate
                try:
                    upload_queue.put_nowait((samples, measured_rate))
                except queue.Full:
                    log.warning("Upload queue full; dropping one batch to keep sampling live")
                samples, sample_ticks = [], []
    finally:
        stop_event.set()
        try:
            upload_queue.put_nowait(None)
        except queue.Full:
            pass
        worker.join(timeout=8)
        adc.close()
        log.info("ECG acquisition stopped")


if __name__ == "__main__":
    main()
