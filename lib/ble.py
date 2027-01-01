# ble.py
# ESP32 BLE peripheral (zoals de Nordic UART service):
#   TX (notify)  = telemetrie en antwoorden naar de telefoon
#   RX (write)   = commando's van de telefoon, JSON: {"method": "...", "params": ...}
#
# Wijzigingen t.o.v. de eerste versie:
# - event 21 is in MicroPython _IRQ_MTU_EXCHANGED en geen "subscribe": MicroPython
#   meldt een subscribe van de telefoon niet, dus "klaar" betekent nu: verbonden
# - RX-buffer vergroot (standaard maar 20 bytes, commando's werden afgekapt)
# - berichten worden in stukjes verstuurd die passen in de MTU van de telefoon
#   en eindigen op een nieuwe regel ("\n"), zodat de app ze kan samenvoegen
# - commando's worden niet meer in de BLE-callback uitgevoerd maar in een wachtrij
#   gezet; de hoofdlus voert ze uit via check()

import bluetooth
import json
import time

from micropython import const


# BLE events
_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)
_IRQ_MTU_EXCHANGED = const(21)


# UUID definitions
SERVICE_UUID = bluetooth.UUID(
    "12345678-1234-5678-1234-56789abcdef0"
)

RX_UUID = bluetooth.UUID(
    "12345678-1234-5678-1234-56789abcdef1"
)

TX_UUID = bluetooth.UUID(
    "12345678-1234-5678-1234-56789abcdef2"
)


# GATT service
BLE_SERVICE = (
    SERVICE_UUID,
    (
        (
            RX_UUID,
            bluetooth.FLAG_WRITE |
            bluetooth.FLAG_WRITE_NO_RESPONSE
        ),

        (
            TX_UUID,
            bluetooth.FLAG_NOTIFY
        ),
    )
)


DEVICE_NAME = "ESP32_BLE"

DEFAULT_MTU = 23            # tot de telefoon een grotere MTU afspreekt
READY_DELAY_MS = 1500       # tijd na verbinden voor de app om te abonneren
RX_BUFFER_SIZE = 256        # grootste commando in bytes
RX_QUEUE_MAX = 8            # max aantal wachtende commando's
NOTIFY_RETRIES = 5          # pogingen per stukje als de zender vol zit


# State
_ble = bluetooth.BLE()

_connections = set()
_connect_ms = {}            # verbinding -> tijdstip van verbinden
_mtu = {}                   # verbinding -> afgesproken MTU

_rx_handle = None
_tx_handle = None

_rx_queue = []
_command_handler = None
_resync = False             # vorige verzending is halverwege mislukt


# ---------------- INITIALIZATION ----------------

def init(command_handler=None):

    global _rx_handle, _tx_handle
    global _command_handler

    _command_handler = command_handler

    # Request a larger BLE MTU where supported.
    try:
        _ble.config(mtu=185)
    except Exception:
        pass

    _ble.active(True)

    _ble.irq(_irq_handler)

    handles = _ble.gatts_register_services(
        (BLE_SERVICE,)
    )

    _rx_handle, _tx_handle = handles[0]

    # Standaard past er maar 20 bytes in een geschreven waarde
    _ble.gatts_set_buffer(_rx_handle, RX_BUFFER_SIZE)

    advertise()

    print("BLE initialized")


# ---------------- ADVERTISING ----------------

def advertise():

    name = DEVICE_NAME.encode()

    payload = bytearray()

    # General discoverable flags
    payload.extend(bytes((2, 0x01, 0x06)))

    # Complete device name
    payload.extend(bytes((len(name) + 1, 0x09)))

    payload.extend(name)

    _ble.gap_advertise(
        100000,
        adv_data=payload
    )

    print("Advertising:", DEVICE_NAME)


# ---------------- CONNECTION STATUS ----------------

def is_connected():

    return len(_connections) > 0


def _ready_connections():

    now = time.ticks_ms()

    ready = []

    for connection in _connections:

        since = _connect_ms.get(connection, now)

        if time.ticks_diff(now, since) >= READY_DELAY_MS:
            ready.append(connection)

    return ready


def is_ready():

    # MicroPython meldt niet of de telefoon genotificeerd wil worden
    # (geen subscribe-event). Verbonden + even wachten is het beste wat kan.
    return len(_ready_connections()) > 0


def mtu():

    # Kleinste MTU van alle verbindingen (voor diagnose)
    if not _mtu:
        return DEFAULT_MTU

    return min(_mtu.values())


# ---------------- SEND TELEMETRY ----------------

def _notify(connection, part):

    for _ in range(NOTIFY_RETRIES):

        try:
            _ble.gatts_notify(connection, _tx_handle, part)
            return True

        except OSError:
            time.sleep_ms(10)       # zender vol: even wachten

    return False


def send_telemetry(data):

    global _resync

    connections = _ready_connections()

    if not connections:
        return False

    try:
        payload = json.dumps(data).encode() + b"\n"
    except Exception as e:
        print("BLE send error:", e)
        return False

    # Na een halve verzending eerst de regel afsluiten, anders plakt
    # de app het rommelstuk vast aan dit bericht
    if _resync:
        payload = b"\n" + payload

    for connection in connections:

        size = _mtu.get(connection, DEFAULT_MTU) - 3

        for i in range(0, len(payload), size):

            if not _notify(connection, payload[i:i + size]):

                print("BLE notification failed")
                _resync = True

                return False

    _resync = False

    return True


# ---------------- RECEIVE COMMANDS ----------------

def _handle_command(raw):

    method = None

    try:

        command = json.loads(raw.decode())

        method = command.get("method")
        params = command.get("params")

        print("BLE command:", method, params)

        result = None

        if _command_handler:
            result = _command_handler(method, params)

        if result is None:
            result = {"ok": True}

        return method, result

    except Exception as e:

        print("BLE command error:", e)

        return method, {
            "ok": False,
            "error": str(e)
        }


def check():
    """Aanroepen in de hoofdlus. Voert ontvangen commando's uit en stuurt
    het antwoord terug als {"method": ..., "result": ...}."""

    while _rx_queue:

        raw = _rx_queue.pop(0)

        method, result = _handle_command(raw)

        send_telemetry({
            "method": method,
            "result": result
        })


# ---------------- BLE EVENT HANDLER ----------------
# Alleen administratie, geen zwaar werk: dit kan tussen twee willekeurige
# regels van de hoofdlus uitgevoerd worden.

def _irq_handler(event, data):

    if event == _IRQ_CENTRAL_CONNECT:

        connection, address_type, address = data

        _connections.add(connection)
        _connect_ms[connection] = time.ticks_ms()
        _mtu[connection] = DEFAULT_MTU

        print("BLE phone connected")

    elif event == _IRQ_CENTRAL_DISCONNECT:

        connection, address_type, address = data

        _connections.discard(connection)
        _connect_ms.pop(connection, None)
        _mtu.pop(connection, None)

        print("BLE phone disconnected")

        if not is_connected():
            advertise()

    elif event == _IRQ_MTU_EXCHANGED:

        connection, new_mtu = data

        _mtu[connection] = new_mtu

        print("BLE MTU:", new_mtu)

    elif event == _IRQ_GATTS_WRITE:

        connection, value_handle = data

        if value_handle == _rx_handle:

            received = bytes(_ble.gatts_read(_rx_handle))

            if len(_rx_queue) < RX_QUEUE_MAX:
                _rx_queue.append(received)
            else:
                print("BLE command queue full: command dropped")


# ---------------- DISCONNECT ----------------

def disconnect():

    for connection in tuple(_connections):

        try:
            _ble.gap_disconnect(connection)
        except OSError:
            pass

    _connections.clear()
    _connect_ms.clear()
    _mtu.clear()