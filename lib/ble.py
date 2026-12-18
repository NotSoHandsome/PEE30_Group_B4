
# ble.py
# ESP32 BLE peripheral for Little Relay

import bluetooth
import struct
import json

from micropython import const


# BLE events
_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)
_IRQ_GATTS_SUBSCRIBE = const(21)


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


# State
_ble = bluetooth.BLE()

_connections = set()
_subscribed = set()

_rx_handle = None
_tx_handle = None

_command_handler = None

DEVICE_NAME = "ESP32_BLE"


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

    advertise()

    print("BLE initialized")


# ---------------- ADVERTISING ----------------

def advertise():

    name = DEVICE_NAME.encode()

    payload = bytearray()

    # General discoverable flags
    payload.extend(struct.pack("BB", 2, 0x01))
    payload.extend(struct.pack("B", 0x06))

    # Complete device name
    payload.extend(
        struct.pack("BB", len(name) + 1, 0x09)
    )

    payload.extend(name)

    _ble.gap_advertise(
        100000,
        adv_data=payload
    )

    print("Advertising:", DEVICE_NAME)


# ---------------- CONNECTION STATUS ----------------

def is_connected():

    return len(_connections) > 0


def is_ready():

    return len(_subscribed) > 0


# ---------------- SEND TELEMETRY ----------------

def send_telemetry(data):

    if not is_ready():
        return False

    try:

        payload = json.dumps(data).encode()

        # The phone must negotiate a sufficiently large
        # BLE MTU for larger JSON messages.
        if len(payload) > 182:
            print("BLE payload too large:", len(payload))
            return False

        for connection in tuple(_subscribed):

            try:
                _ble.gatts_notify(
                    connection,
                    _tx_handle,
                    payload
                )

            except OSError as e:

                print("BLE notification failed:", e)
                return False

        return True

    except Exception as e:

        print("BLE send error:", e)

        return False


# ---------------- RECEIVE COMMANDS ----------------

def _receive_command(data):

    try:

        command = json.loads(data)

        method = command.get("method")
        params = command.get("params")

        print("BLE command:", method, params)

        if _command_handler:

            result = _command_handler(
                method,
                params
            )

            return result

        return {"ok": True}

    except Exception as e:

        print("BLE command error:", e)

        return {
            "ok": False,
            "error": str(e)
        }


# ---------------- BLE EVENT HANDLER ----------------

def _irq_handler(event, data):

    if event == _IRQ_CENTRAL_CONNECT:

        connection, address_type, address = data

        _connections.add(connection)

        print("BLE phone connected")

    elif event == _IRQ_CENTRAL_DISCONNECT:

        connection, address_type, address = data

        _connections.discard(connection)
        _subscribed.discard(connection)

        print("BLE phone disconnected")

        if not is_connected():
            advertise()

    elif event == _IRQ_GATTS_SUBSCRIBE:

        connection, value_handle, notify = data

        if value_handle == _tx_handle:

            if notify:
                _subscribed.add(connection)
                print("BLE notifications enabled")

            else:
                _subscribed.discard(connection)
                print("BLE notifications disabled")

    elif event == _IRQ_GATTS_WRITE:

        connection, value_handle = data

        if value_handle == _rx_handle:

            received = _ble.gatts_read(_rx_handle)

            result = _receive_command(received)

            print("Command result:", result)


# ---------------- DISCONNECT ----------------

def disconnect():

    for connection in tuple(_connections):

        try:
            _ble.gap_disconnect(connection)
        except OSError:
            pass

    _connections.clear()
    _subscribed.clear()
