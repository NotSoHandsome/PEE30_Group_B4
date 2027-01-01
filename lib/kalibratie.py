# kalibratie.py
# De opdrachten van de servicemonteur via USB (proces 1.5). Opslag: instelling.py (D2).
#
# Opdrachten (elke opdracht is een tekstregel, afgesloten met Enter):
#   HELP                      lijst met opdrachten
#   GET                       toon de huidige waardes op een regel
#   LIJST                     toon elke waarde met bereik en uitleg
#   SET naam=waarde ...       nieuwe waardes instellen (alles of niets), antwoord OK of FOUT
#   RESET                     alle waardes terug naar de standaardwaardes
#   MEET                      eenmalig de ruwe en gekalibreerde sensorwaardes
#   LIVE 1 / LIVE 0           elke seconde MEET sturen (aan of uit)
#
# Antwoorden beginnen met OK, FOUT, KAL of RUW, zodat ze te herkennen zijn tussen
# de Teleplot-regels (die beginnen met >).

import sys
from instelling import SCHEMA


class UsbOpdrachten:
    """Leest opdrachten van de servicemonteur via USB (seriele poort) en beantwoordt ze.
    Roep lees() aan in de hoofdlus en geef elke regel aan verwerk()."""

    def __init__(self, kal, meet_tekst=None, uitvoer=print, na_wijziging=None):
        self.kal = kal
        self.meet_tekst = meet_tekst        # functie die een RUW-regel teruggeeft
        self.uitvoer = uitvoer
        self.na_wijziging = na_wijziging    # past nieuwe waardes toe op wat al draait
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

    def _gewijzigd(self):
        if self.na_wijziging:
            self.na_wijziging()
        self.uitvoer("OK")
        self.uitvoer("KAL " + self.kal.als_tekst())

    def verwerk(self, regel):
        delen = regel.strip().split()
        if not delen:
            return
        opdracht = delen[0].upper()

        if opdracht == "HELP":
            self.uitvoer("OK opdrachten: HELP, GET, LIJST, SET naam=waarde ..., RESET, MEET, LIVE 1|0")
            self.uitvoer("OK namen: " + ", ".join(SCHEMA))

        elif opdracht == "GET":
            self.uitvoer("KAL " + self.kal.als_tekst())

        elif opdracht == "LIJST":
            for r in self.kal.lijst():
                self.uitvoer("KAL " + r)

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
                self._gewijzigd()
            else:
                self.uitvoer("FOUT " + melding)

        elif opdracht == "RESET":
            oud = self.kal.w
            self.kal.standaard()
            try:
                self.kal.bewaar()
            except OSError:
                self.kal.w = oud
                self.uitvoer("FOUT opslaan mislukt")
                return
            self._gewijzigd()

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