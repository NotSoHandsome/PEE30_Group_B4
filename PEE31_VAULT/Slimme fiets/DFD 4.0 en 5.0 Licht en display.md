---
title: DFD 4.0 en 5.0 Licht en display
tags:
  - pee30
  - dfd
---

# 4.0 Aansturen lichten

- **4.1 Koplampstatus:** AAN onder 40 lux, UIT boven 80 lux, daartussen gelijk (instelbaar via het servicemenu).
- **4.2 Achterlicht/remlicht:** knipperen als Rem = 1 (schakelaar aan = hard remmen); anders AAN/UIT op basis van licht.
- **4.3 Lampaansturing:** statussen omzetten naar stuursignalen (spanning, PWM).

# 5.0 Communiceren met display

- **5.1 Formatteren:** afronden en eenheden toevoegen.
- **5.2 Waarschuwingen:** hoge hartslag, en snelheid hoger of lager dan de historische gemiddelden uit D5. Bandendruk is vervallen en uit de PSPEC gehaald (2 januari 2027).
- **5.3 Schermweergave:** waarschuwingen krijgen voorrang en worden groot getoond; overige ritdata op vaste plekken.

# Data dictionary

| Datastroom | Type |
|---|---|
| Lichtsterkte data | lux |
| Rem data | 0/1 |
| Voorlicht status | AAN/UIT |
| Achterlicht status | UIT/AAN/KNIPPER |
| Lamp | spanning, PWM |
| Sensor data, geformatteerde ritdata, waarschuwingen | tekst |
| Display | videosignaal |
