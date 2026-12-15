# instelling.py - kalibratiewaarden met controle, opslag in instellingen.json
import json
import os

BESTAND = "instellingen.json"

# naam: (standaard, min, max, omschrijving)
SCHEMA = {
    # Wiel / snelheid
    "WIELOMTREK_M":      (2.1,   0.5, 3.5,    "omtrek wiel [m]"),
    "REED_MIN_MS":       (50,    5,   500,    "pulsen sneller dan dit = stuiteren [ms]"),
    "REED_TIMEOUT_MS":   (4000,  500, 20000,  "geen puls binnen deze tijd = stilstand [ms]"),
    # Cadans
    "MAGNETEN_TRAPAS":   (1,     1,   12,     "aantal magneten op de trapas"),
    "CADANS_MIN_MS":     (150,   5,   1000,   "pulsen sneller dan dit = stuiteren [ms]"),
    "CADANS_TIMEOUT_MS": (3000,  500, 20000,  "geen puls binnen deze tijd = niet trappen [ms]"),
    # Rem
    "REM_HOLD_MS":       (30,    1,   500,    "rem moet zo lang stabiel zijn [ms]"),
    # Licht
    "DONKER_ONDER":      (40,    0,   10000,  "lux: onder deze waarde wordt het donker"),
    "DONKER_BOVEN":      (80,    0,   10000,  "lux: boven deze waarde is het weer licht"),
    "LUX_DELER":         (1.2,   0.1, 10,     "BH1750 omrekenfactor (datasheet: 1.2)"),
    # BME280 correcties (offset wordt OPGETELD bij de meting)
    "TEMP_OFFSET_C":     (0.0,  -10,  10,     "temperatuurcorrectie [graden C]"),
    "VOCHT_OFFSET_PCT":  (0.0,  -20,  20,     "vochtcorrectie [%RV]"),
    "DRUK_OFFSET_HPA":   (0.0,  -50,  50,     "drukcorrectie [hPa]"),
    # MAX30102
    "IR_VINGER_DREMPEL": (50000, 1000, 262000, "IR-waarde waarboven een vinger gedetecteerd wordt"),
    "SLAG_MIN_MS":       (400,   200, 1000,   "kortste geldige tijd tussen slagen [ms] (max bpm)"),
    "SLAG_MAX_MS":       (1500,  800, 3000,   "langste geldige tijd tussen slagen [ms] (min bpm)"),
}

# (kleinste, grootste): de eerste moet altijd kleiner zijn dan de tweede
PAREN = (
    ("DONKER_ONDER", "DONKER_BOVEN"),
    ("SLAG_MIN_MS", "SLAG_MAX_MS"),
)


def _naar_getal(naam, tekst):
    """Controleert naam, type en bereik. Geeft (NAAM, waarde) of gooit ValueError."""
    naam = str(naam).upper()
    if naam not in SCHEMA:
        raise ValueError("onbekende instelling: " + naam)
    standaard, lo, hi, _ = SCHEMA[naam]
    try:
        waarde = float(tekst)
    except (ValueError, TypeError):
        raise ValueError("%s: '%s' is geen getal" % (naam, tekst))
    # eerst het bereik (vangt ook nan en inf af), daarna het type
    if not (lo <= waarde <= hi):
        raise ValueError("%s moet tussen %s en %s liggen" % (naam, lo, hi))
    if isinstance(standaard, int):
        if waarde != int(waarde):
            raise ValueError("%s moet een geheel getal zijn" % naam)
        waarde = int(waarde)
    return naam, waarde


def _controleer_paren(w):
    for klein, groot in PAREN:
        if not (w[klein] < w[groot]):
            raise ValueError(
                "%s (%s) moet kleiner zijn dan %s (%s); pas eventueel eerst de andere aan"
                % (klein, w[klein], groot, w[groot]))


class Instellingen:
    def __init__(self):
        self.w = {k: v[0] for k, v in SCHEMA.items()}
        self.laden()

    def __getitem__(self, naam):
        return self.w[naam]

    def zet(self, naam, tekst):
        """Controleert en zet een waarde. Gooit ValueError bij een fout;
        dan blijft de oude waarde ongewijzigd."""
        naam, waarde = _naar_getal(naam, tekst)
        nieuw = dict(self.w)
        nieuw[naam] = waarde
        _controleer_paren(nieuw)
        self.w = nieuw
        return waarde

    def herstel(self, naam):
        naam = naam.upper()
        if naam == "ALLES":
            self.w = {k: v[0] for k, v in SCHEMA.items()}
            return
        if naam not in SCHEMA:
            raise ValueError("onbekende instelling: " + naam)
        nieuw = dict(self.w)
        nieuw[naam] = SCHEMA[naam][0]
        _controleer_paren(nieuw)
        self.w = nieuw

    def opslaan(self):
        # eerst naar een tijdelijk bestand; laden() valt hier op terug
        # als de stroom uitvalt tussen verwijderen en hernoemen
        with open(BESTAND + ".tmp", "w") as f:
            json.dump(self.w, f)
        try:
            os.remove(BESTAND)
        except OSError:
            pass
        os.rename(BESTAND + ".tmp", BESTAND)

    def laden(self):
        data = None
        for pad in (BESTAND, BESTAND + ".tmp"):
            try:
                with open(pad) as f:
                    data = json.load(f)
                break
            except (OSError, ValueError):
                continue
        if not isinstance(data, dict):
            return  # geen of kapot bestand: standaardwaarden
        nieuw = dict(self.w)
        for k, v in data.items():
            try:
                naam, waarde = _naar_getal(k, v)
                nieuw[naam] = waarde
            except ValueError:
                pass  # ongeldige waarde in bestand wordt genegeerd
        # onderling strijdige paren terug naar standaard
        for klein, groot in PAREN:
            if not (nieuw[klein] < nieuw[groot]):
                nieuw[klein] = SCHEMA[klein][0]
                nieuw[groot] = SCHEMA[groot][0]
        self.w = nieuw

    def lijst(self):
        regels = []
        for k, (std, lo, hi, oms) in SCHEMA.items():
            mark = "" if self.w[k] == std else "  *"
            regels.append("%-18s = %-8s (std %s, %s..%s) %s%s"
                          % (k, self.w[k], std, lo, hi, oms, mark))
        return "\n".join(regels) + "\n(* = afwijkend van standaard)"