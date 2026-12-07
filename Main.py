''' 
mpremote connect auto cp Main.py :main.py 
mpremote connect auto reset
'''

from machine import Pin, I2C
import time
import bme280_float as bme280
from max30102 import MAX30102, MAX30105_PULSE_AMP_MEDIUM
from heart_rate import checkForBeat, bereken_spo2

# --- Instellingen ---
PRINT_INTERVAL_MS = 250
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

# --- Hartslag & SpO2 ---
last_beat = 0
bpm = 0
rates = [0] * 8
rate_spot = 0
finger_detected = False

# Voor SpO2 (eenvoudige AC/DC schatting)
red_buf = []
ir_buf = []
spo2 = 0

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

            # Hartslag
            if checkForBeat(ir):
                now = time.ticks_ms()
                if last_beat > 0:
                    delta = time.ticks_diff(now, last_beat)
                    if 400 < delta < 1500:
                        beats = 60000 / delta
                        rates[rate_spot] = int(beats)
                        rate_spot = (rate_spot + 1) % 8
                        bpm = sum(rates) // 8
                last_beat = now

            # Buffers voor SpO2
            red_buf.append(red)
            ir_buf.append(ir)
            if len(red_buf) > 100:
                red_buf.pop(0)
                ir_buf.pop(0)

            # SpO2 berekenen als we genoeg samples hebben
            if len(red_buf) >= 50:
                red_dc = sum(red_buf) / len(red_buf)
                ir_dc = sum(ir_buf) / len(ir_buf)
                red_ac = (max(red_buf) - min(red_buf)) / 2
                ir_ac = (max(ir_buf) - min(ir_buf)) / 2
                spo2 = bereken_spo2(red_ac, ir_ac, red_dc, ir_dc)
        else:
            finger_detected = False
            bpm = 0
            spo2 = 0
            rates = [0] * 8
            red_buf = []
            ir_buf = []

    # Printen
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
        print(f">spo2:{int(spo2) if spo2 > 0 else 0}")
        print(f">reed:{0 if reed.value() == 0 else 1}")
        print(f">switch:{0 if micro.value() == 0 else 1}")

    time.sleep_ms(5)