''' 
mpremote connect auto cp Main.py :main.py 
mpremote connect auto cp heart_rate.py :heart_rate.py
mpremote connect auto reset
'''

from machine import Pin, I2C
import time
import bme280_float as bme280
from max30102 import MAX30102, MAX30105_PULSE_AMP_MEDIUM
from heart_rate import checkForBeat

# --- Instellingen ---
PRINT_INTERVAL_MS = 200
I2C_FREQ = 100000

# --- I2C ---
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=I2C_FREQ)

# --- BME280 ---
bme = bme280.BME280(mode=bme280.BME280_OSAMPLE_1, i2c=i2c, address=0x76)

# --- BH1750 ---
i2c.writeto(0x23, b'\x01')
i2c.writeto(0x23, b'\x10')

def lees_lux():
    data = i2c.readfrom(0x23, 2)
    return ((data[0] << 8) | data[1]) / 1.2

# --- MAX30102 ---
sensor = MAX30102(i2c=i2c)
sensor.setup_sensor()
sensor.set_sample_rate(100)
sensor.set_fifo_average(4)
sensor.set_active_leds_amplitude(MAX30105_PULSE_AMP_MEDIUM)

# --- Hartslag ---
last_beat = 0
bpm = 0
rates = [0] * 4
rate_spot = 0
finger_detected = False

# --- Reed & Switch ---
reed = Pin(4, Pin.IN, Pin.PULL_UP)
micro = Pin(5, Pin.IN, Pin.PULL_UP)

# --- Hoofdlus ---
print("Start meten...")
last_print = time.ticks_ms()
red = ir = 0

while True:
    sensor.check()
    while sensor.available():
        red = sensor.pop_red_from_storage()
        ir = sensor.pop_ir_from_storage()

        if ir > 50000:
            finger_detected = True
            if checkForBeat(ir):
                now = time.ticks_ms()
                if last_beat > 0:
                    delta = time.ticks_diff(now, last_beat)
                    if delta > 0:
                        beats_per_minute = 60000 / delta
                        if 20 < beats_per_minute < 255:
                            rates[rate_spot] = int(beats_per_minute)
                            rate_spot = (rate_spot + 1) % 4
                            bpm = sum(rates) // 4
                last_beat = now
        else:
            finger_detected = False
            bpm = 0

    if time.ticks_diff(time.ticks_ms(), last_print) >= PRINT_INTERVAL_MS:
        last_print = time.ticks_ms()

        temp, druk, vocht = bme.read_compensated_data()
        lux = lees_lux()

        print(f">temp:{temp:.1f}")
        print(f">druk:{druk/100:.1f}")
        print(f">vocht:{vocht:.1f}")
        print(f">lux:{lux:.0f}")
        print(f">ir:{ir}")
        print(f">vinger:{1 if finger_detected else 0}")
        print(f">bpm:{int(bpm) if bpm > 0 else 0}")
        print(f">reed:{0 if reed.value() == 0 else 1}")
        print(f">switch:{0 if micro.value() == 0 else 1}")

    time.sleep_ms(5)