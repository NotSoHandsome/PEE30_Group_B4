# buffer.py
# Offline telemetriebuffer in flash.
#
# Eerder las en herschreef elke add(), peek() en remove_first() het hele bestand, wat bij
# 500 records veel tijd en geheugen kostte. Nu wordt er alleen achteraan toegevoegd en
# onthouden we waar het oudste niet-verstuurde record begint (POS_FILE). Daardoor kosten
# add(), peek() en remove_first() steeds even weinig tijd, ook met een volle buffer.
#
# Elk record bevat:
#   t     tijd in seconden sinds 1970 (UTC) als de klok gesynchroniseerd was, anders 0
#   ms    time.ticks_ms() op het moment van opslaan
#   b     nummer van deze opstart (de ticks zijn alleen binnen een opstart te vergelijken)
#   data  de meting zelf

import json
import time
import os

BUFFER_FILE = "telemetry.jsonl"
POS_FILE = "telemetry.pos"
TEMP_FILE = "telemetry.tmp"

MAX_RECORDS = 500
OPRUIMEN_TOT = 450            # bij te veel records: de nieuwste zoveel bewaren

BOOT_ID = (time.ticks_us() ^ (int(time.time()) & 0xFFFF)) & 0x7FFFFFFF

_pos = 0                      # bytepositie van het oudste niet-verstuurde record
_count = None                 # aantal niet-verstuurde records (None = nog niet geteld)


# ---------------- INTERN ----------------

def _bestandsgrootte():
    try:
        return os.stat(BUFFER_FILE)[6]
    except OSError:
        return 0


def _lees_pos():
    try:
        with open(POS_FILE, "r") as f:
            return int(f.read().strip() or 0)
    except (OSError, ValueError):
        return 0


def _schrijf_pos():
    try:
        with open(POS_FILE, "w") as f:
            f.write(str(_pos))
    except OSError as e:
        print("Buffer pos error:", e)


def _init():
    """Telt eenmalig hoeveel records er nog niet verstuurd zijn."""
    global _pos, _count
    if _count is not None:
        return
    grootte = _bestandsgrootte()
    _pos = _lees_pos()
    if _pos > grootte:
        _pos = 0
    n = 0
    try:
        with open(BUFFER_FILE, "rb") as f:
            f.seek(_pos)
            for _ in f:
                n += 1
    except OSError:
        n = 0
    _count = n


def _opruimen():
    """Bewaart de nieuwste OPRUIMEN_TOT records en gooit de oudste weg."""
    global _pos, _count
    overslaan = _count - OPRUIMEN_TOT
    try:
        with open(BUFFER_FILE, "rb") as src, open(TEMP_FILE, "wb") as dst:
            src.seek(_pos)
            i = 0
            for regel in src:
                if i >= overslaan:
                    dst.write(regel)
                i += 1
        try:
            os.remove(BUFFER_FILE)
        except OSError:
            pass
        os.rename(TEMP_FILE, BUFFER_FILE)
        _pos = 0
        _count = OPRUIMEN_TOT
        _schrijf_pos()
        print("Buffer vol: oudste records weggegooid")
    except OSError as e:
        print("Buffer opruimen mislukt:", e)


# ---------------- ADD DATA ----------------

def add(data, t=0):
    """Voegt een meting toe. t = huidige tijd in seconden sinds 1970 als de klok
    klopt, anders 0."""
    global _count
    _init()
    record = {"t": t, "ms": time.ticks_ms(), "b": BOOT_ID, "data": data}
    try:
        with open(BUFFER_FILE, "ab") as f:
            f.write((json.dumps(record) + "\n").encode())
    except OSError as e:
        print("Buffer write error:", e)
        return False
    _count += 1
    if _count > MAX_RECORDS:
        _opruimen()
    return True


# ---------------- READ DATA ----------------

def peek():
    """Geeft het oudste niet-verstuurde record (of None). Kapotte regels worden overgeslagen."""
    global _pos, _count
    _init()
    while _count > 0:
        try:
            with open(BUFFER_FILE, "rb") as f:
                f.seek(_pos)
                regel = f.readline()
        except OSError:
            return None
        if not regel:
            _count = 0
            return None
        try:
            return json.loads(regel)
        except ValueError:
            print("Skipping corrupted buffer entry")
            _pos += len(regel)
            _count -= 1
            _schrijf_pos()
    return None


# ---------------- REMOVE DATA ----------------

def remove_first():
    global _pos, _count
    _init()
    if _count <= 0:
        return False
    try:
        with open(BUFFER_FILE, "rb") as f:
            f.seek(_pos)
            regel = f.readline()
    except OSError:
        return False
    if not regel:
        _count = 0
        return False
    _pos += len(regel)
    _count -= 1
    if _count == 0:
        clear()                      # alles verstuurd: bestand leegmaken
    else:
        _schrijf_pos()
    return True


# ---------------- BUFFER INFORMATION ----------------

def count():
    _init()
    return _count


def is_empty():
    return count() == 0


def clear():
    global _pos, _count
    try:
        with open(BUFFER_FILE, "wb"):
            pass
        _pos = 0
        _count = 0
        _schrijf_pos()
        return True
    except OSError as e:
        print("Buffer clear error:", e)
        return False


# ---------------- DEBUG ----------------

def print_status():
    print("Buffered measurements:", count())