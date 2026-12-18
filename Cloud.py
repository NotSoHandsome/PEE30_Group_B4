
# cloud.py
# ThingsBoard MQTT connection for ESP32 MicroPython

import json
import time
import network
import machine
import ubinascii

from umqtt.simple import MQTTClient
import secrets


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
RECONNECT_INTERVAL = 10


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
        _client.publish(
            response_topic,
            json.dumps(reply),
            qos=1
        )
    except OSError:
        print("RPC response failed")


# ---------------- MQTT ----------------

def connect(rpc_handler=None):

    global _client, _rpc_handler

    _rpc_handler = rpc_handler

    if not wifi_connect():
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

    global _client

    if not is_connected():
        return False

    try:

        _client.check_msg()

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

    _last_attempt = now

    print("Attempting MQTT reconnection...")

    return connect(_rpc_handler)


# ---------------- DISCONNECT ----------------

def disconnect():

    global _client

    if _client:

        try:
            _client.disconnect()
        except OSError:
            pass

    _client = None
