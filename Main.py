'''
mpremote connect auto cp lib/filters.py :lib/filters.py
mpremote connect auto cp lib/heart_rate.py :lib/heart_rate.py
mpremote connect auto cp lib/max30102/__init__.py :lib/max30102/__init__.py
mpremote connect auto cp lib/ble.py :lib/ble.py
mpremote connect auto cp lib/buffer.py :lib/buffer.py
mpremote connect auto cp lib/Cloud.py :lib/Cloud.py
mpremote connect auto cp lib/Wifi_secrets.py :lib/Wifi_secrets.py
mpremote connect auto cp Main.py :main.py
mpremote connect auto reset
'''

'''
mpremote connect auto ls
'''

from machine import Pin, I2C
import time
import bme280_float as bme280
from max30102 import MAX30102, MAX30105_PULSE_AMP_MEDIUM
import heart_rate as hr
from filters import Gemiddelde, Hysterese, Debounce, PulsMeter

# --- Instellingen ---
SLOW_INTERVAL_MS = 250      # BME280, BH1750, snelheid, cadans en rem
HR_PRINT_MS = 100           # hartslag-diagnose in Teleplot
DEBUG_HARTSLAG = False      # uitgebreide hartslag-diagnose (ir, ac_amp, fs, slag_ms); zet op True om af te stellen
DEBUG_OVERIG = True         # prints van de overige sensoren (en bpm en vinger)
DEBUG_IR_100HZ = False      # print ir en het gefilterde signaal bij elke sample (100 Hz, alleen tijdelijk gebruiken)
I2C_FREQ = 100000

# --- Instellingen hartslag ---
SAMPLE_RATE = 400           # samples per seconde van de sensor
SAMPLE_AVG = 4              # gemiddelde over 4 samples
FS = SAMPLE_RATE // SAMPLE_AVG   # 100 Hz: waar de beatdetectie voor bedoeld is
FINGER_AAN = 50000          # ir boven deze waarde = vinger erop
FINGER_UIT = 30000          # ir onder deze waarde = vinger eraf (hysterese)
SETTLE_S = 3                # eerste seconden na het erop leggen negeren
MIN_INTERVAL_MS = 300       # kortste tijd tussen twee slagen (200 bpm)
MAX_INTERVAL_MS = 1500      # langste tijd tussen twee slagen (40 bpm)
HR_MIN_SLAGEN = 4           # zoveel goede intervallen nodig voor een bpm
HR_VENSTER = 16             # gemiddelde over de laatste 16 intervallen (ca. 10 s)
HR_MAX_AFWIJKING = 0.30     # interval mag maximaal 30 % van de mediaan afwijken
HR_DEMPING = 0.3            # 1 = geen demping, lager = rustiger maar trager (0,3 lijkt op een horloge)

# --- Instellingen filters en kalibratie (pas deze aan) ---
WIELOMTREK_M = 2.1          # omtrek van het wiel in meter (meten!)
REED_MIN_MS = 50            # pulsen sneller dan dit zijn stuiteren
REED_TIMEOUT_MS = 4000      # geen puls binnen deze tijd = stilstand (ca. 1,9 km/u)

# Cadans (reedcontact op de trapas)
CADANS_PIN = 18             # kies een vrije pin (op de PCB aanpassen)
CADANS_MIN_MS = 150         # sneller dan dit is stuiteren (max 400 rpm)
CADANS_TIMEOUT_MS = 3000    # geen puls binnen deze tijd = niet trappen
MAGNETEN_TRAPAS = 1         # aantal magneten op de trapas

DONKER_ONDER = 40           # lux: onder deze waarde wordt het donker
DONKER_BOVEN = 80           # lux: boven deze waarde is het weer licht
REM_HOLD_MS = 30            # rem moet zo lang stabiel zijn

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
sensor.set_sample_rate(SAMPLE_RATE)
sensor.set_fifo_average(SAMPLE_AVG)
sensor.set_active_leds_amplitude(MAX30105_PULSE_AMP_MEDIUM)
hart = hr.Hartslag(fs=FS, finger_aan=FINGER_AAN, finger_uit=FINGER_UIT, settle_s=SETTLE_S,
                   min_interval_ms=MIN_INTERVAL_MS, max_interval_ms=MAX_INTERVAL_MS,
                   min_slagen=HR_MIN_SLAGEN, venster=HR_VENSTER, max_afwijking=HR_MAX_AFWIJKING,
                   demping=HR_DEMPING)

# --- Reed & Switch ---
reed = Pin(4, Pin.IN, Pin.PULL_UP)
micro = Pin(5, Pin.IN, Pin.PULL_UP)
trapas = Pin(CADANS_PIN, Pin.IN, Pin.PULL_UP)

# --- Filters ---
temp_filter = Gemiddelde(8)                 # 8 x 250 ms = 2 s
vocht_filter = Gemiddelde(8)
lux_filter = Gemiddelde(4)                  # 1 s
donker_filter = Hysterese(DONKER_ONDER, DONKER_BOVEN)
snelheid_filter = Gemiddelde(4)
wiel = PulsMeter(reed, REED_MIN_MS, REED_TIMEOUT_MS)
trap = PulsMeter(trapas, CADANS_MIN_MS, CADANS_TIMEOUT_MS)
cadans_filter = Gemiddelde(4)
rem = Debounce(micro, REM_HOLD_MS)

# --- Hoofdlus ---
print("Start meten...")
now = time.ticks_ms()
last_slow = now
last_hr_print = now
fs_t0 = now
fs_n0 = 0
fs_gemeten = 0
ir = 0
laatste_slag_nr = 0

while True:
    # 1. Hartslag: haal alle nieuwe samples op en verwerk ze in volgorde
    sensor.check()
    while sensor.available():
        sensor.pop_red_from_storage()           # red wordt niet gebruikt, wel legen
        ir = sensor.pop_ir_from_storage()
        hart.update(ir)

        if DEBUG_IR_100HZ:
            print(f">ir_100hz:{ir}")
            print(f">ac_signaal:{hr.IR_AC_Signal_Current}")
            if hart.beat:
                print(">slag_detectie:1")

        # elk gemeten interval loggen (ook de geweigerde) om te zien wat er misgaat
        if DEBUG_HARTSLAG and hart.slag_nr != laatste_slag_nr:
            laatste_slag_nr = hart.slag_nr
            print(f">slag_ms:{hart.last_ms}")

    now = time.ticks_ms()

    # 2. Gemeten samplefrequentie (moet ongeveer FS zijn, anders gaan er samples verloren)
    if time.ticks_diff(now, fs_t0) >= 2000:
        fs_gemeten = (hart.n - fs_n0) * 1000 / time.ticks_diff(now, fs_t0)
        fs_t0 = now
        fs_n0 = hart.n

    # 3. Overige sensoren, niet elke ronde
    if time.ticks_diff(now, last_slow) >= SLOW_INTERVAL_MS:
        last_slow = now

        temp_ruw, druk, vocht_ruw = bme.read_compensated_data()
        lux_ruw = lees_lux()

        temp = temp_filter.update(temp_ruw)
        vocht = vocht_filter.update(vocht_ruw)
        lux = lux_filter.update(lux_ruw)
        donker = donker_filter.update(lux)

        # Snelheid uit de reed: omwentelingen per minuut -> km/u
        snelheid = snelheid_filter.update(wiel.per_minuut() * WIELOMTREK_M * 0.06)

        # Cadans: pulsen per minuut gedeeld door het aantal magneten
        cadans = cadans_filter.update(trap.per_minuut() / MAGNETEN_TRAPAS)

        # Rem: 0 = ingedrukt (pull-up), dus omkeren naar 1 = remmen
        remt = 1 if rem.lees() == 0 else 0

        if DEBUG_OVERIG:
            print(f">bpm:{hart.bpm}")
            print(f">vinger:{1 if hart.finger else 0}")
            print(f">temp_ruw:{temp_ruw:.1f}")
            print(f">temp:{temp:.1f}")
            print(f">druk:{druk/100:.1f}")
            print(f">vocht_ruw:{vocht_ruw:.1f}")
            print(f">vocht:{vocht:.1f}")
            print(f">lux_ruw:{lux_ruw:.0f}")
            print(f">lux:{lux:.0f}")
            print(f">donker:{1 if donker else 0}")
            print(f">snelheid:{snelheid:.1f}")
            print(f">pulsen:{wiel.teller}")
            print(f">cadans:{cadans:.0f}")
            print(f">pulsen_trap:{trap.teller}")
            print(f">rem:{remt}")

    # 4. Hartslag-diagnose
    if DEBUG_HARTSLAG and time.ticks_diff(now, last_hr_print) >= HR_PRINT_MS:
        last_hr_print = now
        print(f">ir:{ir}")
        print(f">vinger:{1 if hart.finger else 0}")
        print(f">bpm:{hart.bpm}")
        print(f">ac_amp:{hr.ac_amp()}")     # moet tussen AMP_MIN en AMP_MAX in heart_rate.py liggen
        print(f">fs:{fs_gemeten:.0f}")      # ongeveer 100; lager = samples verloren
        print(f">geweigerd:{hart.geweigerd}")  # aantal geweigerde intervallen

    time.sleep_ms(5)