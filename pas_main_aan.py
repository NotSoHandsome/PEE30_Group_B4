# Eenmalig uitvoeren op de pc, in de map van de repository:  python pas_main_aan.py
import re

with open("Main.py", encoding="utf-8", newline="") as f:
    ruw = f.read()
eind = "\r\n" if "\r\n" in ruw else "\n"
tekst = ruw.replace("\r\n", "\n")


def vervang(oud, nieuw):
    global tekst
    if tekst.count(oud) != 1:
        raise SystemExit("Niets aangepast. Niet precies 1x gevonden: " + oud)
    tekst = tekst.replace(oud, nieuw)


for naam in ("FINGER_AAN", "FINGER_UIT", "MIN_INTERVAL_MS", "MAX_INTERVAL_MS",
             "REED_MIN_MS", "REED_TIMEOUT_MS", "CADANS_MIN_MS", "CADANS_TIMEOUT_MS",
             "DONKER_ONDER", "DONKER_BOVEN", "REM_HOLD_MS"):
    tekst, n = re.subn(r"(?m)^%s *=.*\n" % naam, "", tekst)
    if n != 1:
        raise SystemExit("Niets aangepast. Constante niet gevonden: " + naam)

vervang("mpremote connect auto cp lib/kalibratie.py :lib/kalibratie.py\n",
        "mpremote connect auto cp lib/instelling.py :lib/instelling.py\n"
        "mpremote connect auto cp lib/kalibratie.py :lib/kalibratie.py\n")
vervang("from kalibratie import Kalibratie, UsbOpdrachten",
        "from instelling import Instellingen\nfrom kalibratie import UsbOpdrachten")
vervang("staan niet meer\n# hier maar in het bestand /kalibratie.json",
        "staan niet meer\n# hier maar in het bestand /instellingen.json")
vervang("zie lib/kalibratie.py. De standaardwaardes staan ook daar.",
        "zie lib/kalibratie.py. De standaardwaardes staan in lib/instelling.py.")
vervang("kal = Kalibratie()", "kal = Instellingen()")
vervang("finger_aan=FINGER_AAN, finger_uit=FINGER_UIT",
        "finger_aan=kal.ir_drempel, finger_uit=kal.ir_drempel * 3 // 5")
vervang("min_interval_ms=MIN_INTERVAL_MS, max_interval_ms=MAX_INTERVAL_MS",
        "min_interval_ms=kal.slag_min_ms, max_interval_ms=kal.slag_max_ms")
vervang("Hysterese(DONKER_ONDER, DONKER_BOVEN)", "Hysterese(kal.donker_onder, kal.donker_boven)")
vervang("PulsMeter(reed, REED_MIN_MS, REED_TIMEOUT_MS)",
        "PulsMeter(reed, kal.reed_min_ms, kal.reed_timeout_ms)")
vervang("PulsMeter(trapas, CADANS_MIN_MS, CADANS_TIMEOUT_MS)",
        "PulsMeter(trapas, kal.cadans_min_ms, kal.cadans_timeout_ms)")
vervang("Debounce(micro, REM_HOLD_MS)", "Debounce(micro, kal.rem_hold_ms)")
vervang("temp_ruw, druk, vocht_ruw = bme_data\n",
        "temp_ruw, druk, vocht_ruw = bme_data\n"
        "            druk += kal.druk_offset * 100      # hPa -> Pa\n")
vervang("usb = UsbOpdrachten(kal, meet_tekst)",
        '''def pas_toe():
    """Nieuwe waardes van de monteur meteen toepassen op wat al draait."""
    wiel.min_ms, wiel.timeout = kal.reed_min_ms, kal.reed_timeout_ms
    trap.min_ms, trap.timeout = kal.cadans_min_ms, kal.cadans_timeout_ms
    rem.hold = kal.rem_hold_ms
    donker_filter.onder, donker_filter.boven = kal.donker_onder, kal.donker_boven
    hart.finger_aan, hart.finger_uit = kal.ir_drempel, kal.ir_drempel * 3 // 5
    hart.min_ms, hart.max_ms = kal.slag_min_ms, kal.slag_max_ms


usb = UsbOpdrachten(kal, meet_tekst, na_wijziging=pas_toe)''')

with open("Main.py", "w", encoding="utf-8", newline="") as f:
    f.write(tekst.replace("\n", eind))
print("Main.py aangepast. Controleer met: git diff Main.py")
