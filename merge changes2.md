diff --git a/Main.py b/Main.py
--- a/Main.py	2027-01-01 13:00:01.289607264 +0000
+++ b/Main.py	2027-01-01 13:00:01.295931469 +0000
@@ -16,6 +16,11 @@
 mpremote connect auto ls
 '''
 
+'''
+Eenmalig: MQTT-bibliotheek op de ESP32 zetten (de ESP32 moet dan op wifi zitten)
+mpremote connect auto mip install umqtt.simple
+'''
+
 from machine import Pin, I2C
 import time
 import bme280_float as bme280
@@ -24,12 +29,13 @@
 from filters import Gemiddelde, Hysterese, Debounce, PulsMeter
 from kalibratie import Kalibratie, UsbOpdrachten
 
-# Communicatie: BLE, WiFi/ThingsBoard en de offline buffer (lib/Communication.py)
+# Communicatie: wifi/ThingsBoard, BLE en de offline buffer (lib/Communication.py).
+# Prioriteit: wifi > BLE > buffer. Let op: platte importnamen, zie Communication.py.
 try:
+    import Cloud
+    import ble
+    import buffer
     import Communication
-    import cloud
-    import lib.ble as ble
-    import lib.buffer as buffer
     COMM = True
 except ImportError as e:
     print("Communicatie niet beschikbaar, alleen meten:", e)
@@ -39,9 +45,15 @@
 SLOW_INTERVAL_MS = 250      # BME280, BH1750, snelheid, cadans en rem
 SENSOR_HERSTEL_MS = 5000    # na een I2C-fout zo vaak opnieuw proberen
 LIVE_INTERVAL_MS = 1000     # LIVE-uitvoer voor de servicemonteur
-VERSTUUR_INTERVAL_MS = 15000  # zo vaak een meting versturen (15 s: een rit van 2 uur past in de buffer van 500)
-COMM_ONDERHOUD_MS = 1000    # zo vaak de verbinding onderhouden en de buffer leegsturen
-FLUSH_PER_RONDE = 1         # zoveel gebufferde metingen per keer alsnog versturen
+CLOUD_AAN = True            # wifi/MQTT (ThingsBoard) gebruiken
+BLE_AAN = True              # BLE gebruiken (de telefoon-app stuurt het door naar MQTT)
+VERSTUUR_INTERVAL_MS = 2000   # zo vaak een meting versturen als er wifi of BLE is (ook met RPC setInterval)
+BUFFER_INTERVAL_MS = 15000  # zonder verbinding: zo vaak een meting in het buffer (15 s: een rit van 2 uur past in de 500)
+COMM_ONDERHOUD_MS = 1000    # zo vaak de verbinding onderhouden, commando's afhandelen en de buffer leegsturen
+FLUSH_PER_RONDE = 1         # zoveel gebufferde metingen per keer alsnog versturen via BLE
+FLUSH_PER_RONDE_WIFI = 5    # idem via wifi (alleen als er geen vinger op de hartslagsensor ligt)
+RIT_MIN_KMH = 0.5           # boven deze snelheid telt de tijd mee voor rideTime
+VERSTUUR_MAX_S = 30         # grootste interval dat de RPC setInterval toestaat
 BLOKKADE_MS = 320           # blokkeert een actie langer, dan zijn er hartslag-samples verloren (FIFO = 32 samples)
 LANGE_BLOKKADE_MS = 2000    # langer dan dit: de hartslag helemaal opnieuw beginnen
 HR_PRINT_MS = 100           # hartslag-diagnose in Teleplot
@@ -87,34 +99,72 @@
 
 
 
-def comm_sync():
-    f = getattr(Communication, "sync_tijd", None)     # bestaat pas in de nieuwe Communication.py
-    if f:
-        f()
-
-
-def comm_flush():
-    f = getattr(Communication, "flush", None)         # bestaat pas in de nieuwe Communication.py
-    if f:
-        f(FLUSH_PER_RONDE)
+def rpc_handler(method, params):
+    """Opdrachten van ThingsBoard (RPC) en van de telefoon (BLE). Draait in de hoofdlus
+    (vanuit Cloud.check() en ble.check()). Geeft een dict terug als antwoord."""
+    global verstuur_interval_ms
+    if method == "getStatus":
+        return {
+            "ok": True,
+            "kanaal": Communication.active_channel(),
+            "wifi": Cloud.wifi_connected(),
+            "mqtt": Cloud.is_connected(),
+            "ble": ble.is_ready(),
+            "buffer": buffer.count(),
+            "tijd_ok": Communication.tijd_gesynchroniseerd(),
+            "interval_s": verstuur_interval_ms // 1000,
+            "fs": round(fs_gemeten),
+            "uptime_s": time.ticks_ms() // 1000,
+            "sensoren": {"bme": bme is not None, "lux": lux_klaar, "max": sensor is not None},
+        }
+    if method == "setInterval":
+        try:
+            sec = int(params)
+        except (ValueError, TypeError):
+            return {"ok": False, "error": "geen geheel getal"}
+        if not (1 <= sec <= VERSTUUR_MAX_S):
+            return {"ok": False, "error": "interval moet 1..%d s zijn" % VERSTUUR_MAX_S}
+        verstuur_interval_ms = sec * 1000
+        return {"ok": True, "interval_s": sec}
+    return {"ok": False, "error": "onbekende methode: " + str(method)}
+
+
+def na_verbinden():
+    """Eenmalig na elke (her)verbinding met ThingsBoard."""
+    if not Communication.tijd_gesynchroniseerd():
+        Communication.sync_tijd()
+    Cloud.send_attributes({
+        "wielomtrek_m": kal.wielomtrek,
+        "magneten_trapas": kal.magneten,
+        "sample_rate_hz": FS,
+    })
 
 
 def start_communicatie():
     """BLE aanzetten en verbinden met ThingsBoard. Dit kan tot 15 s duren, daarom
     gebeurt het voordat de sensoren starten."""
+    global BLE_AAN, CLOUD_AAN, was_wifi_ok
     if not COMM:
+        BLE_AAN = CLOUD_AAN = False
         return
-    try:
-        ble.init()
-    except Exception as e:
-        print("BLE starten mislukt:", e)
-    try:
-        if cloud.connect():
-            comm_sync()
-    except Exception as e:
-        print("Verbinden met ThingsBoard mislukt:", e)
+    if BLE_AAN:
+        try:
+            ble.init(rpc_handler)
+        except Exception as e:
+            print("BLE starten mislukt:", e)
+            BLE_AAN = False
+    if CLOUD_AAN:
+        try:
+            if Cloud.connect(rpc_handler):
+                na_verbinden()
+                was_wifi_ok = True
+        except Exception as e:
+            print("Verbinden met ThingsBoard mislukt:", e)
 
 
+verstuur_interval_ms = VERSTUUR_INTERVAL_MS
+fs_gemeten = 0                  # wordt in de hoofdlus bijgewerkt (voor getStatus)
+was_wifi_ok = False
 start_communicatie()
 
 # --- I2C ---
@@ -247,6 +297,7 @@
 snelheid = 0.0
 cadans = 0.0
 remt = 0
+rit_ms = 0                  # tijd dat de fiets rijdt (snelheid boven RIT_MIN_KMH), voor rideTime
 
 
 def fm(x, fmt):
@@ -266,22 +317,26 @@
 
 
 def bouw_meting():
-    """De meting die naar ThingsBoard gaat. Korte namen, zodat het bericht binnen de
-    182 tekens blijft die BLE aankan. Ongeldige waardes worden weggelaten."""
+    """De meting die naar ThingsBoard gaat, met de keys van het dashboard:
+    speed, cadence, distance, rideTime, heartrate, temperature, humidity.
+    Extra keys: lux, donker, rem, vinger, spo2. Ongeldige waardes worden weggelaten.
+    Niet aanwezig: vo2max en windSpeed (daar is geen sensor of berekening voor)."""
     m = {}
     if temp is not None:
-        m["temp"] = round(temp, 1)
+        m["temperature"] = round(temp, 1)
     if vocht is not None:
-        m["vocht"] = round(vocht, 1)
+        m["humidity"] = round(vocht, 1)
     if lux is not None:
         m["lux"] = int(lux + 0.5)
         m["donker"] = 1 if donker else 0
-    m["snelheid"] = round(snelheid, 1)
-    m["cadans"] = int(cadans + 0.5)
+    m["speed"] = round(snelheid, 1)                                  # km/h
+    m["cadence"] = int(cadans + 0.5)                                 # rpm
+    m["distance"] = round(wiel.teller * kal.wielomtrek / 1000, 2)    # km sinds het opstarten
+    m["rideTime"] = round(rit_ms / 60000, 1)                         # minuten rijden sinds het opstarten
     m["rem"] = remt
     m["vinger"] = 1 if hart.finger else 0
     if hart.bpm:
-        m["bpm"] = hart.bpm
+        m["heartrate"] = hart.bpm                                    # bpm
     if spo2.spo2:
         m["spo2"] = spo2.spo2
     return m
@@ -312,7 +367,6 @@
 last_comm = now
 fs_t0 = now
 fs_n0 = 0
-fs_gemeten = 0
 ir = 0
 red = 0
 laatste_slag_nr = 0
@@ -367,6 +421,7 @@
 
     # 3. Overige sensoren, niet elke ronde
     if time.ticks_diff(now, last_slow) >= SLOW_INTERVAL_MS:
+        dt_slow = time.ticks_diff(now, last_slow)
         last_slow = now
 
         bme_data = lees_bme()
@@ -386,6 +441,10 @@
         # Snelheid uit de reed: omwentelingen per minuut -> km/u
         snelheid = snelheid_filter.update(wiel.per_minuut() * kal.wielomtrek * 0.06)
 
+        # Rijtijd: telt alleen als de fiets echt rijdt
+        if snelheid > RIT_MIN_KMH:
+            rit_ms += dt_slow
+
         # Cadans: pulsen per minuut gedeeld door het aantal magneten
         cadans = cadans_filter.update(trap.per_minuut() / kal.magneten)
 
@@ -420,9 +479,14 @@
         last_live = now
         print(meet_tekst())
 
-    # 3c. Communicatie: meting versturen, verbinding onderhouden, buffer leegsturen
-    if COMM:
-        if time.ticks_diff(now, last_send) >= VERSTUUR_INTERVAL_MS:
+    # 3c. Communicatie: wifi > BLE > buffer (de volgorde staat in Communication.py)
+    if COMM and (CLOUD_AAN or BLE_AAN):
+        wifi_ok = CLOUD_AAN and Cloud.is_connected()
+        online = wifi_ok or (BLE_AAN and ble.is_ready())
+
+        # Meting versturen. Zonder verbinding gaat het naar het buffer, dan liever minder vaak.
+        interval_ms = verstuur_interval_ms if online else BUFFER_INTERVAL_MS
+        if time.ticks_diff(now, last_send) >= interval_ms:
             last_send = now
             t0 = time.ticks_ms()
             try:
@@ -432,20 +496,30 @@
             na_blokkade(t0)
             if DEBUG_OVERIG:
                 print(f">buffer:{buffer.count()}")
-                print(f">verbinding:{2 if cloud.is_connected() else (1 if ble.is_ready() else 0)}")
+                print(f">verbinding:{2 if Cloud.is_connected() else (1 if BLE_AAN and ble.is_ready() else 0)}")
 
         if time.ticks_diff(now, last_comm) >= COMM_ONDERHOUD_MS:
             last_comm = now
             t0 = time.ticks_ms()
             try:
-                cloud.check()                        # RPC-berichten en keepalive
-                if not cloud.is_connected() and not hart.finger:
-                    # opnieuw verbinden duurt tot 15 s: alleen als er geen hartslag gemeten wordt
-                    if cloud.reconnect():
-                        comm_sync()
-                # BLE is snel; ThingsBoard kan blokkeren en wacht dus tot de vinger eraf is
-                if ble.is_ready() or (cloud.is_connected() and not hart.finger):
-                    comm_flush()
+                if CLOUD_AAN:
+                    Cloud.check()                    # RPC-berichten en keepalive (ping)
+                    if not Cloud.is_connected() and not hart.finger:
+                        # opnieuw verbinden duurt tot 5 s: alleen als er geen hartslag gemeten wordt
+                        Cloud.reconnect()
+                    wifi_nu = Cloud.is_connected()
+                    if wifi_nu and not was_wifi_ok:
+                        na_verbinden()               # NTP en attributen, ook blokkerend
+                    was_wifi_ok = wifi_nu
+                if BLE_AAN:
+                    ble.check()                      # commando's van de telefoon
+                # Oude metingen terugsturen. BLE is snel; ThingsBoard kan blokkeren en
+                # wacht dus tot de vinger eraf is.
+                if buffer.count() > 0:
+                    wifi_mag = CLOUD_AAN and not hart.finger
+                    Communication.flush(
+                        FLUSH_PER_RONDE_WIFI if (wifi_mag and Cloud.is_connected()) else FLUSH_PER_RONDE,
+                        wifi=wifi_mag)
             except Exception as e:
                 print("Communicatie onderhoud mislukt:", e)
             na_blokkade(t0)
diff --git a/README.md b/README.md
--- a/README.md	2027-01-01 13:00:01.409607267 +0000
+++ b/README.md	2027-01-01 13:00:01.415991887 +0000
@@ -15,7 +15,7 @@
 - buffer.py: alleen achteraan toevoegen, en een leespositie (telemetry.pos) onthouden. Elk
   record bevat nu ook de tijd (t), time.ticks_ms() (ms) en een opstartnummer (b).
   add(data, t=0) heeft een extra, optionele parameter. De andere functienamen zijn gelijk.
-- Communication.py: send_data() werkt als eerst (BLE, dan WiFi, dan buffer). Nieuw zijn
+- Communication.py: send_data() kiest in de volgorde WiFi, dan BLE, dan buffer. Nieuw zijn
   sync_tijd() (NTP), nu_epoch_s(), tijd_gesynchroniseerd() en flush(maximaal=1), dat de
   buffer met de juiste tijd doorstuurt: {"ts": <ms sinds 1970>, "values": {...}}.
   Is de klok bij het opslaan niet gesynchroniseerd, dan wordt de tijd achteraf berekend uit
@@ -25,8 +25,31 @@
 - Op BLE wordt hetzelfde bericht met "ts" verstuurd. Controleer of de telefoon-app dat
   doorgeeft aan ThingsBoard.
 - sync_tijd() heeft internet nodig. Zonder WiFi blijft de klok ongesynchroniseerd.
-- De imports in Communication.py (lib.ble, cloud, lib.buffer) heb ik niet veranderd. Het
-  bestand heet Cloud.py, de import is cloud.
+- De imports in Communication.py en Main.py zijn platte namen (ble, Cloud, buffer), passend bij
+  de bestanden in :lib op het bord. 'import cloud' vindt Cloud.py niet (hoofdlettergevoelig) en
+  'import lib.ble' maakt een tweede kopie van de module.
 
 Getest op de computer met nagebootste BLE/WiFi (offline opslaan, doorsturen in volgorde,
 tijdstempels, herstart, volle buffer, kapotte regel); niet op de ESP32.
+
+Samengevoegd met de cloud-uitbreiding (WiFi > BLE > buffer)
+- Main.py: de communicatie uit de sensor-versie is vervangen door: versturen, onderhoud en
+  buffer leegsturen (zie Communication.py). Versturen gebeurt elke 2 s als er wifi of BLE is
+  (VERSTUUR_INTERVAL_MS) en elke 15 s in het buffer (BUFFER_INTERVAL_MS). RPC-opdrachten van
+  ThingsBoard en de telefoon: getStatus en setInterval.
+- Telemetrie-keys (bouw_meting): speed (km/h), cadence (rpm), distance (km sinds opstarten),
+  rideTime (minuten rijden sinds opstarten), heartrate (bpm, alleen met vinger en stabiele
+  hartslag), temperature, humidity. Extra: lux, donker, rem, vinger, spo2.
+  Niet verstuurd, want er is geen sensor voor: vo2max en windSpeed.
+- ble.py: opnieuw geschreven. Event 21 is in MicroPython MTU_EXCHANGED (geen subscribe), dus
+  'klaar' betekent nu 'verbonden'. Berichten gaan in stukjes die in de MTU passen, elk bericht
+  eindigt op een nieuwe regel. Commando's komen in een wachtrij en worden in de hoofdlus
+  afgehandeld met ble.check(); het antwoord is {"method": ..., "result": ...}.
+- Cloud.py: import van Wifi_secrets, time-out op publish, 30 s tussen herverbindpogingen
+  (gerekend vanaf het einde van de poging) en een keepalive-ping in check().
+- heart_rate.py: Hartslag.gat(ms) toegevoegd. Main.py riep die aan na een blokkade van meer
+  dan 320 ms, maar de methode bestond niet, dus het programma stopte met een AttributeError.
+- Communication.flush(maximaal, wifi=True): met wifi=False alleen BLE (Main.py doet dat zolang
+  er een vinger op de sensor ligt).
+
+Getest op de computer met nagebootste sensoren, BLE en MQTT (zie boven); niet op de ESP32.
diff --git a/lib/Cloud.py b/lib/Cloud.py
--- a/lib/Cloud.py	2027-01-01 13:00:01.644054724 +0000
+++ b/lib/Cloud.py	2027-01-01 13:00:01.646313427 +0000
@@ -9,7 +9,7 @@
 import ubinascii
 
 from umqtt.simple import MQTTClient
-import secrets
+import Wifi_secrets as secrets
 
 
 # ThingsBoard topics
@@ -24,7 +24,11 @@
 _rpc_handler = None
 
 _last_attempt = 0
-RECONNECT_INTERVAL = 10
+_last_ping = 0
+RECONNECT_INTERVAL = 30     # s rust tussen twee pogingen (gerekend vanaf het EINDE van een poging)
+WIFI_RECONNECT_TIMEOUT = 5  # s wachten op wifi bij een herverbindpoging (blokkeert de hoofdlus!)
+PUBLISH_TIMEOUT_S = 5       # voorkomt dat een qos=1 publish eeuwig op een ack wacht
+PING_INTERVAL_MS = 30000    # keepalive is 60 s; umqtt.simple pingt niet zelf
 
 
 # ---------------- WIFI ----------------
@@ -108,6 +112,7 @@
     ).encode()
 
     try:
+        _client.sock.settimeout(PUBLISH_TIMEOUT_S)
         _client.publish(
             response_topic,
             json.dumps(reply),
@@ -119,13 +124,13 @@
 
 # ---------------- MQTT ----------------
 
-def connect(rpc_handler=None):
+def connect(rpc_handler=None, wifi_timeout=15):
 
-    global _client, _rpc_handler
+    global _client, _rpc_handler, _last_ping
 
     _rpc_handler = rpc_handler
 
-    if not wifi_connect():
+    if not wifi_connect(wifi_timeout):
         return False
 
     client_id = (
@@ -148,6 +153,8 @@
 
         _client.connect()
 
+        _last_ping = time.ticks_ms()
+
         _client.subscribe(TOPIC_RPC_REQUEST)
 
         print("Connected to ThingsBoard")
@@ -191,6 +198,10 @@
 
         payload = json.dumps(data)
 
+        # check_msg() zet de socket terug op 'blocking zonder time-out',
+        # dus de time-out moet voor elke publish opnieuw gezet worden
+        _client.sock.settimeout(PUBLISH_TIMEOUT_S)
+
         _client.publish(
             topic,
             payload,
@@ -212,7 +223,7 @@
 
 def check():
 
-    global _client
+    global _client, _last_ping
 
     if not is_connected():
         return False
@@ -221,6 +232,16 @@
 
         _client.check_msg()
 
+        # Stil op de lijn (bijvoorbeeld tussen twee metingen in een buffer-ronde):
+        # af en toe pingen, anders verbreekt de broker de verbinding na 60 s
+        now = time.ticks_ms()
+
+        if time.ticks_diff(now, _last_ping) >= PING_INTERVAL_MS:
+
+            _client.sock.settimeout(PUBLISH_TIMEOUT_S)
+            _client.ping()
+            _last_ping = now
+
         return True
 
     except OSError as e:
@@ -246,11 +267,15 @@
     if now - _last_attempt < RECONNECT_INTERVAL:
         return False
 
-    _last_attempt = now
-
     print("Attempting MQTT reconnection...")
 
-    return connect(_rpc_handler)
+    ok = connect(_rpc_handler, WIFI_RECONNECT_TIMEOUT)
+
+    # Pas NA de poging noteren: een mislukte poging blokkeert seconden,
+    # anders start de volgende poging meteen weer en staat de hoofdlus vast.
+    _last_attempt = time.time()
+
+    return ok
 
 
 # ---------------- DISCONNECT ----------------
diff --git a/lib/Communication.py b/lib/Communication.py
--- a/lib/Communication.py	2027-01-01 13:00:01.501607269 +0000
+++ b/lib/Communication.py	2027-01-01 13:00:01.506122819 +0000
@@ -1,11 +1,15 @@
 import time
-import lib.ble as ble
-import cloud
-import lib.buffer as buffer
+import ble
+import Cloud as cloud
+import buffer
 
-# Voor communicatie prioriteit: BLE > wifi > buffer. Als BLE of wifi beschikbaar is, wordt de
+# Voor communicatie prioriteit: wifi > BLE > buffer. Als wifi of BLE beschikbaar is, wordt de
 # data direct verzonden. Als dat niet lukt, wordt de data in een buffer opgeslagen voor later.
 # Met flush() wordt die buffer later alsnog verstuurd, met de juiste tijd van de meting.
+#
+# De imports zijn bewust platte namen (ble, Cloud, buffer), net als in Main.py: de bestanden
+# staan in :lib op het bord. 'import lib.ble' zou een tweede kopie van de module maken,
+# en 'import cloud' vindt Cloud.py niet (het bestandssysteem let op hoofdletters).
 
 # MicroPython op de ESP32 telt vanaf 1-1-2000, gewone Python vanaf 1-1-1970.
 _EPOCH_OFFSET = 946684800 if time.gmtime(0)[0] == 2000 else 0
@@ -36,16 +40,16 @@
 
 def send_data(data):
 
-    # Priority 1: BLE
-    if ble.is_ready():
+    # Priority 1: WiFi / MQTT
+    if cloud.is_connected():
 
-        if ble.send_telemetry(data):
+        if cloud.send_telemetry(data):
             return True
 
-    # Priority 2: WiFi / MQTT
-    if cloud.is_connected():
+    # Priority 2: BLE (via de telefoon)
+    if ble.is_ready():
 
-        if cloud.send_telemetry(data):
+        if ble.send_telemetry(data):
             return True
 
     # Priority 3: Offline buffer
@@ -54,6 +58,17 @@
     return False
 
 
+def active_channel():
+    """Het kanaal dat send_data() nu als eerste zou kiezen: "wifi", "ble" of "buffer"."""
+    if cloud.is_connected():
+        return "wifi"
+
+    if ble.is_ready():
+        return "ble"
+
+    return "buffer"
+
+
 def _tijdstempel_ms(record):
     """Tijd van een gebufferde meting in milliseconden sinds 1970, of None als die onbekend is."""
     if record.get("t"):
@@ -65,13 +80,14 @@
     return None
 
 
-def flush(maximaal=1):
+def flush(maximaal=1, wifi=True):
     """Stuurt het oudste deel van de buffer alsnog door zodra er verbinding is.
-    Geeft het aantal verstuurde records terug. Hou maximaal klein (1 of 2):
-    elke verzending kan even blokkeren."""
+    Geeft het aantal verstuurde records terug. Hou maximaal klein: elke verzending
+    via wifi kan even blokkeren. Met wifi=False wordt alleen BLE gebruikt (bijvoorbeeld
+    zolang er een vinger op de hartslagsensor ligt)."""
     verstuurd = 0
     while verstuurd < maximaal:
-        if not (ble.is_ready() or cloud.is_connected()):
+        if not (ble.is_ready() or (wifi and cloud.is_connected())):
             break
         record = buffer.peek()
         if record is None:
@@ -79,10 +95,10 @@
         ts = _tijdstempel_ms(record)
         bericht = {"ts": ts, "values": record["data"]} if ts else record["data"]
         ok = False
-        if ble.is_ready():
-            ok = ble.send_telemetry(bericht)
-        if not ok and cloud.is_connected():
+        if wifi and cloud.is_connected():
             ok = cloud.send_telemetry(bericht)
+        if not ok and ble.is_ready():
+            ok = ble.send_telemetry(bericht)
         if not ok:
             break
         buffer.remove_first()
diff --git a/lib/ble.py b/lib/ble.py
--- a/lib/ble.py	2027-01-01 13:00:01.754573092 +0000
+++ b/lib/ble.py	2027-01-01 13:00:01.756677808 +0000
@@ -1,10 +1,21 @@
 
 # ble.py
-# ESP32 BLE peripheral for Little Relay
+# ESP32 BLE peripheral (zoals de Nordic UART service):
+#   TX (notify)  = telemetrie en antwoorden naar de telefoon
+#   RX (write)   = commando's van de telefoon, JSON: {"method": "...", "params": ...}
+#
+# Wijzigingen t.o.v. de eerste versie:
+# - event 21 is in MicroPython _IRQ_MTU_EXCHANGED en geen "subscribe": MicroPython
+#   meldt een subscribe van de telefoon niet, dus "klaar" betekent nu: verbonden
+# - RX-buffer vergroot (standaard maar 20 bytes, commando's werden afgekapt)
+# - berichten worden in stukjes verstuurd die passen in de MTU van de telefoon
+#   en eindigen op een nieuwe regel ("\n"), zodat de app ze kan samenvoegen
+# - commando's worden niet meer in de BLE-callback uitgevoerd maar in een wachtrij
+#   gezet; de hoofdlus voert ze uit via check()
 
 import bluetooth
-import struct
 import json
+import time
 
 from micropython import const
 
@@ -13,7 +24,7 @@
 _IRQ_CENTRAL_CONNECT = const(1)
 _IRQ_CENTRAL_DISCONNECT = const(2)
 _IRQ_GATTS_WRITE = const(3)
-_IRQ_GATTS_SUBSCRIBE = const(21)
+_IRQ_MTU_EXCHANGED = const(21)
 
 
 # UUID definitions
@@ -48,18 +59,28 @@
 )
 
 
+DEVICE_NAME = "ESP32_BLE"
+
+DEFAULT_MTU = 23            # tot de telefoon een grotere MTU afspreekt
+READY_DELAY_MS = 1500       # tijd na verbinden voor de app om te abonneren
+RX_BUFFER_SIZE = 256        # grootste commando in bytes
+RX_QUEUE_MAX = 8            # max aantal wachtende commando's
+NOTIFY_RETRIES = 5          # pogingen per stukje als de zender vol zit
+
+
 # State
 _ble = bluetooth.BLE()
 
 _connections = set()
-_subscribed = set()
+_connect_ms = {}            # verbinding -> tijdstip van verbinden
+_mtu = {}                   # verbinding -> afgesproken MTU
 
 _rx_handle = None
 _tx_handle = None
 
+_rx_queue = []
 _command_handler = None
-
-DEVICE_NAME = "ESP32_BLE"
+_resync = False             # vorige verzending is halverwege mislukt
 
 
 # ---------------- INITIALIZATION ----------------
@@ -87,6 +108,9 @@
 
     _rx_handle, _tx_handle = handles[0]
 
+    # Standaard past er maar 20 bytes in een geschreven waarde
+    _ble.gatts_set_buffer(_rx_handle, RX_BUFFER_SIZE)
+
     advertise()
 
     print("BLE initialized")
@@ -101,13 +125,10 @@
     payload = bytearray()
 
     # General discoverable flags
-    payload.extend(struct.pack("BB", 2, 0x01))
-    payload.extend(struct.pack("B", 0x06))
+    payload.extend(bytes((2, 0x01, 0x06)))
 
     # Complete device name
-    payload.extend(
-        struct.pack("BB", len(name) + 1, 0x09)
-    )
+    payload.extend(bytes((len(name) + 1, 0x09)))
 
     payload.extend(name)
 
@@ -126,86 +147,146 @@
     return len(_connections) > 0
 
 
+def _ready_connections():
+
+    now = time.ticks_ms()
+
+    ready = []
+
+    for connection in _connections:
+
+        since = _connect_ms.get(connection, now)
+
+        if time.ticks_diff(now, since) >= READY_DELAY_MS:
+            ready.append(connection)
+
+    return ready
+
+
 def is_ready():
 
-    return len(_subscribed) > 0
+    # MicroPython meldt niet of de telefoon genotificeerd wil worden
+    # (geen subscribe-event). Verbonden + even wachten is het beste wat kan.
+    return len(_ready_connections()) > 0
+
+
+def mtu():
+
+    # Kleinste MTU van alle verbindingen (voor diagnose)
+    if not _mtu:
+        return DEFAULT_MTU
+
+    return min(_mtu.values())
 
 
 # ---------------- SEND TELEMETRY ----------------
 
+def _notify(connection, part):
+
+    for _ in range(NOTIFY_RETRIES):
+
+        try:
+            _ble.gatts_notify(connection, _tx_handle, part)
+            return True
+
+        except OSError:
+            time.sleep_ms(10)       # zender vol: even wachten
+
+    return False
+
+
 def send_telemetry(data):
 
-    if not is_ready():
+    global _resync
+
+    connections = _ready_connections()
+
+    if not connections:
         return False
 
     try:
+        payload = json.dumps(data).encode() + b"\n"
+    except Exception as e:
+        print("BLE send error:", e)
+        return False
 
-        payload = json.dumps(data).encode()
+    # Na een halve verzending eerst de regel afsluiten, anders plakt
+    # de app het rommelstuk vast aan dit bericht
+    if _resync:
+        payload = b"\n" + payload
 
-        # The phone must negotiate a sufficiently large
-        # BLE MTU for larger JSON messages.
-        if len(payload) > 182:
-            print("BLE payload too large:", len(payload))
-            return False
-
-        for connection in tuple(_subscribed):
-
-            try:
-                _ble.gatts_notify(
-                    connection,
-                    _tx_handle,
-                    payload
-                )
+    for connection in connections:
 
-            except OSError as e:
+        size = _mtu.get(connection, DEFAULT_MTU) - 3
 
-                print("BLE notification failed:", e)
-                return False
+        for i in range(0, len(payload), size):
 
-        return True
+            if not _notify(connection, payload[i:i + size]):
 
-    except Exception as e:
+                print("BLE notification failed")
+                _resync = True
 
-        print("BLE send error:", e)
+                return False
 
-        return False
+    _resync = False
+
+    return True
 
 
 # ---------------- RECEIVE COMMANDS ----------------
 
-def _receive_command(data):
+def _handle_command(raw):
+
+    method = None
 
     try:
 
-        command = json.loads(data)
+        command = json.loads(raw.decode())
 
         method = command.get("method")
         params = command.get("params")
 
         print("BLE command:", method, params)
 
-        if _command_handler:
+        result = None
 
-            result = _command_handler(
-                method,
-                params
-            )
+        if _command_handler:
+            result = _command_handler(method, params)
 
-            return result
+        if result is None:
+            result = {"ok": True}
 
-        return {"ok": True}
+        return method, result
 
     except Exception as e:
 
         print("BLE command error:", e)
 
-        return {
+        return method, {
             "ok": False,
             "error": str(e)
         }
 
 
+def check():
+    """Aanroepen in de hoofdlus. Voert ontvangen commando's uit en stuurt
+    het antwoord terug als {"method": ..., "result": ...}."""
+
+    while _rx_queue:
+
+        raw = _rx_queue.pop(0)
+
+        method, result = _handle_command(raw)
+
+        send_telemetry({
+            "method": method,
+            "result": result
+        })
+
+
 # ---------------- BLE EVENT HANDLER ----------------
+# Alleen administratie, geen zwaar werk: dit kan tussen twee willekeurige
+# regels van de hoofdlus uitgevoerd worden.
 
 def _irq_handler(event, data):
 
@@ -214,6 +295,8 @@
         connection, address_type, address = data
 
         _connections.add(connection)
+        _connect_ms[connection] = time.ticks_ms()
+        _mtu[connection] = DEFAULT_MTU
 
         print("BLE phone connected")
 
@@ -222,26 +305,21 @@
         connection, address_type, address = data
 
         _connections.discard(connection)
-        _subscribed.discard(connection)
+        _connect_ms.pop(connection, None)
+        _mtu.pop(connection, None)
 
         print("BLE phone disconnected")
 
         if not is_connected():
             advertise()
 
-    elif event == _IRQ_GATTS_SUBSCRIBE:
-
-        connection, value_handle, notify = data
+    elif event == _IRQ_MTU_EXCHANGED:
 
-        if value_handle == _tx_handle:
+        connection, new_mtu = data
 
-            if notify:
-                _subscribed.add(connection)
-                print("BLE notifications enabled")
+        _mtu[connection] = new_mtu
 
-            else:
-                _subscribed.discard(connection)
-                print("BLE notifications disabled")
+        print("BLE MTU:", new_mtu)
 
     elif event == _IRQ_GATTS_WRITE:
 
@@ -249,11 +327,12 @@
 
         if value_handle == _rx_handle:
 
-            received = _ble.gatts_read(_rx_handle)
-
-            result = _receive_command(received)
+            received = bytes(_ble.gatts_read(_rx_handle))
 
-            print("Command result:", result)
+            if len(_rx_queue) < RX_QUEUE_MAX:
+                _rx_queue.append(received)
+            else:
+                print("BLE command queue full: command dropped")
 
 
 # ---------------- DISCONNECT ----------------
@@ -268,4 +347,5 @@
             pass
 
     _connections.clear()
-    _subscribed.clear()
+    _connect_ms.clear()
+    _mtu.clear()
diff --git a/lib/heart_rate.py b/lib/heart_rate.py
--- a/lib/heart_rate.py	2027-01-01 13:00:01.849607277 +0000
+++ b/lib/heart_rate.py	2027-01-01 13:00:01.856051575 +0000
@@ -135,6 +135,13 @@
         self._afw_reeks = 0
         self._verd = []                   # uitslag van de laatste intervallen (0 = goed)
 
+    def gat(self, ms):
+        """Er zijn ms milliseconden aan samples verloren gegaan, bijvoorbeeld doordat het
+        versturen blokkeerde (Main.py: na_blokkade). De samplestand loopt door alsof die
+        samples er waren, zodat de slagintervallen (die uit het aantal samples volgen) kloppen."""
+        if ms > 0:
+            self.n += ms * self.fs // 1000
+
     def herstart(self):
         """Alles wissen, bijvoorbeeld na een I2C-fout. De vinger wordt opnieuw herkend."""
         self.finger = False