# SmartWorkshop – MQTT-Demo

Eine kleine, vollständig lauffähige MQTT-Demo zum Unterrichten der Kernkonzepte.
Ein simulierter **Maschinen-Sensor** (Publisher) und ein **Dashboard** (Subscriber)
kommunizieren über einen **Mosquitto-Broker**. Alle Beispiele sind gegen einen echten
Broker getestet (paho-mqtt 2.1, Mosquitto 2).

## Inhalt

| Datei | Zweck |
|-------|-------|
| `docker-compose.yml` | startet den Mosquitto-Broker |
| `mosquitto.conf` | Broker-Konfiguration (inkl. Hinweisen zu Auth/TLS) |
| `werkstatt_sensor.py` | Publisher: Maschine sendet Status + Temperatur |
| `werkstatt_dashboard.py` | Subscriber: hört die ganze Werkstatt mit |
| `requirements.txt` | Python-Abhängigkeit (`paho-mqtt`) |

## Voraussetzungen

- Docker + Docker Compose (für den Broker)
- Python 3.9+ mit `pip install -r requirements.txt`

> Kein Docker zur Hand? Du kannst `mosquitto` auch nativ installieren
> (`apt install mosquitto`) oder zum schnellen Ausprobieren einen öffentlichen
> Test-Broker verwenden – dazu in beiden Skripten `BROKER_HOST = "test.mosquitto.org"`
> setzen. **Niemals echte/sensible Daten an öffentliche Broker senden.**

## Schnellstart

In drei Terminals:

**Terminal 1 – Broker starten**
```bash
docker compose up
```

**Terminal 2 – Sensor starten**
```bash
pip install -r requirements.txt
python3 werkstatt_sensor.py
```

**Terminal 3 – Dashboard starten**
```bash
python3 werkstatt_dashboard.py
```

Du siehst, wie der Sensor Temperaturwerte sendet und das Dashboard sie empfängt –
ohne dass beide voneinander wissen. Sie kennen nur den Broker.

## Die Experimente (das Herzstück für den Unterricht)

Jedes Experiment macht **ein** MQTT-Konzept sichtbar. Ideal als Live-Demo oder
als Aufgabenstellung für die Schüler ("Was beobachtest du? Warum?").

### 1. Entkopplung (Publish/Subscribe)
Starte den Sensor **ohne** Dashboard. Er sendet munter weiter – ein Publisher
braucht keine Empfänger. Starte dann mehrere Dashboards gleichzeitig: alle
bekommen dieselben Nachrichten (Fan-out durch den Broker).

### 2. Retained Message
Lass den Sensor laufen, beende dann das Dashboard und starte es neu.
**Beobachtung:** Sofort beim Verbinden erscheint die `status: online`-Meldung,
markiert mit `[RETAINED]` – obwohl der Sensor sie längst gesendet hat.
Der Broker speichert die *letzte* retained Nachricht pro Topic und liefert sie
jedem neuen Abonnenten aus. Die laufenden Temperaturwerte (ohne retain)
erscheinen dagegen **nicht** rückwirkend.

### 3. Wildcard-Abo
Das Dashboard abonniert `werkstatt/#`. Ändere es testweise auf
`werkstatt/maschine1/temperatur` (nur Werte) oder `werkstatt/+/status`
(Status aller Maschinen). So wird der Unterschied zwischen `#` (mehrere Ebenen)
und `+` (genau eine Ebene) greifbar.

### 4. Last Will & Testament – der wichtigste Aha-Moment
Beende den Sensor auf **zwei Arten** und vergleiche:

- **Sauber (Strg + C):** Der Sensor meldet sich selbst ab und publiziert
  kontrolliert `status: offline`.
- **Absturz simulieren:** In einem weiteren Terminal die Prozess-ID suchen
  (`ps aux | grep werkstatt_sensor`) und hart abschießen:
  ```bash
  kill -9 <PID>
  ```
  Jetzt sendet der Sensor **nichts** mehr. Nach Ablauf des Keep-Alive
  (≈ `KEEPALIVE` × 1,5, also gut 20 s) bemerkt der Broker den toten Client und
  publiziert **stellvertretend** das hinterlegte Last Will `status: offline`.

Das ist die Antwort auf die Frage "Woher weiß das System, dass eine Maschine
ausgefallen ist, wenn sie sich nicht mehr melden kann?"

### 5. QoS sichtbar machen
Das Dashboard zeigt pro Nachricht die QoS an. Setze im Sensor beim Publish
`qos=0` und beim Dashboard im `subscribe` `qos=2`. **Beobachtung:** Empfangen
wird trotzdem nur QoS 0 – die effektive QoS ist das **Minimum** beider Seiten
(Downgrade-Regel). Mit `mosquitto_sub -d` lässt sich der Handshake
(PUBLISH/PUBACK …) zusätzlich mitprotokollieren.

## Ohne Python: nur mit den Mosquitto-CLI-Tools

Für eine schnelle Demo ganz ohne Code – zwei Terminals:

```bash
# Terminal A: abonnieren (mit -v werden Topics mit angezeigt)
mosquitto_sub -h localhost -t "werkstatt/#" -v

# Terminal B: publizieren
mosquitto_pub -h localhost -t "werkstatt/maschine1/temperatur" -m "23.4"
mosquitto_pub -h localhost -t "werkstatt/maschine1/status" -m "online" -r   # -r = retained
```

## Visuell: MQTT Explorer

Für die Tafel/Beamer-Demo sehr empfehlenswert ist **MQTT Explorer**
(kostenlos, GUI). Auf `localhost:1883` verbinden – man sieht den kompletten
Topic-Baum live wachsen und kann Nachrichten anklicken. Sehr anschaulich,
um das Konzept "Topic-Hierarchie" zu vermitteln.

## Nächste Ausbaustufen (Ideen)

- Mehrere Maschinen (`maschine2`, `maschine3`) → zeigt Skalierung und Wildcards.
- Sicherheit aktivieren: Auth + TLS (siehe Kommentare in `mosquitto.conf`).
- Browser-Dashboard über den WebSockets-Listener (Port 9001).
- Brücke zu OPC UA / Sparkplug B als Vertiefung Richtung Industrie 4.0.
