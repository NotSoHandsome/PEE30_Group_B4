# cloud.py
# ThingsBoard MQTT connection for ESP32 MicroPython

import json
import time
import network
import machine
import ubinascii

from umqtt.simple import MQTTClient
import Wifi_secrets as secrets


# ThingsBoard topics
TOPIC_TELEMETRY = b"v1/devices/me/telemetry"
TOPIC_ATTRIBUTES = b"v1/devices/me/attributes"
TOPIC_RPC_REQUEST = b"v1/devices/me/rpc/request/+"
TOPIC_RPC_RESPONSE = "v1/devices/me/rpc/response/"

# Connection state
_client = None
_wlan = network.WLAN(network.STA_IF)
_rpc_handler = None

_last_attempt = 0
_last_ping = 0
RECONNECT_INTERVAL = 30     # s rust tussen twee pogingen (gerekend vanaf het EINDE van een poging)
WIFI_RECONNECT_TIMEOUT = 5  # s wachten op wifi bij een herverbindpoging (blokkeert de hoofdlus!)
PUBLISH_TIMEOUT_S = 5       # voorkomt dat een qos=1 publish eeuwig op een ack wacht
PING_INTERVAL_MS = 30000    # keepalive is 60 s; umqtt.simple pingt niet zelf


# ---------------- WIFI ----------------

def wifi_connect(timeout=15):

    global _wlan

    _wlan.active(True)

    if _wlan.isconnected():
        return True

    print("Connecting to WiFi...")

    try:
        _wlan.connect(
            secrets.WIFI_SSID,
            secrets.WIFI_PASSWORD
        )
    except OSError:
        pass

    start = time.time()

    while not _wlan.isconnected():

        if time.time() - start > timeout:
            print("WiFi connection failed")
            return False

        time.sleep(0.5)

    print("WiFi connected:", _wlan.ifconfig()[0])

    return True


def wifi_connected():

    return _wlan.active() and _wlan.isconnected()


# ---------------- RPC ----------------

def _on_message(topic, msg):

    global _rpc_handler

    topic = topic.decode()

    print("MQTT received:", topic, msg)

    if "/rpc/request/" not in topic:
        return

    request_id = topic.split("/")[-1]

    try:
        data = json.loads(msg)

        method = data.get("method")
        params = data.get("params")

        reply = {"ok": True}

        if _rpc_handler:

            result = _rpc_handler(method, params)

            if result is not None:
                reply = result

    except Exception as e:

        print("RPC error:", e)
        reply = {"ok": False, "error": str(e)}

    response_topic = (
        TOPIC_RPC_RESPONSE + request_id
    ).encode()

    try:
        _client.sock.settimeout(PUBLISH_TIMEOUT_S)
        _client.publish(
            response_topic,
            json.dumps(reply),
            qos=1
        )
    except OSError:
        print("RPC response failed")


# ---------------- MQTT ----------------

def connect(rpc_handler=None, wifi_timeout=15):

    global _client, _rpc_handler, _last_ping

    _rpc_handler = rpc_handler

    if not wifi_connect(wifi_timeout):
        return False

    client_id = (
        "esp32-" +
        ubinascii.hexlify(machine.unique_id()).decode()
    )

    try:

        _client = MQTTClient(
            client_id,
            secrets.TB_SERVER,
            port=secrets.TB_PORT,
            user=secrets.TB_TOKEN,
            password="",
            keepalive=60
        )

        _client.set_callback(_on_message)

        _client.connect()

        _last_ping = time.ticks_ms()

        _client.subscribe(TOPIC_RPC_REQUEST)

        print("Connected to ThingsBoard")

        return True

    except OSError as e:

        print("MQTT connection failed:", e)

        _client = None

        return False


def is_connected():

    return _client is not None and wifi_connected()


# ---------------- TELEMETRY ----------------

def send_telemetry(data):

    return _publish(TOPIC_TELEMETRY, data)


def send_attributes(data):

    return _publish(TOPIC_ATTRIBUTES, data)


def _publish(topic, data):

    global _client

    if not is_connected():
        return False

    try:

        payload = json.dumps(data)

        # check_msg() zet de socket terug op 'blocking zonder time-out',
        # dus de time-out moet voor elke publish opnieuw gezet worden
        _client.sock.settimeout(PUBLISH_TIMEOUT_S)

        _client.publish(
            topic,
            payload,
            qos=1
        )

        return True

    except OSError as e:

        print("MQTT publish failed:", e)

        disconnect()

        return False


# ---------------- RECEIVE RPC ----------------

def check():

    global _client, _last_ping

    if not is_connected():
        return False

    try:

        _client.check_msg()

        # Stil op de lijn (bijvoorbeeld tussen twee metingen in een buffer-ronde):
        # af en toe pingen, anders verbreekt de broker de verbinding na 60 s
        now = time.ticks_ms()

        if time.ticks_diff(now, _last_ping) >= PING_INTERVAL_MS:

            _client.sock.settimeout(PUBLISH_TIMEOUT_S)
            _client.ping()
            _last_ping = now

        return True

    except OSError as e:

        print("MQTT connection lost:", e)

        disconnect()

        return False


# ---------------- RECONNECT ----------------

def reconnect():

    global _last_attempt

    if is_connected():
        return True

    now = time.time()

    if now - _last_attempt < RECONNECT_INTERVAL:
        return False

    print("Attempting MQTT reconnection...")

    ok = connect(_rpc_handler, WIFI_RECONNECT_TIMEOUT)

    # Pas NA de poging noteren: een mislukte poging blokkeert seconden,
    # anders start de volgende poging meteen weer en staat de hoofdlus vast.
    _last_attempt = time.time()

    return ok


# ---------------- DISCONNECT ----------------

def disconnect():

    global _client

    if _client:

        try:
            _client.disconnect()
        except OSError:
            pass

    _client = None