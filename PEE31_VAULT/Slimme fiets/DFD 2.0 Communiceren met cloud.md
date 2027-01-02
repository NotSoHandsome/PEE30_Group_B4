---
title: DFD 2.0 Communiceren met cloud
tags:
  - pee30
  - dfd
---

# DFD 2.0 Communiceren met de cloud

Opslag: D1 buffer meetdata. Een meting wordt pas gewist nadat hij verstuurd is (wifi: MQTT qos 1, BLE: geen bevestiging).

- **2.1 Verzamelen meetdata:** alleen als Communicatie aan/uit = aan (in de servicestand wordt niets opgeslagen); berekende waarden + tijdstempel (ISO 8601) tot een meetpakket, naar D1.
- **2.2 Bepalen verbinding:** invoer Verbindingssignaal. WiFi indien beschikbaar, anders Bluetooth (BLE) met telefoon als reserve, anders geen verbinding.
- **2.3 Versturen meetdata:** alleen als Communicatie aan/uit = aan. Zonder verbinding blijft data in D1, anders versturen.
- **2.4 Ontvangen kalibratie:** vervallen (2 januari 2027). Kalibratie gaat alleen via USB-C, zie DFD 1.5 in [[DFD 1.0 Uitlezen sensoren]].
