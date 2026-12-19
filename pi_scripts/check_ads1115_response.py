#!/usr/bin/env python3
"""Quick bench check for ADS1115 A0 response; does not diagnose ECG."""
import argparse
import statistics
import time

from ads1115 import ADS1115


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--interval", type=float, default=0.05)
    parser.add_argument("--bus", type=int, default=1)
    parser.add_argument("--address", type=lambda x: int(x, 0), default=0x48)
    parser.add_argument("--channel", type=int, default=0)
    args = parser.parse_args()

    adc = ADS1115(args.bus, args.address, args.channel)
    values = []
    start = time.monotonic()
    try:
        for i in range(args.samples):
            tick = time.monotonic()
            counts, volts = adc.read_voltage()
            values.append((counts, volts))
            print(f"{i + 1:03d}  counts={counts:6d}  voltage={volts:.6f} V")
            time.sleep(max(0.0, args.interval - (time.monotonic() - tick)))
    finally:
        adc.close()

    elapsed = time.monotonic() - start
    rates = (len(values) - 1) / elapsed if elapsed > 0 and len(values) > 1 else 0.0
    volts = [item[1] for item in values]
    print(f"Samples: {len(values)} | elapsed: {elapsed:.3f} s | measured rate: {rates:.2f} samples/s")
    print(f"Voltage min/mean/max: {min(volts):.6f} / {statistics.mean(volts):.6f} / {max(volts):.6f} V")


if __name__ == "__main__":
    main()
