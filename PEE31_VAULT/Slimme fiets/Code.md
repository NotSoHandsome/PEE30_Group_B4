---
title: Code
tags:
  - pee30
  - code
---

# Code (PEE30_Group_B4)

MicroPython op ESP32 (testbord: ESP32-C6, PCB wordt S3). Bijgewerkt op 1 januari 2027. Alles staat op `main` (enige branch).

> [!warning] Geschiedenis is herschreven
> Pull of push niet vanuit een kloon van vóór 1 januari 23:46. Clone de repo opnieuw, anders komt het oude wachtwoord terug.

## Bestanden
| Bestand | Inhoud |
|---|---|
| `Main.py` | hoofdlus: sensoren, filters, USB-opdrachten, communicatie, RPC |
| `lib/heart_rate.py` | hartslag (klasse `Hartslag`) en SpO2 (klasse `Spo2`) |
| `lib/filters.py` | gemiddelde, hysterese, debounce, pulsmeter |
| `lib/kalibratie.py` | servicemenu voor de monteur via USB |
| `lib/instelling.py` | enige opslag van 16 instellingen in `/instellingen.json` |
| `lib/Communication.py` | WiFi, dan BLE, anders buffer; tijdsync en `flush()` |
| `lib/Cloud.py` | ThingsBoard via MQTT, herverbinden en RPC |
| `lib/ble.py` | BLE-apparaat `ESP32_BLE`, berichten in stukjes volgens de MTU |
| `lib/buffer.py` | offline buffer, max. 500 records |
| `lib/Wifi_secrets.py` | wachtwoorden en token; alleen op de ESP32, niet in git (voorbeeld: `Wifi_secrets.example.py`) |

## Pinnen (testbord)
I2C: SDA 21, SCL 22. Snelheid: 4. Rem: 5. Cadans: 18. Voor de PCB zie [[PCB]].

## Gedrag
- Sensoren elke 250 ms; donker onder 40 lux, licht boven 80 lux
- Meting versturen elke 2 s met verbinding, elke 15 s naar de buffer
- Buffer leegsturen met tijdstempel; via WiFi alleen zonder vinger op de sensor
- Ontbrekende of uitgevallen sensor: programma draait door, herstart elke 5 s
- Hartslag: 100 Hz, venster 16 slagen, demping 0,3
- RPC: `getStatus`, `setInterval` (1-30 s)
- `distance` (km): wielpulsen × wielomtrek, sinds het opstarten
- `rideTime` (minuten): telt alleen als de snelheid boven 0,5 km/h is

Velden: `speed`, `cadence`, `distance`, `rideTime`, `heartrate`, `temperature`, `humidity`, `lux`, `donker`, `rem`, `vinger`, `spo2`

## USB-servicemenu
Openen met Enter, sluiten met `start`. Opdrachten: zie [[Servicemenu en testen]].

## Uploaden
De commando's staan bovenaan `Main.py`. Eenmalig nodig: `mpremote connect auto mip install umqtt.simple`.

## Aandachtspunten
> [!danger] Oud token staat in de geschiedenis
> Wifi-wachtwoord: veranderd (gemeld door Jamie op 2 januari 2027); het oude is nog wel op te halen via pull request #1. ThingsBoard-token: staat nog in een oude commit van `main`. Vervang het token.

- De uploadcommando's missen `bme280_float.py` en `max30102/circular_buffer.py`
- `distance` en `rideTime` beginnen opnieuw na een herstart
- Nog niet in de code: lampaansturing (4.0), display (5.0), VO2Max
- De BPM wordt in `heart_rate.py` berekend. DFD 3.1.3 legt dat bij Simon; hij is het eens met de berekening in de code (2 januari 2027)

## Status volgens README
De README meldt alleen tests op de computer. Wat van het servicemenu op het bord is getest, staat in [[Servicemenu en testen]].
