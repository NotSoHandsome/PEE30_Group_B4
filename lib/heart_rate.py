# heart_rate.py
# Hartslag voor de MAX30102 (MicroPython).
# Gebaseerd op de beatdetectie van de SparkFun-bibliotheek, bedoeld voor 100 Hz.

# --- Instellingen ---
# Een slag telt alleen mee als het gefilterde signaal piek-tot-piek tussen deze
# waardes valt. De oude grenzen (25 en 1000) negeerden sterke signalen.
# Kijk met ac_amp() welke waardes jullie sensor echt geeft en pas zo nodig aan.
AMP_MIN = 8
AMP_MAX = 20000

IR_AC_Max = 20
IR_AC_Min = -20
IR_AC_Signal_Current = 0
IR_AC_Signal_Previous = 0
IR_AC_Signal_min = 0
IR_AC_Signal_max = 0
ir_avg_reg = 0

cbuf = [0] * 32
offset = 0
FIRCoeffs = [172, 321, 579, 927, 1360, 1858, 2390, 2916, 3391, 3768, 4012, 4096]


def reset(first):
    """Zet alle filters terug. Aanroepen als de vinger er op komt.
    first = de eerste ir-waarde, zodat het DC-filter niet bij 0 begint."""
    global ir_avg_reg, cbuf, offset
    global IR_AC_Signal_Current, IR_AC_Signal_Previous
    global IR_AC_Signal_min, IR_AC_Signal_max, IR_AC_Max, IR_AC_Min
    ir_avg_reg = first << 15
    cbuf = [0] * 32
    offset = 0
    IR_AC_Signal_Current = 0
    IR_AC_Signal_Previous = 0
    IR_AC_Signal_min = 0
    IR_AC_Signal_max = 0
    IR_AC_Max = 20
    IR_AC_Min = -20


def ac_amp():
    """Piek-tot-piek van de laatste gemeten slag (voor het afstellen)."""
    return IR_AC_Max - IR_AC_Min


def averageDCEstimator(x):
    global ir_avg_reg
    ir_avg_reg += (((x << 15) - ir_avg_reg) >> 4)
    return ir_avg_reg >> 15


def mul16(x, y):
    return x * y


def lowPassFIRFilter(din):
    global offset, cbuf
    cbuf[offset] = din
    z = mul16(FIRCoeffs[11], cbuf[(offset - 11) & 0x1F])
    for i in range(11):
        z += mul16(FIRCoeffs[i], cbuf[(offset - i) & 0x1F] + cbuf[(offset - 22 + i) & 0x1F])
    offset = (offset + 1) % 32
    return z >> 15


def checkForBeat(sample):
    global IR_AC_Signal_Current, IR_AC_Signal_Previous
    global IR_AC_Max, IR_AC_Min, IR_AC_Signal_min, IR_AC_Signal_max

    beatDetected = False
    IR_AC_Signal_Previous = IR_AC_Signal_Current

    avg = averageDCEstimator(sample)
    IR_AC_Signal_Current = lowPassFIRFilter(sample - avg)

    if IR_AC_Signal_Previous < 0 and IR_AC_Signal_Current >= 0:
        IR_AC_Max = IR_AC_Signal_max
        IR_AC_Min = IR_AC_Signal_min
        IR_AC_Signal_max = 0
        if AMP_MIN < (IR_AC_Max - IR_AC_Min) < AMP_MAX:
            beatDetected = True

    if IR_AC_Signal_Previous > 0 and IR_AC_Signal_Current <= 0:
        IR_AC_Signal_min = 0

    if IR_AC_Signal_Current > IR_AC_Signal_Previous:
        IR_AC_Signal_max = max(IR_AC_Signal_max, IR_AC_Signal_Current)
    if IR_AC_Signal_Current < IR_AC_Signal_Previous:
        IR_AC_Signal_min = min(IR_AC_Signal_min, IR_AC_Signal_Current)

    return beatDetected


class Hartslag:
    """Bepaalt de hartslag uit de ir-samples van de MAX30102.
    Roep update(ir) aan voor elke sample, in volgorde en zonder samples over te slaan.
    De tijd tussen slagen wordt uit het aantal samples berekend (niet uit de klok).

    Uitschieters worden geweigerd:
    - een veel te kort interval is een valse extra slag: de volgende slag wordt dan
      weer vanaf de laatste goede slag gemeten;
    - een veel te lang interval is een gemiste slag: het telt niet mee;
    - drie afwijkende intervallen achter elkaar, of 4 van de laatste 8: opnieuw
      beginnen (dan is er echt iets veranderd)."""

    def __init__(self, fs=100, finger_aan=50000, finger_uit=30000, settle_s=3,
                 min_interval_ms=300, max_interval_ms=1500, min_slagen=4,
                 venster=16, max_afwijking=0.30, trim=0.25, demping=0.3):
        self.fs = fs                      # samples per seconde na middelen
        self.finger_aan = finger_aan      # ir boven deze waarde = vinger erop
        self.finger_uit = finger_uit      # ir onder deze waarde = vinger eraf
        self.settle_s = settle_s          # eerste seconden na het erop leggen negeren
        self.min_ms = min_interval_ms     # 300 ms = 200 bpm
        self.max_ms = max_interval_ms     # 1500 ms = 40 bpm
        self.min_slagen = min_slagen      # zoveel goede intervallen voor een bpm
        self.venster = venster            # gemiddelde over de laatste zoveel intervallen
        self.max_afw = max_afwijking      # toegestane afwijking van de mediaan (0,30 = 30 %)
        self.trim = trim                  # bij het gemiddelde de laagste en hoogste 25 % weglaten
        self.demping = demping            # 1 = geen demping, 0,3 = rustiger (nieuwe waarde telt 30 %)
        self.n = 0
        self.finger = False
        self.bpm = 0
        # voor de diagnose
        self.beat = False                 # True op de sample waar een slag is gedetecteerd
        self.slag_nr = 0                  # telt elk gemeten interval (ook geweigerde)
        self.last_ms = 0                  # het laatst gemeten interval in ms
        self.geweigerd = 0                # totaal aantal geweigerde intervallen
        self._iv = []
        self._last = 0
        self._settle_tot = 0
        self._afw_reeks = 0
        self._verd = []                   # uitslag van de laatste intervallen (0 = goed)

    def _wis(self):
        self.bpm = 0
        self._iv = []
        self._last = 0
        self._afw_reeks = 0
        self._verd = []

    def _mediaan(self):
        s = sorted(self._iv)
        return s[len(s) // 2]

    def _gemiddeld(self):
        """Gemiddelde van de middelste intervallen (laagste en hoogste worden weggelaten)."""
        s = sorted(self._iv)
        k = int(len(s) * self.trim)
        mid = s[k:len(s) - k]
        if not mid:
            mid = s
        return sum(mid) / len(mid)

    def _beoordeel(self, delta):
        """0 = goed, 1 = te kort (valse slag), 2 = te lang (gemiste slag)."""
        if delta <= self.min_ms:
            return 1
        if delta >= self.max_ms:
            return 2
        if len(self._iv) >= self.min_slagen:
            m = self._mediaan()
            if delta < m * (1 - self.max_afw):
                return 1
            if delta > m * (1 + self.max_afw):
                return 2
        return 0

    def _slag(self):
        if not self._last:
            self._last = self.n
            return
        delta = (self.n - self._last) * 1000 // self.fs
        self.last_ms = delta
        self.slag_nr += 1
        r = self._beoordeel(delta)
        self._verd.append(r)
        if len(self._verd) > 8:
            self._verd.pop(0)
        if r == 0:
            self._iv.append(delta)
            if len(self._iv) > self.venster:
                self._iv.pop(0)
            self._afw_reeks = 0
            if len(self._iv) >= self.min_slagen:
                nieuw = 60000 / self._gemiddeld()
                if self.bpm and self.demping < 1:
                    nieuw = self.bpm + self.demping * (nieuw - self.bpm)
                self.bpm = int(nieuw + 0.5)
            self._last = self.n
        else:
            self.geweigerd += 1
            self._afw_reeks += 1
            afgewezen = 0
            for v in self._verd:
                if v:
                    afgewezen += 1
            if self._afw_reeks >= 3 or afgewezen >= 4:
                # drie achter elkaar of 4 van de laatste 8 afgewezen: de referentie
                # klopt niet meer (echte verandering), dus opnieuw beginnen
                self._iv = []
                self._verd = []
                self._afw_reeks = 0
                self._last = self.n
            elif r == 2:
                self._last = self.n         # gemiste slag: nieuwe referentie
            # r == 1: valse slag, _last blijft staan

    def update(self, ir):
        self.n += 1
        self.beat = False

        if self.finger:
            if ir < self.finger_uit:
                self.finger = False
                self._wis()
        elif ir > self.finger_aan:
            self.finger = True
            reset(ir)
            self._wis()
            self._settle_tot = self.n + self.settle_s * self.fs

        if not self.finger:
            return

        if checkForBeat(ir):
            self.beat = True
            if self.n >= self._settle_tot:
                self._slag()

        if self._last and (self.n - self._last) * 1000 // self.fs > 3000:
            self._wis()                     # 3 s geen slag: bpm vervalt