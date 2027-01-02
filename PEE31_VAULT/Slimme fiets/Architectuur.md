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

## Control flow (op Miro, definitief sinds 2 januari 2027)

Op Miro: 6.0 Besturing in DFD 0 (niveau 1) en het frame "CSPEC 6.0 en waarheidstabel 2.2" links daarvan.

Control proces 6.0 Besturing (gestippeld). In: Service-opdracht (USB). Uit: Servicestand aan/uit naar 1.5, Communicatie aan/uit naar 2.1 en 2.3 (in de servicestand wordt niets opgeslagen of verstuurd).

```mermaid
stateDiagram-v2
  [*] --> Meten
  Meten --> Kalibreren: Enter via USB / Servicestand = aan, Communicatie = uit
  Kalibreren --> Meten: start of 5 min geen invoer / Servicestand = uit, Communicatie = aan
```

| 2.2: WiFi/ThingsBoard verbonden | BLE verbonden | Kanaal |
|---|---|---|
| ja | ja | WiFi |
| ja | nee | WiFi |
| nee | ja | BLE |
| nee | nee | buffer D1 |

## DFD niveau 1
```mermaid
graph LR
  P1[1.0 Uitlezen sensoren] -->|Sensor waarde| P3[3.0 Verwerken van data]
  P3 -->|Data| P2[2.0 Communiceren met cloud]
  P3 -->|Lichtsterkte data| P4[4.0 Aansturen lichten]
  P3 -->|Sensor data| P5[5.0 Communiceren met display]
  P2 -->|Historische gemiddelden| P5
```
