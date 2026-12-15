'''
mpremote connect auto cp lib/instelling.py :lib/instelling.py
mpremote connect auto cp lib/filters.py :lib/filters.py
mpremote connect auto cp Main.py :main.py
mpremote connect auto reset
'''

from machine import Pin, I2C
import sys
import select
import time
import bme280_float as bme280
from max30102 import MAX30102, MAX30105_PULSE_AMP_MEDIUM
from heart_rate import checkForBeat, bereken_spo2
from filters import Gemiddelde, Hysterese, Debounce, PulsMeter
from instelling import Instellingen

# --- Vaste hardware-instellingen (wijzigen = op de PCB aanpassen) ---
PRINT_INTERVAL_MS = 250
I2C_FREQ = 100000
CADANS_PIN = 18

# --- Kalibratiewaarden (instelbaar via seriële monitor) ---
cfg = Instellingen()

# --- I2C ---
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=I2C_FREQ)

# --- BME280 ---
bme = bme280.BME280(mode=bme280.BME280_OSAMPLE_1, i2c=i2c, address=0x76)

# --- BH1750 ---
i2c.writeto(0x23, b'\x01')
i2c.writeto(0x23, b'\x10')

def lees_lux():
    data = i2c.readfrom(0x23, 2)
    return ((data[0] << 8) | data[1]) / cfg["LUX_DELER"]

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
red_buf = []
ir_buf = []
spo2 = 0

# --- Pinnen ---
reed = Pin(4, Pin.IN, Pin.PULL_UP)
micro = Pin(5, Pin.IN, Pin.PULL_UP)
trapas = Pin(CADANS_PIN, Pin.IN, Pin.PULL_UP)

# --- Filters (eenmalig aangemaakt: tellers en IRQ's blijven behouden) ---
temp_filter = Gemiddelde(8)                 # 8 x 250 ms = 2 s
vocht_filter = Gemiddelde(8)
lux_filter = Gemiddelde(4)                  # 1 s
snelheid_filter = Gemiddelde(4)
cadans_filter = Gemiddelde(4)
donker_filter = Hysterese(cfg["DONKER_ONDER"], cfg["DONKER_BOVEN"])
wiel = PulsMeter(reed, cfg["REED_MIN_MS"], cfg["REED_TIMEOUT_MS"])
trap = PulsMeter(trapas, cfg["CADANS_MIN_MS"], cfg["CADANS_TIMEOUT_MS"])
rem = Debounce(micro, cfg["REM_HOLD_MS"])

def pas_instellingen_toe():
    """Schrijft de huidige instellingen naar de bestaande filters."""
    donker_filter.stel_in(cfg["DONKER_ONDER"], cfg["DONKER_BOVEN"])
    wiel.stel_in(cfg["REED_MIN_MS"], cfg["REED_TIMEOUT_MS"])
    trap.stel_in(cfg["CADANS_MIN_MS"], cfg["CADANS_TIMEOUT_MS"])
    rem.stel_in(cfg["REM_HOLD_MS"])
    # gemiddelden leegmaken: oude waarden horen bij de oude kalibratie
    for f in (temp_filter, vocht_filter, lux_filter, snelheid_filter, cadans_filter):
        f.reset()

# --- Seriële commando's voor de servicemonteur ---
HULP = """Commando's:
  lijst                  toon alle instellingen
  zet NAAM WAARDE        wijzig een instelling (nog niet opgeslagen)
  opslaan                bewaar de instellingen permanent
  herstel NAAM|alles     terug naar standaardwaarde
  kal_start              start wielkalibratie (nulpunt pulsenteller)
  kal_stop AFSTAND_M     bereken omtrek uit gereden afstand
  stil / start           meetwaarden uit/aan zetten tijdens het instellen
  hulp                   dit overzicht"""

try:
    poll = select.poll()
    poll.register(sys.stdin, select.POLLIN)
except Exception:
    poll = None
    print("WAARSCHUWING: seriële invoer niet beschikbaar op deze firmware")

invoer = ""
meten_aan = True
kal_begin = None

def lees_regel():
    """Niet-blokkerend: geeft een regel terug zodra Enter gedrukt is."""
    global invoer
    if poll is None:
        return None
    while poll.poll(0):
        ch = sys.stdin.read(1)
        if ch in ("\r", "\n"):
            if invoer:
                sys.stdout.write("\r\n")
                regel, invoer = invoer, ""
                return regel
        elif ch in ("\x08", "\x7f"):        # backspace
            if invoer:
                invoer = invoer[:-1]
                sys.stdout.write("\x08 \x08")
        else:
            invoer += ch
            sys.stdout.write(ch)            # echo, anders zie je niet wat je typt
    return None

def verwerk(regel):
    global meten_aan, kal_begin
    delen = regel.split()
    if not delen:
        return
    cmd = delen[0].lower()
    try:
        if cmd == "hulp":
            print(HULP)
        elif cmd == "lijst":
            print(cfg.lijst())
        elif cmd == "zet" and len(delen) == 3:
            waarde = cfg.zet(delen[1], delen[2])
            pas_instellingen_toe()
            print("OK: %s = %s (met 'opslaan' permanent maken)" % (delen[1].upper(), waarde))
        elif cmd == "opslaan":
            cfg.opslaan()
            print("OK: instellingen opgeslagen")
        elif cmd == "herstel" and len(delen) == 2:
            cfg.herstel(delen[1])
            pas_instellingen_toe()
            print("OK: hersteld (met 'opslaan' permanent maken)")
        elif cmd == "kal_start":
            kal_begin = wiel.teller
            print("OK: rol de fiets nu een bekende afstand, daarna: kal_stop <meters>")
        elif cmd == "kal_stop" and len(delen) == 2:
            if kal_begin is None:
                print("FOUT: eerst kal_start geven")
                return
            pulsen = wiel.teller - kal_begin
            if pulsen <= 0:
                print("FOUT: geen pulsen geteld")
                return
            try:
                afstand = float(delen[1])
            except ValueError:
                print("FOUT: afstand is geen getal")
                return
            omtrek = cfg.zet("WIELOMTREK_M", afstand / pulsen)
            kal_begin = None
            print("OK: %d pulsen, WIELOMTREK_M = %.3f (met 'opslaan' permanent maken)" % (pulsen, omtrek))
        elif cmd == "stil":
            meten_aan = False
            print("Meetwaarden gepauzeerd ('start' om te hervatten)")
        elif cmd == "start":
            meten_aan = True
            print("Meetwaarden hervat")
        else:
            print("Onbekend commando, typ 'hulp'")
    except ValueError as e:
        print("FOUT:", e)

# --- Hoofdlus ---
print("Start meten... (typ 'hulp' voor kalibratiecommando's)")
last_print = time.ticks_ms()
red = ir = 0

while True:
    regel = lees_regel()
    if regel:
        verwerk(regel)

    sensor.check()
    while sensor.available():
        red = sensor.pop_red_from_storage()
        ir = sensor.pop_ir_from_storage()

        if ir > cfg["IR_VINGER_DREMPEL"]:
            finger_detected = True

            # Hartslag
            if checkForBeat(ir):
                now = time.ticks_ms()
                if last_beat > 0:
                    delta = time.ticks_diff(now, last_beat)
                    if cfg["SLAG_MIN_MS"] < delta < cfg["SLAG_MAX_MS"]:
                        beats = 60000 / delta
                        rates[rate_spot] = int(beats)
                        rate_spot = (rate_spot + 1) % 8
                        # mediaan van de gevulde waarden: negeert uitschieters
                        gevuld = sorted([r for r in rates if r > 0])
                        bpm = gevuld[len(gevuld) // 2]
                last_beat = now

            # Buffers voor SpO2
            red_buf.append(red)
            ir_buf.append(ir)
            if len(red_buf) > 100:
                red_buf.pop(0)
                ir_buf.pop(0)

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
            last_beat = 0

    # Meten en printen
    if time.ticks_diff(time.ticks_ms(), last_print) >= PRINT_INTERVAL_MS:
        last_print = time.ticks_ms()

        temp_ruw, druk, vocht_ruw = bme.read_compensated_data()
        lux_ruw = lees_lux()

        # Kalibratiecorrecties toepassen, daarna filteren
        temp = temp_filter.update(temp_ruw + cfg["TEMP_OFFSET_C"])
        vocht = vocht_filter.update(vocht_ruw + cfg["VOCHT_OFFSET_PCT"])
        druk_hpa = druk / 100 + cfg["DRUK_OFFSET_HPA"]
        lux = lux_filter.update(lux_ruw)
        donker = donker_filter.update(lux)

        snelheid = snelheid_filter.update(wiel.per_minuut() * cfg["WIELOMTREK_M"] * 0.06)
        cadans = cadans_filter.update(trap.per_minuut() / cfg["MAGNETEN_TRAPAS"])
        remt = 1 if rem.lees() == 0 else 0

        if meten_aan:
            print(f">temp_ruw:{temp_ruw:.1f}")
            print(f">temp:{temp:.1f}")
            print(f">druk:{druk_hpa:.1f}")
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
            print(f">cadans:{cadans:.0f}")
            print(f">pulsen_trap:{trap.teller}")
            print(f">rem:{remt}")

    time.sleep_ms(5)