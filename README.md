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
- Communication.py: send_data() werkt als eerst (BLE, dan WiFi, dan buffer). Nieuw zijn
  sync_tijd() (NTP), nu_epoch_s(), tijd_gesynchroniseerd() en flush(maximaal=1), dat de
  buffer met de juiste tijd doorstuurt: {"ts": <ms sinds 1970>, "values": {...}}.
  Is de klok bij het opslaan niet gesynchroniseerd, dan wordt de tijd achteraf berekend uit
  de leeftijd van het record (alleen binnen dezelfde opstart). Anders gaat het zonder ts.

Let op
- Op BLE wordt hetzelfde bericht met "ts" verstuurd. Controleer of de telefoon-app dat
  doorgeeft aan ThingsBoard.
- sync_tijd() heeft internet nodig. Zonder WiFi blijft de klok ongesynchroniseerd.
- De imports in Communication.py (lib.ble, cloud, lib.buffer) heb ik niet veranderd. Het
  bestand heet Cloud.py, de import is cloud.

Getest op de computer met nagebootste BLE/WiFi (offline opslaan, doorsturen in volgorde,
tijdstempels, herstart, volle buffer, kapotte regel); niet op de ESP32.
