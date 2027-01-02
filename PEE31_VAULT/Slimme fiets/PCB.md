---
title: PCB fietscomputer
tags:
  - pee30
  - hardware
  - pcb
---

# PCB fietscomputer

Voorstel uit de eerdere chat met Claude. **Nog niet getekend of besteld.**

## Wensen
- Alles op één print: laden en BMS, 3,3 V, ESP32, aansluitingen, scherm en accu
- Klein, onder het scherm, in een rechthoekig doosje
- Naar buiten: I2C-bus, rem, cadans, snelheid, licht
- Laden via USB-C, weinig warmteverlies, betaalbaar
- Onderdelen bij voorkeur door JLCPCB laten plaatsen

## Voedingsketen
USB-C (5,1 kΩ op CC1 en CC2) → TP4056 (500 mA, R_prog 2,4 kΩ) → load sharing (AO3401A + SS14) → accu met DW01A + FS8205A → TPS63020 buck-boost → 3,3 V

Accu: Li-Po 3,7 V, 2000 mAh (103454).

## Hoofdonderdelen
| Onderdeel | LCSC/JLCPCB | Opmerking |
|---|---|---|
| ESP32-S3-WROOM-1-N8 | C2913198 | module, native USB |
| TPS63020DSJR | C15483 | feedback 1 MΩ / 180 kΩ, 2×10 µF in, 3×22 µF uit |
| TP4056 | C16581 | lader |
| DW01A | C351410 | beveiliging |
| FS8205A | C908265 | SOT-23-6L |
| AO3401A | C15127 | load sharing |
| SS14 | C2480 | Schottky |
| Spoel 1,5 µH | C167802 | |
| USB-C | C165948 | |
| USBLC6-2SC6 | C7519 | ESD op USB |
| JST-PH 2-pin / 4-pin | C295747 / C265102 | 4-pin was uitverkocht bij LCSC |
| 5,1 kΩ | C23186 | |

Alternatief voor de converter: TPS63021 (vaste 3,3 V, C202140), duurder maar eenvoudiger.

## Pinnen op de S3 (voorstel)
| Functie | GPIO | Op het testbord nu |
|---|---|---|
| Snelheid | 4 | 4 |
| Cadans | 6 | 18 |
| Rem | 5 | 5 |
| I2C SDA / SCL | 8 / 9 | 21 / 22 |
| Scherm SCK / MOSI / CS / DC / RST / LED | 12 / 11 / 10 / 14 / 15 / 16 | - |
| Voorlicht / achterlicht | 17 / 18 | - |
| USB D− / D+ | 19 / 20 | - |
| Accuspanning | 1 | - |
| Laadstatus | 2 en 7 | - |

Vermijden: 0, 3, 45, 46 en 26-32.

## Layout
- TPS63020 met spoel en condensatoren dicht op elkaar, doorlopend massavlak
- Antenne buiten de rand van het scherm, zonder koper of accu eronder
- Alle SMD op één kant; de 14-pins schermsocket zelf solderen
- Testpads op 3V3, GND, SDA, SCL en EN

## Kosten (indicatie, 5 prints)
Ongeveer 147 dollar (135 euro), dus circa 27 euro per print. Deels geschat; 14 regels hadden nog geen onderdeelnummer.

## Eerst controleren
- [ ] Afmetingen en pinvolgorde van het 2,8" ILI9341-scherm, en of de LED-pin de plus is
- [ ] Load sharing en DW01A-schakeling tegen een referentieschema
- [ ] Stroom van de lampen (aanname: samen maximaal 300 mA)
- [ ] JST-polariteit van de accu
- [ ] Ontbrekende LCSC-nummers, voorraad en prijs

## Bestanden uit de eerdere chat (niet in deze Vault)
`PCB_fietscomputer.xlsx` en `Componentenlijst_PCB.xlsx` (de volledige BOM met 78 onderdelen).
