# instelling.py - alle instelbare waardes (D2), met controle en opslag in flash
import json
import os

# naam: (standaard, min, max, omschrijving); een int als standaard = geheel getal
SCHEMA = {
    # Kalibratie (bereiken volgens de data dictionary)
    "wielomtrek":        (2.1,   0.5, 3.0,    "omtrek wiel [m]"),
    "magneten":          (1,     1,   4,      "aantal magneten op de trapas"),
    "temp_offset":       (0.0,  -5,   5,      "temperatuurcorrectie [graden C]"),
    "vocht_offset":      (0.0,  -10,  10,     "vochtcorrectie [%RV]"),
    "lichtschaal":       (1.0,   0.5, 2.0,    "factor op de lichtmeting"),
    "druk_offset":       (0.0,  -50,  50,     "drukcorrectie [hPa]"),
    # Wiel, cadans en rem
    "reed_min_ms":       (50,    5,   500,    "pulsen sneller dan dit = stuiteren [ms]"),
    "reed_timeout_ms":   (4000,  500, 20000,  "geen puls binnen deze tijd = stilstand [ms]"),
    "cadans_min_ms":     (150,   5,   1000,   "pulsen sneller dan dit = stuiteren [ms]"),
    "cadans_timeout_ms": (3000,  500, 20000,  "geen puls binnen deze tijd = niet trappen [ms]"),
    "rem_hold_ms":       (30,    1,   500,    "rem moet zo lang stabiel zijn [ms]"),
    # Licht
    "donker_onder":      (40,    0,   10000,  "lux: hieronder is het donker"),
    "donker_boven":      (80,    0,   10000,  "lux: hierboven is het weer licht"),
    # Hartslag
    "ir_drempel":        (50000, 1000, 262000, "IR-waarde waarboven een vinger erop ligt"),
    "slag_min_ms":       (300,   200, 1000,   "kortste tijd tussen slagen [ms] (max bpm)"),
    "slag_max_ms":       (1500,  800, 3000,   "langste tijd tussen slagen [ms] (min bpm)"),
}

# de eerste moet altijd kleiner zijn dan de tweede
PAREN = (
    ("donker_onder", "donker_boven"),
    ("slag_min_ms", "slag_max_ms"),
)

OUD_BESTAND = "/kalibratie.json"    # wordt overgenomen zolang er nog geen nieuw bestand is


def controleer(naam, tekst):
    """Geeft (True, waarde) of (False, melding)."""
    if naam not in SCHEMA:
        return False, "onbekende waarde " + naam
    std, lo, hi, _ = SCHEMA[naam]
    try:
        x = float(str(tekst).replace(",", "."))
    except ValueError:
        return False, naam + " is geen getal"
    if x != x:                                  # NaN
        return False, naam + " is geen getal"
    if x < lo or x > hi:
        return False, "%s moet tussen %s en %s liggen" % (naam, lo, hi)
    if isinstance(std, int):
        if x != int(x):
            return False, naam + " moet een geheel getal zijn"
        x = int(x)
    return True, x


class Instellingen:
    def __init__(self, pad="/instellingen.json", oud_pad=OUD_BESTAND):
        self.pad = pad
        self.oud_pad = oud_pad
        self.w = {k: v[0] for k, v in SCHEMA.items()}

    def __getattr__(self, naam):                # zodat kal.wielomtrek werkt
        if naam != "w" and naam in self.w:
            return self.w[naam]
        raise AttributeError(naam)

    def standaard(self):
        self.w = {k: v[0] for k, v in SCHEMA.items()}

    def laad(self):
        """Laadt D2. Geeft een tekst terug met wat er gebeurd is."""
        self.standaard()
        data = None
        for pad in (self.pad, self.pad + ".tmp", self.oud_pad, self.oud_pad + ".tmp"):
            try:
                with open(pad) as f:
                    data = json.load(f)
                break
            except OSError:
                continue
            except ValueError:
                return "bestand beschadigd, standaardwaardes"
        if data is None:
            return "geen bestand, standaardwaardes"
        if not isinstance(data, dict):
            return "bestand beschadigd, standaardwaardes"
        fouten = 0
        for naam in SCHEMA:
            if naam in data:
                ok, w = controleer(naam, data[naam])
                if ok:
                    self.w[naam] = w
                else:
                    fouten += 1
        for klein, groot in PAREN:
            if not self.w[klein] < self.w[groot]:
                self.w[klein] = SCHEMA[klein][0]
                self.w[groot] = SCHEMA[groot][0]
                fouten += 1
        if fouten:
            return "geladen, %d ongeldige waarde(s) vervangen door de standaard" % fouten
        return "geladen"

    def bewaar(self):
        # eerst naar een tijdelijk bestand; laad() valt hierop terug bij stroomuitval
        tmp = self.pad + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.w, f)
        try:
            os.remove(self.pad)
        except OSError:
            pass
        os.rename(tmp, self.pad)

    def zet_meerdere(self, paren):
        """paren = lijst van (naam, tekst). Alles of niets. Geeft (True, "") of (False, melding)."""
        nieuw = dict(self.w)
        for naam, tekst in paren:
            ok, w = controleer(naam, tekst)
            if not ok:
                return False, w
            nieuw[naam] = w
        if not paren:
            return False, "geen waardes opgegeven"
        # paren pas na alle wijzigingen controleren, zodat je beide tegelijk kunt verschuiven
        for klein, groot in PAREN:
            if not nieuw[klein] < nieuw[groot]:
                return False, "%s moet kleiner zijn dan %s" % (klein, groot)
        oud = self.w
        self.w = nieuw
        try:
            self.bewaar()
        except OSError:
            self.w = oud
            return False, "opslaan mislukt"
        return True, ""

    def als_tekst(self):
        delen = []
        for naam, (std, _, _, _) in SCHEMA.items():
            fmt = "%s=%d" if isinstance(std, int) else "%s=%.3f"
            delen.append(fmt % (naam, self.w[naam]))
        return " ".join(delen)

    def lijst(self):
        return ["%s=%s (std %s, %s..%s) %s" % (n, self.w[n], s, lo, hi, oms)
                for n, (s, lo, hi, oms) in SCHEMA.items()]
