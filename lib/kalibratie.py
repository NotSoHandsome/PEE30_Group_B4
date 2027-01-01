# kalibratie.py
# Servicemenu voor de monteur via USB (proces 1.5). Opslag: instelling.py (D2).
# Druk op Enter voor het menu. In het menu (servicestand) staan de meetregels en de
# communicatie stil, tot je 'start' typt of SERVICE_TIMEOUT_MS niets doet.

import sys
import time
from instelling import SCHEMA

SERVICE_TIMEOUT_MS = 300000     # na 5 minuten zonder invoer weer gewoon meten
TEST_INTERVAL_MS = 1000

GROEPEN = (
    ("Wiel en snelheid", ("wielomtrek", "reed_min_ms", "reed_timeout_ms")),
    ("Trapas en cadans", ("magneten", "cadans_min_ms", "cadans_timeout_ms")),
    ("Rem", ("rem_hold_ms",)),
    ("Licht", ("lichtschaal", "donker_onder", "donker_boven")),
    ("Klimaat", ("temp_offset", "vocht_offset", "druk_offset")),
    ("Hartslag", ("ir_drempel", "slag_min_ms", "slag_max_ms")),
)

HULP = """
=== SERVICEMENU ===
Bekijken
  status              werken de sensoren en de verbinding?
  meet                alle meetwaardes een keer
  lijst               alle instellingen (* = aangepast)
Testen (elke seconde, 'stop' om te stoppen)
  test wiel | trapas | rem | licht | klimaat | hart
IJken
  kal_start           begin wielkalibratie, rijd daarna een bekende afstand
  kal_stop METERS     bereken de wielomtrek
  ijk temp|vocht|druk|licht WAARDE    waarde van je referentiemeter
Instellen (wordt meteen opgeslagen)
  zet NAAM WAARDE     bijvoorbeeld: zet magneten 2
  herstel NAAM|alles  terug naar standaard
Klaar
  start               menu sluiten, gewoon verder meten"""


def _f(x, fmt="%.1f"):
    return "-" if x is None else fmt % x


def _ok(x):
    return "OK" if x else "FOUT"


def _regel(soort, w):
    if soort == "wiel":
        return "wiel     pulsen=%d  tijd=%d ms  snelheid=%.1f km/h" % (w["wiel_pulsen"], w["wiel_ms"], w["snelheid"])
    if soort == "trapas":
        return "trapas   pulsen=%d  tijd=%d ms  cadans=%.0f rpm" % (w["trap_pulsen"], w["trap_ms"], w["cadans"])
    if soort == "rem":
        return "rem      " + ("INGEDRUKT" if w["rem"] else "los")
    if soort == "licht":
        return "licht    %s lux  (%s)" % (_f(w["lux"], "%.0f"), "donker" if w["donker"] else "licht")
    if soort == "klimaat":
        return "klimaat  %s C   %s %%RV   %s hPa" % (_f(w["temp"]), _f(w["vocht"]), _f(w["druk"]))
    return "hart     vinger=%s  ir=%d  bpm=%s  spo2=%s" % (
        "ja" if w["vinger"] else "nee", w["ir"], w["bpm"] or "-", w["spo2"] or "-")


TESTS = ("wiel", "trapas", "rem", "licht", "klimaat", "hart")


class UsbOpdrachten:
    """Roep lees() aan in de hoofdlus, geef elke regel aan verwerk() en roep tik() aan.
    meting = functie die een dict met de actuele waardes teruggeeft."""

    def __init__(self, kal, meting, wiel, uitvoer=print, na_wijziging=None):
        self.kal = kal
        self.meting = meting
        self.wiel = wiel
        self.uitvoer = uitvoer
        self.na_wijziging = na_wijziging
        self.service = False
        self._test = None
        self._kal_begin = None
        self._buf = ""
        self._laatste_invoer = self._laatste_test = time.ticks_ms()
        self._poll = None
        try:
            import select
            self._poll = select.poll()
            self._poll.register(sys.stdin, select.POLLIN)
        except Exception:
            self._poll = None

    def lees(self):
        """Geeft de complete regels (blokkeert nooit) en toont wat je typt."""
        regels = []
        if self._poll is None:
            return regels
        for _ in range(64):
            if not self._poll.poll(0):
                break
            c = sys.stdin.read(1)
            if not c:
                break
            if c == "\r" or (c == "\n" and self._buf):
                sys.stdout.write("\r\n")
                regels.append(self._buf)
                self._buf = ""
            elif c in ("\x08", "\x7f"):
                if self._buf:
                    self._buf = self._buf[:-1]
                    sys.stdout.write("\x08 \x08")
            elif c >= " " and len(self._buf) < 120:
                self._buf += c
                sys.stdout.write(c)
        return regels

    def tik(self):
        nu = time.ticks_ms()
        if self.service and time.ticks_diff(nu, self._laatste_invoer) >= SERVICE_TIMEOUT_MS:
            self._sluit()
        if self._test and time.ticks_diff(nu, self._laatste_test) >= TEST_INTERVAL_MS:
            self._laatste_test = nu
            self.uitvoer(_regel(self._test, self.meting()))

    def _sluit(self):
        self.service = False
        self._test = None
        self.uitvoer("Servicestand uit, er wordt weer gewoon gemeten en verzonden.")

    def _zet(self, paren):
        ok, melding = self.kal.zet_meerdere(paren)
        if not ok:
            self.uitvoer("FOUT: " + melding)
            return
        if self.na_wijziging:
            self.na_wijziging()
        for naam, _ in paren:
            self.uitvoer("OK, opgeslagen: %s = %s" % (naam, self.kal.w[naam]))

    def verwerk(self, regel):
        self._laatste_invoer = time.ticks_ms()
        eerste = not self.service
        self.service = True
        delen = regel.strip().lower().split()
        if not delen:
            self._test = None
            self.uitvoer(HULP)
            return
        if eerste and delen[0] != "start":
            self.uitvoer("Servicestand aan: meetregels en verzenden staan stil.")
        cmd, rest = delen[0], delen[1:]

        if cmd in ("hulp", "help", "?"):
            self.uitvoer(HULP)
        elif cmd == "status":
            w = self.meting()
            self.uitvoer("BME280 (klimaat)   " + _ok(w["bme_ok"]))
            self.uitvoer("BH1750 (licht)     " + _ok(w["lux_ok"]))
            self.uitvoer("MAX30102 (hart)    " + _ok(w["max_ok"]))
            self.uitvoer("wifi / ThingsBoard %s / %s" % (_ok(w["wifi"]), _ok(w["mqtt"])))
            self.uitvoer("telefoon (BLE)     " + ("verbonden" if w["ble"] else "niet verbonden"))
            self.uitvoer("bewaarde metingen  %d" % w["buffer"])
            self.uitvoer("Wiel, trapas en rem controleer je met 'test'.")
        elif cmd == "meet":
            w = self.meting()
            for soort in TESTS:
                self.uitvoer(_regel(soort, w))
        elif cmd == "lijst":
            for titel, namen in GROEPEN:
                self.uitvoer("\n" + titel)
                for n in namen:
                    std, lo, hi, oms = SCHEMA[n]
                    ster = "*" if self.kal.w[n] != std else " "
                    self.uitvoer(" %s %-18s %-8s (%s..%s) %s" % (ster, n, self.kal.w[n], lo, hi, oms))
        elif cmd == "test" and len(rest) == 1 and rest[0] in TESTS:
            self._test = rest[0]
            self.uitvoer("Test %s gestart, typ 'stop' om te stoppen." % self._test)
        elif cmd in ("stop", "stil"):
            self._test = None
            self.uitvoer("Gestopt. Typ 'start' om het menu te sluiten.")
        elif cmd == "start":
            self._sluit()
        elif cmd == "zet" and len(rest) == 2:
            self._zet([(rest[0], rest[1])])
        elif cmd == "herstel" and len(rest) == 1:
            if rest[0] == "alles":
                self._zet([(n, v[0]) for n, v in SCHEMA.items()])
            elif rest[0] in SCHEMA:
                self._zet([(rest[0], SCHEMA[rest[0]][0])])
            else:
                self.uitvoer("FOUT: onbekende naam " + rest[0])
        elif cmd == "kal_start":
            self._kal_begin = self.wiel.teller
            self.uitvoer("Rijd of rol nu een bekende afstand (liefst 10 m of meer).")
            self.uitvoer("Typ daarna: kal_stop METERS")
        elif cmd == "kal_stop" and len(rest) == 1:
            self._kal_stop(rest[0])
        elif cmd == "ijk" and len(rest) == 2:
            self._ijk(rest[0], rest[1])
        else:
            self.uitvoer("Onbekend of onvolledig commando, typ 'hulp'.")

    def _kal_stop(self, tekst):
        if self._kal_begin is None:
            self.uitvoer("FOUT: typ eerst kal_start")
            return
        pulsen = self.wiel.teller - self._kal_begin
        if pulsen <= 0:
            self.uitvoer("FOUT: geen pulsen geteld, controleer met 'test wiel'")
            return
        try:
            meters = float(tekst.replace(",", "."))
        except ValueError:
            self.uitvoer("FOUT: afstand is geen getal")
            return
        self.uitvoer("%d omwentelingen geteld" % pulsen)
        self._zet([("wielomtrek", "%.3f" % (meters / pulsen))])

    def _ijk(self, soort, tekst):
        namen = {"temp": "temp_offset", "vocht": "vocht_offset", "druk": "druk_offset", "licht": "lichtschaal"}
        if soort not in namen:
            self.uitvoer("FOUT: kies temp, vocht, druk of licht")
            return
        try:
            echt = float(tekst.replace(",", "."))
        except ValueError:
            self.uitvoer("FOUT: waarde is geen getal")
            return
        naam = namen[soort]
        gemeten = self.meting()["lux" if soort == "licht" else soort]
        if gemeten is None or (soort == "licht" and gemeten <= 0):
            self.uitvoer("FOUT: geen bruikbare meting, controleer met 'status'")
            return
        if soort == "licht":
            nieuw = echt * self.kal.w[naam] / gemeten
        else:
            nieuw = echt - (gemeten - self.kal.w[naam])
        self._zet([(naam, "%.3f" % nieuw)])
