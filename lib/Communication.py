import lib.ble as ble
import cloud
import lib.buffer as buffer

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
    buffer.add(data)

    return False
# Voor communicatie prioriteit: BLE > wifi > buffer. Als BLE of wifi beschikbaar is, wordt de data direct verzonden. Als dat niet lukt, wordt de data in een buffer opgeslagen voor later.
