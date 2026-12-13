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


class Instellingen:
    def __init__(self):
        self.w = {k: v[0] for k, v in SCHEMA.items()}
        self.laden()

    def __getitem__(self, naam):
        return self.w[naam]

    def zet(self, naam, tekst):
        """Controleert en zet een waarde. Gooit ValueError bij een fout."""
        naam = naam.upper()
        if naam not in SCHEMA:
            raise ValueError("onbekende instelling: " + naam)
        standaard, lo, hi, _ = SCHEMA[naam]
        waarde = float(tekst)
        if isinstance(standaard, int):
            waarde = int(waarde)
        if not (lo <= waarde <= hi):
            raise ValueError("%s moet tussen %s en %s liggen" % (naam, lo, hi))
        self.w[naam] = waarde
        return waarde

    def herstel(self, naam):
        if naam == "ALLES":
            self.w = {k: v[0] for k, v in SCHEMA.items()}
        elif naam in SCHEMA:
            self.w[naam] = SCHEMA[naam][0]
        else:
            raise ValueError("onbekende instelling: " + naam)

    def opslaan(self):
        # eerst naar een tijdelijk bestand, zodat een stroomonderbreking
        # het bestaande bestand niet kapot maakt
        with open(BESTAND + ".tmp", "w") as f:
            json.dump(self.w, f)
        try:
            os.remove(BESTAND)
        except OSError:
            pass
        os.rename(BESTAND + ".tmp", BESTAND)

    def laden(self):
        try:
            with open(BESTAND) as f:
                data = json.load(f)
        except (OSError, ValueError):
            return  # geen bestand of kapot bestand: standaardwaarden
        for k, v in data.items():
            try:
                self.zet(k, v)
            except ValueError:
                pass  # ongeldige waarde in bestand wordt genegeerd

    def lijst(self):
        regels = []
        for k, (std, lo, hi, oms) in SCHEMA.items():
            mark = "" if self.w[k] == std else "  *"
            regels.append("%-18s = %-8s (std %s, %s..%s) %s%s"
                          % (k, self.w[k], std, lo, hi, oms, mark))
        return "\n".join(regels) + "\n(* = afwijkend van standaard)"