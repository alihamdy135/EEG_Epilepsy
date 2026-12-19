"""Minimal single-shot ADS1115 reader for a bench ECG front end."""
import time

from smbus2 import SMBus


class ADS1115:
    CONVERSION_REG = 0x00
    CONFIG_REG = 0x01
    VOLTS_PER_COUNT = 4.096 / 32768.0

    def __init__(self, bus_number=1, address=0x48, channel=0, vdd=3.3):
        if channel not in range(4):
            raise ValueError("ADS1115 single-ended channel must be 0..3")
        self.address = int(address)
        self.channel = int(channel)
        self.vdd = float(vdd)
        self.bus = SMBus(int(bus_number))

    def close(self):
        self.bus.close()

    def read_counts(self):
        # MUX 100..111 selects AIN0..AIN3 relative to GND.
        mux = 0b100 + self.channel
        config = (
            (1 << 15)              # Start single conversion
            | (mux << 12)
            | (0b001 << 9)         # PGA: +/-4.096 V
            | (1 << 8)              # Single-shot mode
            | (0b101 << 5)         # 250 samples/s
            | 0b11                  # Disable comparator
        )
        self.bus.write_i2c_block_data(
            self.address, self.CONFIG_REG, [(config >> 8) & 0xFF, config & 0xFF]
        )

        deadline = time.monotonic() + 0.1
        time.sleep(0.001)
        while time.monotonic() < deadline:
            status = self.bus.read_i2c_block_data(self.address, self.CONFIG_REG, 2)
            if status[0] & 0x80:   # OS=1: single conversion complete
                raw = self.bus.read_i2c_block_data(self.address, self.CONVERSION_REG, 2)
                value = (raw[0] << 8) | raw[1]
                return value - 65536 if value & 0x8000 else value
            time.sleep(0.001)
        raise TimeoutError("ADS1115 conversion did not complete")

    def read_voltage(self):
        counts = self.read_counts()
        volts = counts * self.VOLTS_PER_COUNT
        # Gain selects the ADC measurement range, not a safe input above VDD.
        if volts < 0.0 or volts > self.vdd:
            raise ValueError(
                f"A{self.channel} measured {volts:.4f} V outside 0..{self.vdd:.2f} V; "
                "check the analog front end and stop if the input may exceed the ADC supply"
            )
        return counts, volts
