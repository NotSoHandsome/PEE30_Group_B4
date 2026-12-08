''' 
mpremote connect auto cp lib/filters.py :lib/filters.py
mpremote connect auto cp Main.py :main.py
mpremote connect auto reset
'''

from machine import Pin, I2C
import time
import bme280_float as bme280
from max30102 import MAX30102, MAX30105_PULSE_AMP_MEDIUM
from heart_rate import checkForBeat, bereken_spo2
from filters import Gemiddelde, Hysterese, Debounce, PulsMeter

# --- Instellingen ---
PRINT_INTERVAL_MS = 250
I2C_FREQ = 100000

# --- Instellingen filters en kalibratie (pas deze aan) ---
WIELOMTREK_M = 2.1          # omtrek van het wiel in meter (meten!)
REED_MIN_MS = 50            # pulsen sneller dan dit zijn stuiteren
REED_TIMEOUT_MS = 2000      # geen puls binnen deze tijd = stilstand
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

# --- Filters ---
temp_filter = Gemiddelde(8)                 # 8 x 250 ms = 2 s
vocht_filter = Gemiddelde(8)
lux_filter = Gemiddelde(4)                  # 1 s
donker_filter = Hysterese(DONKER_ONDER, DONKER_BOVEN)
snelheid_filter = Gemiddelde(4)
wiel = PulsMeter(reed, REED_MIN_MS, REED_TIMEOUT_MS)
rem = Debounce(micro, REM_HOLD_MS)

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
                        # mediaan van de gevulde waarden: negeert uitschieters
                        # en klopt ook als de lijst nog niet vol is
                        gevuld = sorted([r for r in rates if r > 0])
                        bpm = gevuld[len(gevuld) // 2]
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

        temp_ruw, druk, vocht_ruw = bme.read_compensated_data()
        lux_ruw = lees_lux()

        # Filteren (de filters worden elke 250 ms bijgewerkt)
        temp = temp_filter.update(temp_ruw)
        vocht = vocht_filter.update(vocht_ruw)
        lux = lux_filter.update(lux_ruw)
        donker = donker_filter.update(lux)

        # Snelheid uit de reed: omwentelingen per minuut -> km/u
        snelheid = snelheid_filter.update(wiel.per_minuut() * WIELOMTREK_M * 0.06)

        # Rem: 0 = ingedrukt (pull-up), dus omkeren naar 1 = remmen
        remt = 1 if rem.lees() == 0 else 0

        # Ruwe en gefilterde waarde naast elkaar (voor het voor-en-na)
        print(f">temp_ruw:{temp_ruw:.1f}")
        print(f">temp:{temp:.1f}")
        print(f">druk:{druk/100:.1f}")
        print(f">vocht_ruw:{vocht_ruw:.1f}")
        print(f">vocht:{vocht:.1f}")
        print(f">lux_ruw:{lux_ruw:.0f}")
        print(f">lux:{lux:.0f}")
        print(f">donker:{1 if donker else 0}")
        print(f">ir:{ir}")
        print(f">vinger:{1 if finger_detected else 0}")
        print(f">bpm:{int(bpm) if bpm > 0 else 0}")
        print(f">spo2:{int(spo2) if spo2 > 0 else 0}")
        print(f">snelheid:{snelheid:.1f}")
        print(f">pulsen:{wiel.teller}")
        print(f">rem:{remt}")

    time.sleep_ms(5)