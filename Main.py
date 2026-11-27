from machine import Pin, I2C
import time
import bme280_float as bme280
from max30102 import MAX30102, MAX30105_PULSE_AMP_MEDIUM

# --- Instellingen ---
PRINT_INTERVAL_MS = 200   # hoe vaak de waarden geprint worden
I2C_FREQ = 100000

# --- I2C bus ---
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=I2C_FREQ)

ADDR_BME280 = 0x76
ADDR_BH1750 = 0x23
ADDR_MAX30102 = 0x57

# --- BME280 ---
bme = bme280.BME280(mode=bme280.BME280_OSAMPLE_1, i2c=i2c, address=ADDR_BME280)

# --- BH1750 ---
BH1750_POWER_ON = b'\x01'
BH1750_CONT_HRES = b'\x10'

i2c.writeto(ADDR_BH1750, BH1750_POWER_ON)
i2c.writeto(ADDR_BH1750, BH1750_CONT_HRES)

def lees_lux():
    data = i2c.readfrom(ADDR_BH1750, 2)
    raw = (data[0] << 8) | data[1]
    return raw / 1.2

# --- MAX30102 ---
sensor = MAX30102(i2c=i2c, i2c_hex_address=ADDR_MAX30102)
sensor.setup_sensor()
sensor.set_sample_rate(400)
sensor.set_fifo_average(4)
sensor.set_active_leds_amplitude(MAX30105_PULSE_AMP_MEDIUM)

VINGER_DREMPEL = 50000
max_ok = True

def lees_max30102():
    global max_ok
    try:
        sensor.check()
        rood = ir = None
        while sensor.available():
            rood = sensor.pop_red_from_storage()
            ir = sensor.pop_ir_from_storage()
        max_ok = True
    except OSError:
        max_ok = False
        return None
    if rood is None:
        return None
    return rood, ir

# --- Reed-sensor ---
reed = Pin(4, Pin.IN, Pin.PULL_UP)
reed_laatste = reed.value()

# --- Micro switch ---
micro = Pin(5, Pin.IN, Pin.PULL_UP)
micro_laatste = micro.value()
micro_laatste_tijd = time.ticks_ms()
MICRO_DEBOUNCE_MS = 20

# --- Hoofdlus ---
print("Start meten (Ctrl+C om te stoppen)")
laatste_print = time.ticks_ms()
rood = ir = 0

while True:
    # Reed-sensor
    reed_nu = reed.value()
    if reed_nu != reed_laatste:
        reed_laatste = reed_nu
        print("REED:", "dichtbij" if reed_nu == 0 else "weg")

    # Micro switch
    micro_nu = micro.value()
    if micro_nu != micro_laatste and time.ticks_diff(time.ticks_ms(), micro_laatste_tijd) >= MICRO_DEBOUNCE_MS:
        micro_laatste = micro_nu
        micro_laatste_tijd = time.ticks_ms()
        print("SWITCH:", "ingedrukt" if micro_nu == 0 else "los")

    # MAX30102 uitlezen
    meting = lees_max30102()
    if meting:
        rood, ir = meting

    # Teleplot data sturen
    if time.ticks_diff(time.ticks_ms(), laatste_print) >= PRINT_INTERVAL_MS:
        laatste_print = time.ticks_ms()

        temp, druk, vocht = bme.read_compensated_data()
        lux = lees_lux()

        # Teleplot formaat (live grafieken)
        print(f">temp:{temp:.2f}")
        print(f">druk:{druk/100:.2f}")
        print(f">vocht:{vocht:.2f}")
        print(f">lux:{lux:.1f}")
        print(f">rood:{rood}")
        print(f">ir:{ir}")
        print(f">vinger:{1 if ir > VINGER_DREMPEL else 0}")
        print(f">reed:{0 if reed.value() == 0 else 1}")
        print(f">switch:{0 if micro.value() == 0 else 1}")

    time.sleep_ms(1)