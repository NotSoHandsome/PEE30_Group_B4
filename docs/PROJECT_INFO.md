# Slimme fiets: projectinformatie

Overzicht van het Miro-bord en de code, opgesteld op 1 januari 2027.

- Miro-bord: https://miro.com/app/board/uXjVHlEQ1cA=/
- Cursusmateriaal PEE3: https://github.com/HR-ELEKTRO/pee3 (samengevat in de vault, lokale notitie `Cursus PEE3`)
- Opdracht: met temperatuur, cadans, snelheid, licht en hartslag is maximaal een 8 haalbaar; hoger vraagt extra parameters. Deadline video en verslag: week 2.8, zondag 23:59.

## Opbouw (DFD niveau 1)

1. Uitlezen sensoren
2. Communiceren met cloud
3. Verwerken van data
4. Aansturen lichten
5. Communiceren met display

Hardware: ESP32, BME280, BH1750, MAX30102, microswitch (rem), cadans- en snelheidssensor, 2,8" TFT (ILI9341).

## Wensen van de klant

- VO2Max berekenen
- Afstand en tijd bijhouden
- Coach via de cloud, kalibratie lokaal
- Display leesbaar en niet te vol
- Geen e-bike nodig

## Taken

| Naam | Detailontwerp | Overig |
|---|---|---|
| Jamie | uitlezen sensoren | sensor mounts, kalibratie via USB |
| Thije | communiceren met cloud | cloudserver en Bluetooth |
| Simon | verwerken van data | waardes in variabelen |
| Jort | lichten en display | |

## Aandachtspunten in de code

- `import cloud` past niet bij `lib/Cloud.py` (hoofdletter).
- `import secrets` past niet bij `lib/Wifi_secrets.py`.
- De uploadcommando's in `Main.py` missen `bme280_float.py` en `max30102/circular_buffer.py`.
- Code verstuurt eerst via BLE, PSPEC 2.2 zegt eerst WiFi.
- Nog niet in de code: lampen, display, VO2Max, afstand, tijd.

## Open punten in het ontwerp

- Drempel voor "hard remmen"; de remschakelaar geeft alleen aan/uit, PSPEC 4.2 rekent met kracht.
- Componentkeuze (Hall) en bestellijst (reedcontact) verschillen voor de snelheidssensor.
- Bandendrukwaarschuwing (gevraagd in de opdracht en PSPEC 5.2) zonder sensor.
- Hoe lang data bewaren, live of achteraf voor de coach, privacy per fietser.
