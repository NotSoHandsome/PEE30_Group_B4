# PEE30_Group_B4
Code repository voor de slimme fiets

Voorstel voor lib/buffer.py en lib/Communication.py

Waarom
- Niemand stuurde de buffer door zodra er weer verbinding was: peek() en remove_first() werden
  nergens aangeroepen.
- Gebufferde metingen kregen bij aankomst in ThingsBoard de tijd van aankomst, dus de rit
  stond op een enkel tijdstip.
- add(), peek() en remove_first() lazen en schreven het hele bestand (500 records), wat tijd
  en geheugen kostte terwijl de hartslagmeting moet doorlopen.

Wat er veranderd is
- buffer.py: alleen achteraan toevoegen, en een leespositie (telemetry.pos) onthouden. Elk
  record bevat nu ook de tijd (t), time.ticks_ms() (ms) en een opstartnummer (b).
  add(data, t=0) heeft een extra, optionele parameter. De andere functienamen zijn gelijk.
- Communication.py: send_data() kiest in de volgorde WiFi, dan BLE, dan buffer. Nieuw zijn
  sync_tijd() (NTP), nu_epoch_s(), tijd_gesynchroniseerd() en flush(maximaal=1), dat de
  buffer met de juiste tijd doorstuurt: {"ts": <ms sinds 1970>, "values": {...}}.
  Is de klok bij het opslaan niet gesynchroniseerd, dan wordt de tijd achteraf berekend uit
  de leeftijd van het record (alleen binnen dezelfde opstart). Anders gaat het zonder ts.

Let op
- Op BLE wordt hetzelfde bericht met "ts" verstuurd. Controleer of de telefoon-app dat
  doorgeeft aan ThingsBoard.
- sync_tijd() heeft internet nodig. Zonder WiFi blijft de klok ongesynchroniseerd.
- De imports in Communication.py en Main.py zijn platte namen (ble, Cloud, buffer), passend bij
  de bestanden in :lib op het bord. 'import cloud' vindt Cloud.py niet (hoofdlettergevoelig) en
  'import lib.ble' maakt een tweede kopie van de module.

Getest op de computer met nagebootste BLE/WiFi (offline opslaan, doorsturen in volgorde,
tijdstempels, herstart, volle buffer, kapotte regel); niet op de ESP32.

Samengevoegd met de cloud-uitbreiding (WiFi > BLE > buffer)
- Main.py: de communicatie uit de sensor-versie is vervangen door: versturen, onderhoud en
  buffer leegsturen (zie Communication.py). Versturen gebeurt elke 2 s als er wifi of BLE is
  (VERSTUUR_INTERVAL_MS) en elke 15 s in het buffer (BUFFER_INTERVAL_MS). RPC-opdrachten van
  ThingsBoard en de telefoon: getStatus en setInterval.
- Telemetrie-keys (bouw_meting): speed (km/h), cadence (rpm), distance (km sinds opstarten),
  rideTime (minuten rijden sinds opstarten), heartrate (bpm, alleen met vinger en stabiele
  hartslag), temperature, humidity. Extra: lux, donker, rem, vinger, spo2.
  Niet verstuurd, want er is geen sensor voor: vo2max en windSpeed.
- ble.py: opnieuw geschreven. Event 21 is in MicroPython MTU_EXCHANGED (geen subscribe), dus
  'klaar' betekent nu 'verbonden'. Berichten gaan in stukjes die in de MTU passen, elk bericht
  eindigt op een nieuwe regel. Commando's komen in een wachtrij en worden in de hoofdlus
  afgehandeld met ble.check(); het antwoord is {"method": ..., "result": ...}.
- Cloud.py: import van Wifi_secrets, time-out op publish, 30 s tussen herverbindpogingen
  (gerekend vanaf het einde van de poging) en een keepalive-ping in check().
- heart_rate.py: Hartslag.gat(ms) toegevoegd. Main.py riep die aan na een blokkade van meer
  dan 320 ms, maar de methode bestond niet, dus het programma stopte met een AttributeError.
- Communication.flush(maximaal, wifi=True): met wifi=False alleen BLE (Main.py doet dat zolang
  er een vinger op de sensor ligt).

Getest op de computer met nagebootste sensoren, BLE en MQTT (zie boven); niet op de ESP32.