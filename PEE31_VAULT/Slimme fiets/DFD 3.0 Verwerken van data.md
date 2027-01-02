---
title: DFD 3.0 Verwerken van data
tags:
  - pee30
  - dfd
---

# DFD 3.0 Verwerken van data

Een uitkomst buiten het bereik wordt begrensd op de dichtstbijzijnde grens.

## Processen
- **3.1 Bereken schermdata:** 3.1.1 snelheid, 3.1.2 cadans, 3.1.3 hartslag (slagen/min), 3.1.4 VO2Max (0 als snelheid of hartslag 0 is, anders geschat uit beide)
- **3.2** Luchtvochtigheid
- **3.3** Omgevingstemperatuur
- **3.4** Lichtsterkte
- **3.5** Rem (0/1)
- **3.6** Weerdata: dauwpunt uit temperatuur en vochtigheid; -40 als de vochtigheid 0 is

- **3.1.5** Rijtijd: telt zolang de snelheid boven 0,5 km/h is (min)
- **3.1.6** Afstand: snelheid × tijd opgeteld (km); de code telt wielomwentelingen, zie [[Code]]

## Invoer
De waardes uit 1.0 zijn al gekalibreerd; 3.0 begrenst ze op het bereik. Alleen hartslag komt binnen als optisch signaal en wordt in 3.1.3 omgerekend.

## Uitvoer
| Gegeven | Eenheid | Bereik |
|---|---|---|
| Snelheid | km/h | 0-80 |
| Hartslag | slagen/min | 30-220 |
| Cadans | omw/min | 0-200 |
| VO2Max | ml/kg/min | 0 of 10-90 |
| Luchtvochtigheid | % | 0-100 |
| Omgevingstemperatuur | °C | -20 tot 60 |
| Dauwpunt | °C | -40 tot 60 |
| Lichtsterkte | lux | 0-54612 |
| Rem | binair | 0/1 |
