---
title: Team en taakverdeling
tags:
  - pee30
  - planning
---

# Team en taakverdeling

Bron: eerdere chat met Claude, overgenomen op 1 januari 2027.

| Persoon | Onderdeel | Inhoud | Taken |
|---|---|---|---|
| **Jamie** (eigenaar van deze Vault) | Sensoren, DFD 1.0 | I2C-sensoren, snelheid en cadans (pulsen), rem, filteren en kalibreren | 8 |
| Simon | Dataverwerking, DFD 3.0 | hartslag, VO2Max, weerdata, afstand en tijd, gemiddelden, logica hard remmen en waarschuwingen | 10 |
| Jort | Uitgangen en voeding, DFD 4.0 en 5.0 | display (SPI), lampen (MOSFET, PWM), voeding, bedrading, behuizing | 9 |
| Thije | Communicatie, DFD 2.0 | WiFi, BLE, buffer, ThingsBoard, dashboard, USB-verbinding voor de monteur | 9 |

> [!note] Verschil met het Miro-bord
> De kanban in [[Planning en taken]] zet DFD 1 bij Simon en DFD 3 bij Jamie (wie de DFD getekend heeft). De tabel hierboven is de latere verdeling voor de realisatie.

## Taken van Jamie die in de chat besproken zijn
- **J2** I2C-sensoren uitlezen
- **J3** snelheid en cadans: code staat erin, nog niet op de fiets getest (20 meter rollen, omwentelingen tellen)
- **J4** remsensor: besluit is **digitaal**
- **J5** ruisfilter en kalibratie: filters en opslag van kalibratie staan in de code, nog niet op het bord getest

## Afspraken tussen delen (nog open)
- Simon: namen, eenheden en bereiken van "Sensor waarde"
- Thije: formaat van de USB-opdrachten en de inhoud van de kalibratie-uitvoer
- Thije: instellingen zijn samengevoegd in `instelling.py` (staat op `main`), nog laten controleren

## Takenlijst met afvinkvakjes
`Fiets_taakverdeling.xlsx` is in de eerdere chat gemaakt, met een tabblad per persoon, een overzicht en de afspraken (zonder uren). Het bestand staat niet in deze Vault. Advies was om het in Google Sheets te zetten en in Miro in te sluiten, zodat de koppelingen blijven werken.
