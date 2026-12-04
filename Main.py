''' 
mpremote connect auto cp Main.py :main.py 
mpremote connect auto reset
'''
from machine import Pin, I2C
import time
import bme280_float as bme280
from max30102 import MAX30102, MAX30105_PULSE_AMP_MEDIUM

# --- Instellingen ---
PRINT_INTERVAL_MS = 200
I2C_FREQ = 100000

# --- I2C ---
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=I2C_FREQ)

# --- Sensoren ---
bme = bme280.BME280(mode=bme280.BME280_OSAMPLE_1, i2c=i2c, address=0x76)

i2c.writeto(0x23, b'\x01')  # BH1750 power on
i2c.writeto(0x23, b'\x10')  # continuous high res

def lees_lux():
    data = i2c.readfrom(0x23, 2)
    return ((data[0] << 8) | data[1]) / 1.2

# --- MAX30102 ---
sensor = MAX30102(i2c=i2c)
sensor.setup_sensor()
sensor.set_sample_rate(100)          # lager is stabieler voor hartslag
sensor.set_fifo_average(4)
sensor.set_active_leds_amplitude(MAX30105_PULSE_AMP_MEDIUM)

# --- Hartslag ---
ir_buffer = []
last_beat = 0
bpm = 0
finger_detected = False

def update_heart_rate(ir):
    global ir_buffer, last_beat, bpm, finger_detected

    if ir < 50000:
        finger_detected = False
        bpm = 0
        ir_buffer = []
        return

    finger_detected = True
    ir_buffer.append(ir)

    # Houd alleen laatste 100 samples
    if len(ir_buffer) > 100:
        ir_buffer.pop(0)

    if len(ir_buffer) < 50:
        return

    # Eenvoudige piekdetectie
    current = ir_buffer[-5]
    if current == max(ir_buffer[-15:]):
        now = time.ticks_ms()
        if last_beat > 0:
            interval = time.ticks_diff(now, last_beat)
            if 400 < interval < 1500:          # tussen 40 en 150 BPM
                new_bpm = 60000 / interval
                # Smooth
                if bpm == 0:
                    bpm = new_bpm
                else:
                    bpm = bpm * 0.7 + new_bpm * 0.3
        last_beat = now

# --- Reed & Switch ---
reed = Pin(4, Pin.IN, Pin.PULL_UP)
micro = Pin(5, Pin.IN, Pin.PULL_UP)

# --- Hoofdlus ---
print("Start meten...")
last_print = time.ticks_ms()
red = ir = 0

while True:
    # MAX30102 uitlezen
    sensor.check()
    while sensor.available():
        red = sensor.pop_red_from_storage()
        ir = sensor.pop_ir_from_storage()
        update_heart_rate(ir)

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
        print(f">reed:{0 if reed.value() == 0 else 1}")
        print(f">switch:{0 if micro.value() == 0 else 1}")

    time.sleep_ms(5)