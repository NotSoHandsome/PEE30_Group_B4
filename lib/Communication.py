import time
import lib.ble as ble
import cloud
import lib.buffer as buffer

# Voor communicatie prioriteit: BLE > wifi > buffer. Als BLE of wifi beschikbaar is, wordt de
# data direct verzonden. Als dat niet lukt, wordt de data in een buffer opgeslagen voor later.
# Met flush() wordt die buffer later alsnog verstuurd, met de juiste tijd van de meting.

# MicroPython op de ESP32 telt vanaf 1-1-2000, gewone Python vanaf 1-1-1970.
_EPOCH_OFFSET = 946684800 if time.gmtime(0)[0] == 2000 else 0
_MIN_JAAR = 2024              # eerder dan dit jaar betekent: klok niet gesynchroniseerd


def tijd_gesynchroniseerd():
    return time.gmtime()[0] >= _MIN_JAAR


def nu_epoch_s():
    """Seconden sinds 1970 (UTC), of 0 als de klok niet gesynchroniseerd is."""
    if not tijd_gesynchroniseerd():
        return 0
    return int(time.time()) + _EPOCH_OFFSET


def sync_tijd():
    """Zet de klok via NTP. Werkt alleen met WiFi en internet."""
    try:
        import ntptime
        ntptime.settime()
        return tijd_gesynchroniseerd()
    except Exception as e:
        print("Tijd synchroniseren mislukt:", e)
        return False


def send_data(data):

    # Priority 1: BLE
    if ble.is_ready():

        if ble.send_telemetry(data):
            return True

    # Priority 2: WiFi / MQTT
    if cloud.is_connected():

        if cloud.send_telemetry(data):
            return True

    # Priority 3: Offline buffer
    buffer.add(data, nu_epoch_s())

    return False


def _tijdstempel_ms(record):
    """Tijd van een gebufferde meting in milliseconden sinds 1970, of None als die onbekend is."""
    if record.get("t"):
        return int(record["t"]) * 1000
    nu = nu_epoch_s()
    if nu and record.get("b") == buffer.BOOT_ID:
        leeftijd = time.ticks_diff(time.ticks_ms(), record.get("ms", 0))
        return nu * 1000 - leeftijd
    return None


def flush(maximaal=1):
    """Stuurt het oudste deel van de buffer alsnog door zodra er verbinding is.
    Geeft het aantal verstuurde records terug. Hou maximaal klein (1 of 2):
    elke verzending kan even blokkeren."""
    verstuurd = 0
    while verstuurd < maximaal:
        if not (ble.is_ready() or cloud.is_connected()):
            break
        record = buffer.peek()
        if record is None:
            break
        ts = _tijdstempel_ms(record)
        bericht = {"ts": ts, "values": record["data"]} if ts else record["data"]
        ok = False
        if ble.is_ready():
            ok = ble.send_telemetry(bericht)
        if not ok and cloud.is_connected():
            ok = cloud.send_telemetry(bericht)
        if not ok:
            break
        buffer.remove_first()
        verstuurd += 1
    return verstuurd