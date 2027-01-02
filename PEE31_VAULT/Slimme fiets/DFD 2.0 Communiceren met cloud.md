---
title: DFD 2.0 Communiceren met cloud
tags:
  - pee30
  - dfd
---

# DFD 2.0 Communiceren met de cloud

Opslag: D1 buffer meetdata. Data wordt pas gewist na ontvangstbevestiging van de cloud.

- **2.1 Verzamelen meetdata:** berekende waarden + tijdstempel (ISO 8601) tot een meetpakket, naar D1.
- **2.2 Bepalen verbinding:** invoer Verbindingssignaal. WiFi indien beschikbaar, anders Bluetooth (BLE) met telefoon als reserve, anders geen verbinding.
- **2.3 Versturen meetdata:** zonder verbinding blijft data in D1, anders versturen.
- **2.4 Ontvangen kalibratie:** vervallen (2 januari 2027). Kalibratie gaat alleen via USB-C, zie DFD 1.5 in [[DFD 1.0 Uitlezen sensoren]].
