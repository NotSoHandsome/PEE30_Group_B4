# kalibratie.py
# Kalibratiewaardes (D2) en de opdrachten van de servicemonteur via USB (proces 1.5).
#
# Opdrachten (elke opdracht is een tekstregel, afgesloten met Enter):
#   HELP                      lijst met opdrachten
#   GET                       toon de huidige kalibratiewaardes
#   SET naam=waarde ...       nieuwe waardes instellen (alles of niets), antwoord OK of FOUT
#   RESET                     alle waardes terug naar de standaardwaardes
#   MEET                      eenmalig de ruwe en gekalibreerde sensorwaardes
#   LIVE 1 / LIVE 0           elke seconde MEET sturen (aan of uit)
#
# Antwoorden beginnen met OK, FOUT, KAL of RUW, zodat ze te herkennen zijn tussen
# de Teleplot-regels (die beginnen met >).

import sys
import json
import os

# naam, standaard, minimum, maximum, geheel getal
PARAMS = (
    ("wielomtrek", 2.1, 0.5, 3.0, False),      # meter
    ("magneten", 1, 1, 4, True),               # aantal magneten op de trapas
    ("temp_offset", 0.0, -5.0, 5.0, False),    # graden Celsius
    ("vocht_offset", 0.0, -10.0, 10.0, False), # % relatieve luchtvochtigheid
    ("lichtschaal", 1.0, 0.5, 2.0, False),     # factor
)


class Kalibratie:
    """De kalibratiewaardes, bewaard in een bestand in flash (D2)."""

    def __init__(self, pad="/kalibratie.json"):
        self.pad = pad
        self.standaard()

    def standaard(self):
        for naam, std, _, _, _ in PARAMS:
            setattr(self, naam, std)

    def _param(self, naam):
        for p in PARAMS:
            if p[0] == naam:
                return p
        return None

    def controleer(self, naam, tekst):
        """Geeft (True, waarde) als de tekst een geldige waarde is, anders (False, melding)."""
        p = self._param(naam)
        if p is None:
            return False, "onbekende waarde " + naam
        _, std, lo, hi, geheel = p
        try:
            x = float(str(tekst).replace(",", "."))
        except ValueError:
            return False, naam + " is geen getal"
        if x != x:                                  # NaN
            return False, naam + " is geen getal"
        if x < lo or x > hi:
            return False, "%s moet tussen %s en %s liggen" % (naam, lo, hi)
        if geheel:
            if x != int(x):
                return False, naam + " moet een geheel getal zijn"
            x = int(x)
        return True, x

    def laad(self):
        """Laadt D2. Geeft een tekst terug met wat er gebeurd is."""
        data = None
        gevonden = False
        for pad in (self.pad, self.pad + ".tmp"):    # .tmp: stroom viel uit tijdens het opslaan
            try:
                with open(pad) as f:
                    data = json.load(f)
                gevonden = True
                break
            except OSError:
                continue
            except ValueError:
                gevonden = True
                data = None
                break
        if not gevonden:
            self.standaard()
            return "geen bestand, standaardwaardes"
        if data is None:
            self.standaard()
            return "bestand beschadigd, standaardwaardes"
        self.standaard()
        fouten = 0
        for naam, _, _, _, _ in PARAMS:
            if naam in data:
                ok, w = self.controleer(naam, data[naam])
                if ok:
                    setattr(self, naam, w)
                else:
                    fouten += 1
        if fouten:
            return "geladen, %d ongeldige waarde(s) vervangen door de standaard" % fouten
        return "geladen"

    def bewaar(self):
        """Schrijft D2. Eerst naar een tijdelijk bestand, zodat een stroomstoring
        het oude bestand niet kapot maakt."""
        data = {}
        for naam, _, _, _, _ in PARAMS:
            data[naam] = getattr(self, naam)
        tmp = self.pad + ".tmp"
        with open(tmp, "w") as f:
            json.dump(data, f)
        try:
            os.remove(self.pad)
        except OSError:
            pass
        os.rename(tmp, self.pad)

    def zet_meerdere(self, paren):
        """paren = lijst van (naam, tekst). Alles of niets: is er iets ongeldig,
        dan verandert er niets. Geeft (True, "") of (False, melding)."""
        nieuw = []
        for naam, tekst in paren:
            ok, w = self.controleer(naam, tekst)
            if not ok:
                return False, w
            nieuw.append((naam, w))
        if not nieuw:
            return False, "geen waardes opgegeven"
        oud = [(naam, getattr(self, naam)) for naam, _ in nieuw]
        for naam, w in nieuw:
            setattr(self, naam, w)
        try:
            self.bewaar()
        except OSError:
            for naam, w in oud:                     # terugzetten als opslaan mislukt
                setattr(self, naam, w)
            return False, "opslaan mislukt"
        return True, ""

    def als_tekst(self):
        delen = []
        for naam, _, _, _, geheel in PARAMS:
            w = getattr(self, naam)
            delen.append("%s=%d" % (naam, w) if geheel else "%s=%.3f" % (naam, w))
        return " ".join(delen)


class UsbOpdrachten:
    """Leest opdrachten van de servicemonteur via USB (seriele poort) en beantwoordt ze.
    Roep lees() aan in de hoofdlus en geef elke regel aan verwerk()."""

    def __init__(self, kal, meet_tekst=None, uitvoer=print):
        self.kal = kal
        self.meet_tekst = meet_tekst        # functie die een RUW-regel teruggeeft
        self.uitvoer = uitvoer
        self.live = False
        self._buf = ""
        self._poll = None
        try:
            import select
            self._poll = select.poll()
            self._poll.register(sys.stdin, select.POLLIN)
        except Exception:
            self._poll = None               # geen invoer mogelijk, de rest blijft werken

    def lees(self):
        """Geeft de complete regels die binnengekomen zijn (blokkeert nooit)."""
        regels = []
        if self._poll is None:
            return regels
        for _ in range(64):                 # hooguit 64 tekens per ronde
            if not self._poll.poll(0):
                break
            c = sys.stdin.read(1)
            if not c:
                break
            if c == "\n" or c == "\r":
                if self._buf:
                    regels.append(self._buf)
                    self._buf = ""
            elif len(self._buf) < 120:
                self._buf += c
        return regels

    def verwerk(self, regel):
        delen = regel.strip().split()
        if not delen:
            return
        opdracht = delen[0].upper()

        if opdracht == "HELP":
            self.uitvoer("OK opdrachten: HELP, GET, SET naam=waarde ..., RESET, MEET, LIVE 1|0")
            self.uitvoer("OK namen: " + ", ".join([p[0] for p in PARAMS]))

        elif opdracht == "GET":
            self.uitvoer("KAL " + self.kal.als_tekst())

        elif opdracht == "SET":
            paren = []
            for d in delen[1:]:
                if "=" not in d:
                    self.uitvoer("FOUT gebruik: SET naam=waarde")
                    return
                naam, tekst = d.split("=", 1)
                paren.append((naam.strip().lower(), tekst.strip()))
            ok, melding = self.kal.zet_meerdere(paren)
            if ok:
                self.uitvoer("OK")
                self.uitvoer("KAL " + self.kal.als_tekst())
            else:
                self.uitvoer("FOUT " + melding)

        elif opdracht == "RESET":
            self.kal.standaard()
            try:
                self.kal.bewaar()
                self.uitvoer("OK")
                self.uitvoer("KAL " + self.kal.als_tekst())
            except OSError:
                self.uitvoer("FOUT opslaan mislukt")

        elif opdracht == "MEET":
            if self.meet_tekst:
                self.uitvoer(self.meet_tekst())
            else:
                self.uitvoer("FOUT geen meetwaardes beschikbaar")

        elif opdracht == "LIVE":
            if len(delen) == 2 and delen[1] in ("0", "1"):
                self.live = (delen[1] == "1")
                self.uitvoer("OK")
            else:
                self.uitvoer("FOUT gebruik: LIVE 1 of LIVE 0")

        else:
            self.uitvoer("FOUT onbekende opdracht, typ HELP")
