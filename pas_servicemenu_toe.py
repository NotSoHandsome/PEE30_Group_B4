# Eenmalig uitvoeren in de map van de repository:  python pas_servicemenu_toe.py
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


WAARDEN = '''def waarden():
    """Actuele waardes voor het servicemenu."""
    return {
        "temp": temp, "vocht": vocht, "druk": None if druk is None else druk / 100,
        "lux": lux, "donker": donker, "rem": remt,
        "snelheid": snelheid, "wiel_pulsen": wiel.teller, "wiel_ms": wiel.periode,
        "cadans": cadans, "trap_pulsen": trap.teller, "trap_ms": trap.periode,
        "vinger": hart.finger, "ir": ir, "bpm": hart.bpm, "spo2": spo2.spo2,
        "bme_ok": bme is not None, "lux_ok": lux_klaar, "max_ok": sensor is not None,
        "wifi": COMM and Cloud.wifi_connected(), "mqtt": COMM and Cloud.is_connected(),
        "ble": COMM and BLE_AAN and ble.is_ready(), "buffer": buffer.count() if COMM else 0,
    }


'''
tekst, n = re.subn(r"(?s)def meet_tekst\(\):.*?(?=def pas_toe\(\):)", lambda m: WAARDEN, tekst)
if n != 1:
    raise SystemExit("Niets aangepast. meet_tekst() niet gevonden.")

tekst, n = re.subn(r"(?s)    # 3b\. LIVE-uitvoer.*?(?=    # 3c\. )",
                   lambda m: "    # 3b. Servicemenu: lopende test en time-out\n    usb.tik()\n\n", tekst)
if n != 1:
    raise SystemExit("Niets aangepast. Blok 3b niet gevonden.")

vervang("usb = UsbOpdrachten(kal, meet_tekst, na_wijziging=pas_toe)",
        "usb = UsbOpdrachten(kal, waarden, wiel, na_wijziging=pas_toe)")
vervang("typ HELP voor de opdrachten van de servicemonteur", "druk op Enter voor het servicemenu")
vervang("if DEBUG_IR_100HZ:", "if DEBUG_IR_100HZ and not usb.service:")
vervang("if DEBUG_HARTSLAG and hart.slag_nr", "if DEBUG_HARTSLAG and not usb.service and hart.slag_nr")
vervang('if DEBUG_OVERIG:\n            print(f">bpm', 'if DEBUG_OVERIG and not usb.service:\n            print(f">bpm')
vervang("if COMM and (CLOUD_AAN or BLE_AAN):", "if COMM and (CLOUD_AAN or BLE_AAN) and not usb.service:")
vervang("if DEBUG_HARTSLAG and time.ticks_diff", "if DEBUG_HARTSLAG and not usb.service and time.ticks_diff")
vervang('print("Communicatie blokkeerde %d ms, hartslag',
        'if DEBUG_HARTSLAG: print("Communicatie blokkeerde %d ms, hartslag')
vervang('print("Communicatie blokkeerde %d ms, tijd',
        'if DEBUG_HARTSLAG: print("Communicatie blokkeerde %d ms, tijd')

with open("Main.py", "w", encoding="utf-8", newline="") as f:
    f.write(tekst.replace("\n", eind))
print("Main.py aangepast. Controleer met: git diff Main.py")
