---
title: Componenten en bestellijst
tags:
  - pee30
  - hardware
---

# Componentkeuze
| Functie | Keuze | Alternatieven | Nadeel van de keuze |
|---|---|---|---|
| Temp/vocht | BME280 | SHT31, SHT40/41 | iets minder nauwkeurig op vocht |
| Licht | BH1750 | TSL2591, VEML7700 | beperkt bereik bij fel licht |
| Hartslag | MAX30102 | MAX30100, BLE-borstband | moeilijk betrouwbaar tijdens fietsen |
| Rem | Microswitch (afgerond) | 3144 Hall, reedcontact | mechanisch contact |
| Cadans | Reedcontact | 3144 Hall, Hall-module | mechanisch contact |
| Snelheid | Reedcontact | 3144 Hall, Hall-module | mechanisch contact |

Microcontroller: ESP32 (testbord ESP32-C6; voorstel voor de PCB is een ESP32-S3, zie [[PCB]]).

> [!warning] Controleren
> - **Buck converter:** die heeft 4,75-12 V nodig. Rechtstreeks op de Li-Po (3,0-4,2 V) werkt hij niet. Op de [[PCB]] is daarom een TPS63020 voorgesteld.
> - **3144 Hall:** volgens de datasheet waarschijnlijk minimaal 4,5 V nodig, dus onbetrouwbaar op 3,3 V. Besloten (2 januari 2027): reedcontacten voor snelheid en cadans.

# Bestellijst (status volgens bord)
Alle onderdelen zijn binnen en de gekozen sensoren worden gebruikt (bevestigd 2 januari 2027).

| Onderdeel | Type | Status |
|---|---|---|
| Temp/vocht | [BME280](https://www.tinytronics.nl/nl/sensoren/lucht/druk/bme280-digitale-barometer-druk-en-vochtigheid-sensor-module) | Bezorgd |
| Licht | [BH1750](https://www.tinytronics.nl/nl/sensoren/optisch/licht-en-kleur/bh1750-16bit-digitale-i2c-licht-sensor-module) | Bezorgd |
| Hartslag | [MAX30102](https://www.tinytronics.nl/nl/sensoren/lichaam/hartslagsensor-en-pulsoxymeter-max30102-i2c) | Bezorgd |
| Rem | [Microswitch met hefboom](https://www.tinytronics.nl/nl/schakelaars/manuele-schakelaars/microschakelaars/micro-switch-met-hefboom-afgerond) | Bezorgd |
| Cadans | [Reedcontact 2×14 mm](https://www.tinytronics.nl/nl/schakelaars/magneetschakelaars/reed-relais-2*14mm) | Bezorgd |
| Snelheid | [Reedcontact 2×14 mm (2x)](https://www.tinytronics.nl/nl/schakelaars/magneetschakelaars/reed-relais-2*14mm) | Bezorgd |
| Display | [2,8" TFT 240×320 touch, SPI ILI9341](https://www.tinytronics.nl/nl/displays/tft/2.8-inch-tft-display-240*320-pixels-met-touchscreen-spi-ili9341-3.3v) | Bezorgd |
| Voedingskabel | [Li-Po adapter JST-PH naar DuPont](https://www.tinytronics.nl/nl/kabels-en-connectoren/kabels-en-adapters/jst-compatible/li-po-adapter-kabel-jst-ph-male-naar-dupont-female-compatible-5cm) | Bezorgd |
| Buck converter | 4,75-12 V naar 3,3 V, 800 mA | Bezorgd |
| BMS | [Li-ion laad/protectie 2100 mA met DC-DC](https://www.tinytronics.nl/nl/power/bms-en-laders/li-ion-en-li-po/met-protectiecircuit/li-ion-laad-en-protectiecircuit-2100ma-met-dc-dc-converter) | Bezorgd |
