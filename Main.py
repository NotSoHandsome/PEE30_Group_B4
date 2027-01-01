'''
mpremote connect auto cp lib/filters.py :lib/filters.py
mpremote connect auto cp lib/heart_rate.py :lib/heart_rate.py
mpremote connect auto cp lib/kalibratie.py :lib/kalibratie.py
mpremote connect auto cp lib/Communication.py :lib/Communication.py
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

'''
Eenmalig: MQTT-bibliotheek op de ESP32 zetten (de ESP32 moet dan op wifi zitten)
mpremote connect auto mip install umqtt.simple
'''

from machine import Pin, I2C
import time
import bme280_float as bme280
from max30102 import MAX30102, MAX30105_PULSE_AMP_MEDIUM
import heart_rate as hr
from filters import Gemiddelde, Hysterese, Debounce, PulsMeter
from kalibratie import Kalibratie, UsbOpdrachten

# Communicatie: wifi/ThingsBoard, BLE en de offline buffer (lib/Communication.py).
# Prioriteit: wifi > BLE > buffer. Let op: platte importnamen, zie Communication.py.
try:
    import Cloud
    import ble
    import buffer
    import Communication
    COMM = True
except ImportError as e:
    print("Communicatie niet beschikbaar, alleen meten:", e)
    COMM = False

# --- Instellingen ---
SLOW_INTERVAL_MS = 250      # BME280, BH1750, snelheid, cadans en rem
SENSOR_HERSTEL_MS = 5000    # na een I2C-fout zo vaak opnieuw proberen
LIVE_INTERVAL_MS = 1000     # LIVE-uitvoer voor de servicemonteur
CLOUD_AAN = True            # wifi/MQTT (ThingsBoard) gebruiken
BLE_AAN = True              # BLE gebruiken (de telefoon-app stuurt het door naar MQTT)
VERSTUUR_INTERVAL_MS = 2000   # zo vaak een meting versturen als er wifi of BLE is (ook met RPC setInterval)
BUFFER_INTERVAL_MS = 15000  # zonder verbinding: zo vaak een meting in het buffer (15 s: een rit van 2 uur past in de 500)
COMM_ONDERHOUD_MS = 1000    # zo vaak de verbinding onderhouden, commando's afhandelen en de buffer leegsturen
FLUSH_PER_RONDE = 1         # zoveel gebufferde metingen per keer alsnog versturen via BLE
FLUSH_PER_RONDE_WIFI = 5    # idem via wifi (alleen als er geen vinger op de hartslagsensor ligt)
RIT_MIN_KMH = 0.5           # boven deze snelheid telt de tijd mee voor rideTime
VERSTUUR_MAX_S = 30         # grootste interval dat de RPC setInterval toestaat
BLOKKADE_MS = 320           # blokkeert een actie langer, dan zijn er hartslag-samples verloren (FIFO = 32 samples)
LANGE_BLOKKADE_MS = 2000    # langer dan dit: de hartslag helemaal opnieuw beginnen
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

# --- Instellingen filters ---
# De kalibratiewaardes (wielomtrek, aantal magneten, offsets en lichtschaal) staan niet meer
# hier maar in het bestand /kalibratie.json (D2). De servicemonteur past ze aan via USB,
# zie lib/kalibratie.py. De standaardwaardes staan ook daar.
REED_MIN_MS = 50            # pulsen sneller dan dit zijn stuiteren
REED_TIMEOUT_MS = 4000      # geen puls binnen deze tijd = stilstand (ca. 1,9 km/u)

# Cadans (reedcontact op de trapas)
CADANS_PIN = 18             # kies een vrije pin (op de PCB aanpassen)
CADANS_MIN_MS = 150         # sneller dan dit is stuiteren (max 400 rpm)
CADANS_TIMEOUT_MS = 3000    # geen puls binnen deze tijd = niet trappen

DONKER_ONDER = 40           # lux: onder deze waarde wordt het donker
DONKER_BOVEN = 80           # lux: boven deze waarde is het weer licht
REM_HOLD_MS = 30            # rem moet zo lang stabiel zijn

# --- Kalibratie (D2) en USB-opdrachten van de servicemonteur ---
kal = Kalibratie()
print("Kalibratie:", kal.laad())
print("KAL " + kal.als_tekst())



def rpc_handler(method, params):
    """Opdrachten van ThingsBoard (RPC) en van de telefoon (BLE). Draait in de hoofdlus
    (vanuit Cloud.check() en ble.check()). Geeft een dict terug als antwoord."""
    global verstuur_interval_ms
    if method == "getStatus":
        return {
            "ok": True,
            "kanaal": Communication.active_channel(),
            "wifi": Cloud.wifi_connected(),
            "mqtt": Cloud.is_connected(),
            "ble": ble.is_ready(),
            "buffer": buffer.count(),
            "tijd_ok": Communication.tijd_gesynchroniseerd(),
            "interval_s": verstuur_interval_ms // 1000,
            "fs": round(fs_gemeten),
            "uptime_s": time.ticks_ms() // 1000,
            "sensoren": {"bme": bme is not None, "lux": lux_klaar, "max": sensor is not None},
        }
    if method == "setInterval":
        try:
            sec = int(params)
        except (ValueError, TypeError):
            return {"ok": False, "error": "geen geheel getal"}
        if not (1 <= sec <= VERSTUUR_MAX_S):
            return {"ok": False, "error": "interval moet 1..%d s zijn" % VERSTUUR_MAX_S}
        verstuur_interval_ms = sec * 1000
        return {"ok": True, "interval_s": sec}
    return {"ok": False, "error": "onbekende methode: " + str(method)}


def na_verbinden():
    """Eenmalig na elke (her)verbinding met ThingsBoard."""
    if not Communication.tijd_gesynchroniseerd():
        Communication.sync_tijd()
    Cloud.send_attributes({
        "wielomtrek_m": kal.wielomtrek,
        "magneten_trapas": kal.magneten,
        "sample_rate_hz": FS,
    })


def start_communicatie():
    """BLE aanzetten en verbinden met ThingsBoard. Dit kan tot 15 s duren, daarom
    gebeurt het voordat de sensoren starten."""
    global BLE_AAN, CLOUD_AAN, was_wifi_ok
    if not COMM:
        BLE_AAN = CLOUD_AAN = False
        return
    if BLE_AAN:
        try:
            ble.init(rpc_handler)
        except Exception as e:
            print("BLE starten mislukt:", e)
            BLE_AAN = False
    if CLOUD_AAN:
        try:
            if Cloud.connect(rpc_handler):
                na_verbinden()
                was_wifi_ok = True
        except Exception as e:
            print("Verbinden met ThingsBoard mislukt:", e)


verstuur_interval_ms = VERSTUUR_INTERVAL_MS
fs_gemeten = 0                  # wordt in de hoofdlus bijgewerkt (voor getStatus)
was_wifi_ok = False
start_communicatie()

# --- I2C ---
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=I2C_FREQ)

# --- Sensoren met foutafhandeling ---
# Een sensor die niet antwoordt geeft een ongeldige waarde (None). Het programma blijft
# draaien en probeert de sensor elke SENSOR_HERSTEL_MS opnieuw te starten (SPEC-1.6).
bme = None
bme_fout = 0
bme_poging = time.ticks_ms()        # tijdstip van de laatste start-poging
lux_klaar = False
lux_fout = 0
lux_poging = time.ticks_ms()
sensor = None
max_fout = 0


def start_bme():
    global bme, bme_fout, bme_poging
    bme_poging = time.ticks_ms()
    try:
        bme = bme280.BME280(mode=bme280.BME280_OSAMPLE_1, i2c=i2c, address=0x76)
        return True
    except (OSError, ValueError):
        bme = None
        bme_fout += 1
        return False


def lees_bme():
    """Geeft (temperatuur, druk, vochtigheid) of None bij een fout."""
    global bme, bme_fout
    if bme is None:
        if time.ticks_diff(time.ticks_ms(), bme_poging) < SENSOR_HERSTEL_MS:
            return None                # pas over een tijdje opnieuw proberen
        if not start_bme():
            return None
    try:
        return bme.read_compensated_data()
    except (OSError, ValueError):
        bme = None                     # opnieuw starten bij de volgende poging
        bme_fout += 1
        return None


def start_lux():
    global lux_klaar, lux_fout, lux_poging
    lux_poging = time.ticks_ms()
    try:
        i2c.writeto(0x23, b'\x01')
        i2c.writeto(0x23, b'\x10')
        lux_klaar = True
        return True
    except OSError:
        lux_klaar = False
        lux_fout += 1
        return False


def lees_lux():
    """Geeft de lichtsterkte in lux of None bij een fout."""
    global lux_klaar, lux_fout
    if not lux_klaar:
        if time.ticks_diff(time.ticks_ms(), lux_poging) < SENSOR_HERSTEL_MS:
            return None
        if not start_lux():
            return None
    try:
        data = i2c.readfrom(0x23, 2)
        return ((data[0] << 8) | data[1]) / 1.2
    except OSError:
        lux_klaar = False
        lux_fout += 1
        return None


def start_max():
    global sensor, max_fout
    try:
        s = MAX30102(i2c=i2c)
        s.setup_sensor()
        s.set_sample_rate(SAMPLE_RATE)
        s.set_fifo_average(SAMPLE_AVG)
        s.set_active_leds_amplitude(MAX30105_PULSE_AMP_MEDIUM)
        sensor = s
        return True
    except (OSError, ValueError):
        sensor = None
        max_fout += 1
        return False


start_bme()
start_lux()
start_max()
if bme is None:
    print("FOUT BME280 niet gevonden, ga door zonder")
if not lux_klaar:
    print("FOUT BH1750 niet gevonden, ga door zonder")
if sensor is None:
    print("FOUT MAX30102 niet gevonden, ga door zonder")

spo2 = hr.Spo2(fs=FS)       # SpO2-schatting (rood en infrarood), zie heart_rate.py
hart = hr.Hartslag(fs=FS, finger_aan=FINGER_AAN, finger_uit=FINGER_UIT, settle_s=SETTLE_S,
                   min_interval_ms=MIN_INTERVAL_MS, max_interval_ms=MAX_INTERVAL_MS,
                   min_slagen=HR_MIN_SLAGEN, venster=HR_VENSTER, max_afwijking=HR_MAX_AFWIJKING,
                   demping=HR_DEMPING)

# --- Reed & Switch ---
reed = Pin(4, Pin.IN, Pin.PULL_UP)
micro = Pin(5, Pin.IN, Pin.PULL_UP)         # remschakelaar (digitaal: remmen ja of nee)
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

# --- Waardes voor de uitvoer (None = ongeldig of nog niet gemeten) ---
temp_ruw = vocht_ruw = lux_ruw = druk = None
temp = vocht = lux = None
donker = False
snelheid = 0.0
cadans = 0.0
remt = 0
rit_ms = 0                  # tijd dat de fiets rijdt (snelheid boven RIT_MIN_KMH), voor rideTime


def fm(x, fmt):
    return "-" if x is None else (fmt % x)


def meet_tekst():
    """Eenmalige uitvoer voor de servicemonteur (opdracht MEET en LIVE)."""
    return ("RUW temp_ruw=%s temp=%s vocht_ruw=%s vocht=%s lux_ruw=%s lux=%s "
            "wielpuls_ms=%d trappuls_ms=%d snelheid=%.1f cadans=%.0f rem=%d") % (
        fm(temp_ruw, "%.2f"), fm(temp, "%.2f"), fm(vocht_ruw, "%.1f"), fm(vocht, "%.1f"),
        fm(lux_ruw, "%.0f"), fm(lux, "%.0f"),
        wiel.periode, trap.periode, snelheid, cadans, remt)


usb = UsbOpdrachten(kal, meet_tekst)


def bouw_meting():
    """De meting die naar ThingsBoard gaat, met de keys van het dashboard:
    speed, cadence, distance, rideTime, heartrate, temperature, humidity.
    Extra keys: lux, donker, rem, vinger, spo2. Ongeldige waardes worden weggelaten.
    Niet aanwezig: vo2max en windSpeed (daar is geen sensor of berekening voor)."""
    m = {}
    if temp is not None:
        m["temperature"] = round(temp, 1)
    if vocht is not None:
        m["humidity"] = round(vocht, 1)
    if lux is not None:
        m["lux"] = int(lux + 0.5)
        m["donker"] = 1 if donker else 0
    m["speed"] = round(snelheid, 1)                                  # km/h
    m["cadence"] = int(cadans + 0.5)                                 # rpm
    m["distance"] = round(wiel.teller * kal.wielomtrek / 1000, 2)    # km sinds het opstarten
    m["rideTime"] = round(rit_ms / 60000, 1)                         # minuten rijden sinds het opstarten
    m["rem"] = remt
    m["vinger"] = 1 if hart.finger else 0
    if hart.bpm:
        m["heartrate"] = hart.bpm                                    # bpm
    if spo2.spo2:
        m["spo2"] = spo2.spo2
    return m


def na_blokkade(t0):
    """Versturen of verbinden kan blokkeren. De sensor bewaart maar 32 samples (ca. 320 ms).
    Duurt het langer, dan zijn er samples verloren: de tijd loopt dan door zonder die samples,
    zodat de slagintervallen kloppen. Bij een zeer lange blokkade begint de hartslag opnieuw."""
    d = time.ticks_diff(time.ticks_ms(), t0)
    if d > LANGE_BLOKKADE_MS:
        hart.herstart()
        spo2.update(0, 0, False)
        print("Communicatie blokkeerde %d ms, hartslag opnieuw gestart" % d)
    elif d > BLOKKADE_MS:
        hart.gat(d - BLOKKADE_MS)
        print("Communicatie blokkeerde %d ms, tijd bijgewerkt" % d)
    return d

# --- Hoofdlus ---
print("Start meten... (typ HELP voor de opdrachten van de servicemonteur)")
now = time.ticks_ms()
last_slow = now
last_hr_print = now
last_live = now
last_herstel = now
last_send = now
last_comm = now
fs_t0 = now
fs_n0 = 0
ir = 0
red = 0
laatste_slag_nr = 0

while True:
    # 0. Opdrachten van de servicemonteur
    for regel in usb.lees():
        usb.verwerk(regel)

    # 1. Hartslag: haal alle nieuwe samples op en verwerk ze in volgorde
    if sensor is not None:
        try:
            sensor.check()
            while sensor.available():
                red = sensor.pop_red_from_storage()
                ir = sensor.pop_ir_from_storage()
                hart.update(ir)
                # SpO2 loopt mee zodra de vinger er goed op ligt; een nieuwe waarde komt er alleen
                # bij een stabiele hartslag, en bij een korte uitval blijft de laatste waarde staan
                spo2.update(red, ir, hart.klaar, hart.bpm > 0)

                if DEBUG_IR_100HZ:
                    print(f">ir_100hz:{ir}")
                    print(f">ac_signaal:{hr.IR_AC_Signal_Current}")
                    if hart.beat:
                        print(">slag_detectie:1")

                # elk gemeten interval loggen (ook de geweigerde) om te zien wat er misgaat
                if DEBUG_HARTSLAG and hart.slag_nr != laatste_slag_nr:
                    laatste_slag_nr = hart.slag_nr
                    print(f">slag_ms:{hart.last_ms}")
        except OSError:
            # de MAX30102 antwoordt niet meer: hartslag en SpO2 zijn ongeldig
            sensor = None
            max_fout += 1
            hart.herstart()
            spo2.update(0, 0, False)

    now = time.ticks_ms()

    # 2. Gemeten samplefrequentie (moet ongeveer FS zijn, anders gaan er samples verloren)
    if time.ticks_diff(now, fs_t0) >= 2000:
        fs_gemeten = (hart.n - fs_n0) * 1000 / time.ticks_diff(now, fs_t0)
        fs_t0 = now
        fs_n0 = hart.n

    # 2b. Sensoren die niet antwoordden af en toe opnieuw proberen
    if time.ticks_diff(now, last_herstel) >= SENSOR_HERSTEL_MS:
        last_herstel = now
        if sensor is None:
            start_max()

    # 3. Overige sensoren, niet elke ronde
    if time.ticks_diff(now, last_slow) >= SLOW_INTERVAL_MS:
        dt_slow = time.ticks_diff(now, last_slow)
        last_slow = now

        bme_data = lees_bme()
        if bme_data is not None:
            temp_ruw, druk, vocht_ruw = bme_data
            # filter eerst, dan de kalibratie (offset) erbij
            temp = temp_filter.update(temp_ruw) + kal.temp_offset
            vocht = vocht_filter.update(vocht_ruw) + kal.vocht_offset
            vocht = min(100.0, max(0.0, vocht))

        lux_waarde = lees_lux()
        if lux_waarde is not None:
            lux_ruw = lux_waarde
            lux = lux_filter.update(lux_ruw) * kal.lichtschaal
            donker = donker_filter.update(lux)

        # Snelheid uit de reed: omwentelingen per minuut -> km/u
        snelheid = snelheid_filter.update(wiel.per_minuut() * kal.wielomtrek * 0.06)

        # Rijtijd: telt alleen als de fiets echt rijdt
        if snelheid > RIT_MIN_KMH:
            rit_ms += dt_slow

        # Cadans: pulsen per minuut gedeeld door het aantal magneten
        cadans = cadans_filter.update(trap.per_minuut() / kal.magneten)

        # Rem: 0 = ingedrukt (pull-up), dus omkeren naar 1 = remmen
        remt = 1 if rem.lees() == 0 else 0

        if DEBUG_OVERIG:
            print(f">bpm:{hart.bpm}")
            print(f">spo2:{spo2.spo2}")
            print(f">vinger:{1 if hart.finger else 0}")
            if bme_data is not None:
                print(f">temp_ruw:{temp_ruw:.1f}")
                print(f">temp:{temp:.1f}")
                print(f">druk:{druk/100:.1f}")
                print(f">vocht_ruw:{vocht_ruw:.1f}")
                print(f">vocht:{vocht:.1f}")
            if lux_waarde is not None:
                print(f">lux_ruw:{lux_ruw:.0f}")
                print(f">lux:{lux:.0f}")
                print(f">donker:{1 if donker else 0}")
            print(f">snelheid:{snelheid:.1f}")
            print(f">pulsen:{wiel.teller}")
            print(f">cadans:{cadans:.0f}")
            print(f">pulsen_trap:{trap.teller}")
            print(f">rem:{remt}")
            print(f">fout_bme:{bme_fout}")
            print(f">fout_lux:{lux_fout}")
            print(f">fout_max:{max_fout}")

    # 3b. LIVE-uitvoer voor de servicemonteur
    if usb.live and time.ticks_diff(now, last_live) >= LIVE_INTERVAL_MS:
        last_live = now
        print(meet_tekst())

    # 3c. Communicatie: wifi > BLE > buffer (de volgorde staat in Communication.py)
    if COMM and (CLOUD_AAN or BLE_AAN):
        wifi_ok = CLOUD_AAN and Cloud.is_connected()
        online = wifi_ok or (BLE_AAN and ble.is_ready())

        # Meting versturen. Zonder verbinding gaat het naar het buffer, dan liever minder vaak.
        interval_ms = verstuur_interval_ms if online else BUFFER_INTERVAL_MS
        if time.ticks_diff(now, last_send) >= interval_ms:
            last_send = now
            t0 = time.ticks_ms()
            try:
                Communication.send_data(bouw_meting())
            except Exception as e:
                print("Versturen mislukt:", e)
            na_blokkade(t0)
            if DEBUG_OVERIG:
                print(f">buffer:{buffer.count()}")
                print(f">verbinding:{2 if Cloud.is_connected() else (1 if BLE_AAN and ble.is_ready() else 0)}")

        if time.ticks_diff(now, last_comm) >= COMM_ONDERHOUD_MS:
            last_comm = now
            t0 = time.ticks_ms()
            try:
                if CLOUD_AAN:
                    Cloud.check()                    # RPC-berichten en keepalive (ping)
                    if not Cloud.is_connected() and not hart.finger:
                        # opnieuw verbinden duurt tot 5 s: alleen als er geen hartslag gemeten wordt
                        Cloud.reconnect()
                    wifi_nu = Cloud.is_connected()
                    if wifi_nu and not was_wifi_ok:
                        na_verbinden()               # NTP en attributen, ook blokkerend
                    was_wifi_ok = wifi_nu
                if BLE_AAN:
                    ble.check()                      # commando's van de telefoon
                # Oude metingen terugsturen. BLE is snel; ThingsBoard kan blokkeren en
                # wacht dus tot de vinger eraf is.
                if buffer.count() > 0:
                    wifi_mag = CLOUD_AAN and not hart.finger
                    Communication.flush(
                        FLUSH_PER_RONDE_WIFI if (wifi_mag and Cloud.is_connected()) else FLUSH_PER_RONDE,
                        wifi=wifi_mag)
            except Exception as e:
                print("Communicatie onderhoud mislukt:", e)
            na_blokkade(t0)

    # 4. Hartslag-diagnose
    if DEBUG_HARTSLAG and time.ticks_diff(now, last_hr_print) >= HR_PRINT_MS:
        last_hr_print = now
        print(f">ir:{ir}")
        print(f">vinger:{1 if hart.finger else 0}")
        print(f">bpm:{hart.bpm}")
        print(f">ac_amp:{hr.ac_amp()}")     # moet tussen AMP_MIN en AMP_MAX in heart_rate.py liggen
        print(f">fs:{fs_gemeten:.0f}")      # ongeveer 100; lager = samples verloren
        print(f">geweigerd:{hart.geweigerd}")  # aantal geweigerde intervallen
        print(f">spo2:{spo2.spo2}")
        print(f">spo2_r:{spo2.r:.2f}")         # R-waarde: 110 - 25 x R = SpO2
        print(f">pi_ir:{spo2.pi_ir:.2f}")      # AC/DC van IR in %, moet boven 0,12 liggen
        print(f">pi_rood:{spo2.pi_rood:.2f}")  # AC/DC van rood in %, moet boven 0,04 liggen
        print(f">spo2_reden:{spo2.reden}")     # 0 goed, 1 geen vinger/inlopen, 2 IR zwak, 3 rood zwak, 4 R onmogelijk, 5 geen hartslag

    time.sleep_ms(5)