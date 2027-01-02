---
title: DFD 1.0 Uitlezen sensoren
tags:
  - pee30
  - dfd
---

# DFD 1.0 Uitlezen sensoren

Opslag: D2 kalibratiewaardes (bestand in flash, blijft na uitzetten), D3 buffer sensoren (laatste ruwe waardes).

## PSPEC
- **1.1 Kalibratie toepassen:** gemiddelde van de gebufferde waardes (filter). Lege D2 geeft standaardwaardes. Snelheid = (60000 / pulstijd wiel) × wielomtrek × 0,06. Cadans = (60000 / pulstijd trapas) / aantal magneten. Pulstijd 0 geeft 0. Temperatuur en vochtigheid met offset, licht met schaal; hartslag en rem ongewijzigd.
- **1.2 Uitlezen I2C:** temperatuur, vochtigheid en licht elke 250 ms, hartslag met 100 Hz. Geen antwoord: waarde ongeldig, niet bewaren.
- **1.3 Meten pulsen:** negeer pulsen binnen 50 ms (wiel) of 150 ms (trapas). Geen puls gedurende 4 s (wiel) of 3 s (trapas) geeft 0.
- **1.4 Remsensor:** stand moet 30 ms stabiel zijn; 1 = hard remmen (schakelaar aan).
- **1.5 Kalibreren via USB:** werkt alleen als Servicestand aan/uit = aan. Servicemenu met gefilterde en gekalibreerde waardes (eenmalig of tijdens een test elke seconde), kal_start/kal_stop en ijk; geldige kalibratie opslaan en OK melden, anders FOUT.

## Data dictionary (kern)
| Gegeven | Bereik |
|---|---|
| Temperatuur / vochtigheid / licht | -20 tot 60 °C / 0-100 % / 0-54612 lux |
| Hartslag ruw | 0-262143 (18 bit) |
| Pulstijd wiel | 0 of 50-4000 ms |
| Pulstijd trapas | 0 of 150-3000 ms |
| Rem | 0 of 1 |
| Snelheid / cadans | 0-80 km/h / 0-200 omw/min |
| Buffer | 8 waardes temp/vocht, 4 licht/snelheid/cadans |

## Kalibratiewaardes
| Waarde | Bereik | Standaard |
|---|---|---|
| Wielomtrek (m) | 0,5-3,0 | 2,1 |
| Magneten trapas | 1-4 | 1 |
| Temperatuuroffset (°C) | -5 tot 5 | 0 |
| Vochtigheidsoffset (%) | -10 tot 10 | 0 |
| Lichtschaal | 0,5-2,0 | 1 |
| Drukoffset (hPa) | -50 tot 50 | 0 |

Dit is een deel van de 16 instellingen; de rest staat in `lib/instelling.py`.
