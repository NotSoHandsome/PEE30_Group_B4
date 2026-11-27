from machine import Pin, I2C
import time
import bme280_float as bme280
from max30102 import MAX30102, MAX30105_PULSE_AMP_MEDIUM

# --- Instellingen ---
PRINT_INTERVAL_MS = 200   # hoe vaak de waarden geprint worden (was 2000)
I2C_FREQ = 100000         # 400000 gaf ENODEV bij de MAX30102, daarom terug naar 100 kHz

# --- I2C bus ---
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=I2C_FREQ)

ADDR_BME280 = 0x76
ADDR_BH1750 = 0x23
ADDR_MAX30102 = 0x57

# --- BME280 (oversampling x1 = snelste meting) ---
bme = bme280.BME280(mode=bme280.BME280_OSAMPLE_1, i2c=i2c, address=ADDR_BME280)

# --- BH1750 (geen driver nodig) ---
BH1750_POWER_ON = b'\x01'
BH1750_CONT_HRES = b'\x10'  # continu meten, 1 lux resolutie (~120 ms per meting)
# Nog sneller maar grover (4 lux, ~16 ms): b'\x13'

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
sensor.set_fifo_average(4)   # 400 / 4 = 100 samples per seconde (was 50)
sensor.set_active_leds_amplitude(MAX30105_PULSE_AMP_MEDIUM)

VINGER_DREMPEL = 50000  # IR-waarde boven dit getal = vinger aanwezig (ruwe schatting)

max_ok = True  # False zodra de MAX30102 niet meer antwoordt op de bus

def lees_max30102():
    """Geeft (rood, ir) van het laatste sample, of None als er geen nieuw sample is."""
    global max_ok
    try:
        sensor.check()
        rood = ir = None
        while sensor.available():
            rood = sensor.pop_red_from_storage()
            ir = sensor.pop_ir_from_storage()
        max_ok = True
    except OSError:
        # ENODEV e.d.: sensor niet bereikbaar, programma laten doorlopen
        max_ok = False
        return None
    if rood is None:
        return None
    return rood, ir

# --- Reed-sensor ---
# Bedrading: reed tussen GPIO4 en GND (interne pull-up)
reed = Pin(4, Pin.IN, Pin.PULL_UP)
reed_laatste = reed.value()

# --- Micro switch met hefboom ---
# Bedrading: COM -> GND, NO -> GPIO5 (NC blijft los)
# Met PULL_UP: 1 = hefboom los, 0 = hefboom ingedrukt
micro = Pin(5, Pin.IN, Pin.PULL_UP)
micro_laatste = micro.value()
micro_laatste_tijd = time.ticks_ms()
MICRO_DEBOUNCE_MS = 20   # negeer stuiteren van het contact

# --- Hoofdlus ---
print("Start meten (Ctrl+C om te stoppen)")
laatste_print = time.ticks_ms()
rood = ir = 0

while True:
    # Reed-sensor: direct melden bij verandering
    reed_nu = reed.value()
    if reed_nu != reed_laatste:
        reed_laatste = reed_nu
        # Met PULL_UP: 0 = contact gesloten (magneet dichtbij), 1 = open
        print("REED: magneet DICHTBIJ" if reed_nu == 0 else "REED: magneet weg")

    # Micro switch: direct melden bij verandering (met debounce)
    micro_nu = micro.value()
    if micro_nu != micro_laatste and time.ticks_diff(time.ticks_ms(), micro_laatste_tijd) >= MICRO_DEBOUNCE_MS:
        micro_laatste = micro_nu
        micro_laatste_tijd = time.ticks_ms()
        print("SWITCH: ingedrukt" if micro_nu == 0 else "SWITCH: los")

    # MAX30102 zo vaak mogelijk uitlezen zodat de FIFO niet overloopt
    meting = lees_max30102()
    if meting:
        rood, ir = meting

    # Elke PRINT_INTERVAL_MS alle waarden onder elkaar printen
    if time.ticks_diff(time.ticks_ms(), laatste_print) >= PRINT_INTERVAL_MS:
        laatste_print = time.ticks_ms()

        temp, druk, vocht = bme.read_compensated_data()
        lux = lees_lux()

        vinger = "ja" if ir > VINGER_DREMPEL else "nee"

        print("-" * 30)
        print("Temperatuur : {:.1f} C".format(temp))
        print("Luchtdruk   : {:.1f} hPa".format(druk / 100))
        print("Vochtigheid : {:.1f} %".format(vocht))
        print("Licht       : {:.0f} lux".format(lux))
        if max_ok:
            print("MAX30102    : rood={} ir={} vinger={}".format(rood, ir, vinger))
        else:
            print("MAX30102    : NIET BEREIKBAAR (controleer bedrading/voeding)")
        print("Reed        : {}".format("magneet dichtbij" if reed.value() == 0 else "magneet weg"))
        print("Micro switch: {}".format("ingedrukt" if micro.value() == 0 else "los"))

    time.sleep_ms(1)