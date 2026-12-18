
# buffer.py
# Persistent offline telemetry buffer

import json
import time
import os


BUFFER_FILE = "telemetry.jsonl"
TEMP_FILE = "telemetry.tmp"

MAX_RECORDS = 500


# ---------------- INTERNAL HELPERS ----------------

def _read_all():

    records = []

    try:

        with open(BUFFER_FILE, "r") as file:

            for line in file:

                try:
                    records.append(json.loads(line))
                except ValueError:
                    print("Skipping corrupted buffer entry")

    except OSError:
        pass

    return records


def _write_all(records):

    try:

        with open(TEMP_FILE, "w") as file:

            for record in records:

                file.write(
                    json.dumps(record) + "\n"
                )

        try:
            os.remove(BUFFER_FILE)
        except OSError:
            pass

        os.rename(TEMP_FILE, BUFFER_FILE)

        return True

    except OSError as e:

        print("Buffer write error:", e)

        return False


# ---------------- ADD DATA ----------------

def add(data):

    records = _read_all()

    record = {
        "timestamp": time.time(),
        "data": data
    }

    records.append(record)

    # Keep newest measurements if buffer is full
    if len(records) > MAX_RECORDS:

        records = records[-MAX_RECORDS:]

        print("Buffer full: oldest record discarded")

    return _write_all(records)


# ---------------- READ DATA ----------------

def peek():

    records = _read_all()

    if not records:
        return None

    return records[0]


# ---------------- REMOVE DATA ----------------

def remove_first():

    records = _read_all()

    if not records:
        return False

    records.pop(0)

    return _write_all(records)


# ---------------- BUFFER INFORMATION ----------------

def count():

    return len(_read_all())


def is_empty():

    return count() == 0


def clear():

    try:

        with open(BUFFER_FILE, "w"):
            pass

        return True

    except OSError as e:

        print("Buffer clear error:", e)

        return False


# ---------------- DEBUG ----------------

def print_status():

    print("Buffered measurements:", count())
