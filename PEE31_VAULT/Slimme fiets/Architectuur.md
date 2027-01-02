---
title: Architectuur
tags:
  - pee30
  - ontwerp
---

# Architectuur

## Context (DCD)
Centraal proces "0 verwerken fietsdata" met als externen: Fietser (hartslag), Omgeving (temperatuur, vochtigheid, licht), Fiets (cadans, snelheid, rem in; lamp, display uit), Cloud van de coach (meetdata via WiFi; historische gemiddelden), Telefoon (meetdata via BLE zonder WiFi, stuurt door naar de cloud) en Servicemonteur (kalibratie).

## ACD
Fietscomputer met voeding (voedingskabel), lamp en display via kabel, monteur via kabel (USB?), cloud via WiFi (reserve: BLE via telefoon), coach via zijn cloud (2 januari 2027, ook zo in het ACD-diagram).

## AID (ESP32)
| Onderdeel | Interface |
|---|---|
| Licht (BH1750) | I2C |
| Temperatuur/vochtigheid (BME280) | I2C |
| Hartslag (MAX30102) | I2C |
| Cadans (reedcontact) | digitaal |
| Snelheid (reedcontact) | digitaal |
| Rem (microswitch) | digitaal |
| Cloud | WiFi (reserve: BLE via telefoon) |
| Lamp, display | uitgangen |

## DFD niveau 1
```mermaid
graph LR
  P1[1.0 Uitlezen sensoren] -->|Sensor waarde| P3[3.0 Verwerken van data]
  P3 -->|Data| P2[2.0 Communiceren met cloud]
  P3 -->|Lichtsterkte data| P4[4.0 Aansturen lichten]
  P3 -->|Sensor data| P5[5.0 Communiceren met display]
  P2 -->|Historische gemiddelden| P5
```
