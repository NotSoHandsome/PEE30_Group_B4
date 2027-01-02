---
title: Beslissingen en voortgang
tags:
  - pee30
  - voortgang
---

# Beslissingen en voortgang

Stand van 1 januari 2027, uit de eerdere chat met Claude.

## Beslissingen
- **In de servicestand niets opslaan of versturen** (2 januari 2027): diagrammen volgen de code, dus 2.1 en 2.3 staan dan stil.
- **Data naar de cloud van de coach op twee manieren:** via WiFi, of zonder WiFi via BLE naar de telefoon van de fietser en dan naar de cloud (2 januari 2027). De terminator "Coach" is vervangen door "Telefoon". Vervangt "coach direct via BLE".
- **Geen bandendruk:** sensor en waarschuwing vervallen (2 januari 2027).
- **Rem blijft digitaal.** De drempel voor "hard remmen" (E10) is de afstand tussen de rem en de schakelaar: schakelaar aan = hard remmen (2 januari 2027).
- **Reedcontacten** voor snelheid en cadans, geen 3144 Hall (2 januari 2027).
- **Snelheidsbereik voor nu 0-80 km/h** (2 januari 2027).
- **Geen kalibratie uit de cloud**, alleen via USB-C in de terminal van de ESP (2 januari 2027).
- **BPM wordt in Jamies code berekend** (`heart_rate.py`). Jamie heeft Simon geholpen en Simon is het ermee eens.
- **Kalibratie gaat lokaal via USB**, niet via de cloud.
- **SpO2 blijft in de code** (Jamie wil die erbij hebben).
- **Geen SD-kaart:** de flash (8 MB) is genoeg voor ritten van 2 uur.
- **Dashboard:** ThingsBoard via MQTT (zo zit het nu in de code).
- **Geen groene LED nodig** op de MAX30102: de hartslag komt uit infrarood.

## Testresultaten tot nu toe
- Servicemenu op het bord getest: `hulp`, `stop`, `start`, `status`, `meet`, `test rem`, `test licht`, `test hart`.
- Hartslag verschilt vaak ongeveer 2 bpm met een smartwatch.
- De eerste meting liep met `fs` 99-100 Hz, dus zonder verloren samples.
- SpO2 viel weg; daarna aangepast. Jamie meldde stabiele waardes met de versie daarna. Nog niet vergeleken met een oximeter.
- Filters, kalibratie, USB-opdrachten en communicatie zijn alleen op de computer nagebootst, tenzij hierboven anders vermeld.

## Nog te doen (Jamie)
- [ ] Laatste code van GitHub op het bord zetten en alle sensoren controleren
- [ ] Servicemenu verder testen, zie [[Servicemenu en testen]]
- [ ] Kalibratie buiten bereik geeft `FOUT` (met `zet`)
- [ ] Sensoren één voor één losmaken: programma moet blijven draaien
- [ ] Wiel: 20 meter rollen; cadans tellen; rem 10 keer
- [ ] SpO2 en hartslag vergelijken en noteren voor het verslag
- [ ] Sensor mounts
- [ ] Unit-documentatie afmaken (op 1 januari gezegd: nog niet aan beginnen)
- [x] DFD 0, DCD en DFD 2.0 aangepast aan kalibratie via USB (nagekeken 2 januari 2027)
- [x] Control flows: DD's, PSPEC 1.5, 2.1 en 2.3, CSPEC 6.0 (STD, definitief) en waarheidstabel 2.2 staan op Miro (2 januari 2027)

## Unit-documentatie
In de eerdere chat zijn `Unit_documentatie_Jamie.docx` (projectdocument-template, ingevuld) en `Unit_documentatie_Jamie.xlsx` (checklist) gemaakt. Ze staan niet in deze Vault.

| Unit | Onderwerp |
|---|---|
| 1 | I2C-sensoren (temperatuur, vochtigheid, licht, hartslag) |
| 2 | Pulssensoren (snelheid, cadans) |
| 3 | Remsensor |
| 4 | Filteren en kalibreren |

- 18 testcases: T1.1 t/m T4.5
- SpO2, de verbeterde hartslag en de USB-opdrachten staan er nog niet in
- Criteria zoals "maximaal 1 °C" en "5 % RV" zijn voorstellen, nog niet vastgesteld

## Voorkeuren van Jamie
- Nederlands
- Takenlijsten om af te strepen, uren zijn niet nodig
- Documentatie als Word-document
