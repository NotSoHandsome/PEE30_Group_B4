# filters.py - eenvoudige filters voor sensorwaarden (MicroPython)
from machine import Pin
import time


class Gemiddelde:
    """Voortschrijdend gemiddelde over de laatste n waarden."""
    def __init__(self, n=5):
        self.n = n
        self.w = []

    def update(self, x):
        self.w.append(x)
        if len(self.w) > self.n:
            self.w.pop(0)
        return sum(self.w) / len(self.w)

    def reset(self):
        self.w = []


class Hysterese:
    """Aan/uit met twee drempels, zodat de uitgang niet flikkert.
    Wordt True als x < onder, wordt False als x > boven,
    blijft ertussen gelijk. Voorbeeld: donker bij < 40 lux, licht bij > 80 lux."""
    def __init__(self, onder, boven, start=False):
        self.onder = onder
        self.boven = boven
        self.actief = start

    def stel_in(self, onder, boven):
        """Drempels aanpassen; de huidige toestand blijft behouden."""
        self.onder = onder
        self.boven = boven

    def update(self, x):
        if x < self.onder:
            self.actief = True
        elif x > self.boven:
            self.actief = False
        return self.actief


class Debounce:
    """Digitale ingang die pas verandert als de waarde hold_ms stabiel is.
    Werkt door de ingang vaak te lezen (bijvoorbeeld in de hoofdlus)."""
    def __init__(self, pin, hold_ms=30):
        self.pin = pin
        self.hold = hold_ms
        self.stabiel = pin.value()
        self.kandidaat = self.stabiel
        self.sinds = time.ticks_ms()

    def stel_in(self, hold_ms):
        self.hold = hold_ms

    def lees(self):
        nu = time.ticks_ms()
        w = self.pin.value()
        if w != self.kandidaat:
            self.kandidaat = w
            self.sinds = nu
        elif w != self.stabiel and time.ticks_diff(nu, self.sinds) >= self.hold:
            self.stabiel = w
        return self.stabiel


class PulsMeter:
    """Meet de tijd tussen pulsen van een reedcontact met een interrupt.
    Pulsen die sneller komen dan min_ms worden genegeerd (stuiteren).
    Geen pulsen binnen timeout_ms betekent: stilstand."""
    def __init__(self, pin, min_ms=50, timeout_ms=2000):
        self.min_ms = min_ms
        self.timeout = timeout_ms
        self.laatste = time.ticks_ms()
        self.periode = 0       # ms tussen de twee laatste pulsen
        self.teller = 0        # totaal aantal geldige pulsen
        pin.irq(trigger=Pin.IRQ_FALLING, handler=self._irq)

    def stel_in(self, min_ms, timeout_ms):
        """Parameters aanpassen zonder de teller of de IRQ aan te raken."""
        self.min_ms = min_ms
        self.timeout = timeout_ms

    def _irq(self, pin):
        nu = time.ticks_ms()
        d = time.ticks_diff(nu, self.laatste)
        if d >= self.min_ms:
            self.periode = d if d < self.timeout else 0
            self.laatste = nu
            self.teller += 1

    def per_minuut(self):
        """Aantal pulsen (omwentelingen) per minuut, 0 bij stilstand."""
        if self.periode == 0:
            return 0
        if time.ticks_diff(time.ticks_ms(), self.laatste) > self.timeout:
            return 0
        return 60000 / self.periode
