# Raspberry Pi scripts

These scripts acquire bench ECG-front-end output through ADS1115 at I2C address `0x48`, optionally check ADC response, and publish timestamped batches to the configured telemetry endpoint.

Install the Python dependency `smbus2`, enable I2C, verify the wiring and front-end labels, and use `device.env.example` as a template on the Pi. Store the real device token only in a Pi-local `device.env` file with restrictive permissions. The scripts continue acquisition while uploads run in a bounded background queue; check service logs for failed HTTP uploads.

This ECG stream is separate from the EEG-feature classifier. It does not synthesize real EEG or provide a validated epilepsy prediction.
