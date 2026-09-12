#!/usr/bin/env python3
"""
SmartWorkshop - Maschinen-Sensor (MQTT Publisher)
=================================================

Simuliert eine Werkstattmaschine, die ihren Status und Messwerte
per MQTT veröffentlicht. Das Skript demonstriert gezielt:

  * Publish/Subscribe     -> der Sensor kennt keine Empfänger
  * Retained Message      -> der letzte Status bleibt am Broker erhalten
  * Last Will & Testament  -> bei einem Absturz meldet der Broker "offline"
  * QoS 1                 -> garantierte Zustellung der Messwerte

Verwendet paho-mqtt 2.x mit der aktuellen Callback-API (VERSION2).
"""

import json
import random
import signal
import time
import paho.mqtt.client as mqtt

# --- Konfiguration ----------------------------------------------------------
BROKER_HOST = "localhost"      # bei dir z. B. die IP deiner Synology / des Pi
BROKER_PORT = 1883
CLIENT_ID = "werkstatt-sensor-1"

TOPIC_STATUS = "werkstatt/maschine1/status"        # online / offline
TOPIC_TEMP = "werkstatt/maschine1/temperatur"      # Messwerte
TOPIC_HUMIDITY = "werkstatt/maschine1/feuchtigkeit"   # Messwerte
KEEPALIVE = 15                                      # Sekunden (klein, damit LWT schnell greift)

# Flag, das die Hauptschleife sauber beendet (wird vom Signal-Handler gesetzt)
running = True


def stoppen(signum, frame):
    """Reagiert auf Strg+C (SIGINT) UND auf 'kill'/Docker-Stop (SIGTERM)."""
    global running
    running = False


signal.signal(signal.SIGINT, stoppen)
signal.signal(signal.SIGTERM, stoppen)


# --- Callbacks (neue paho 2.x Signatur, VERSION2) ---------------------------
def on_connect(client, userdata, flags, reason_code, properties):
    """Wird aufgerufen, sobald die CONNECT-Antwort des Brokers da ist."""
    if reason_code.is_failure:
        print(f"[Sensor] Verbindung fehlgeschlagen: {reason_code}")
        return
    print(f"[Sensor] Mit Broker verbunden ({BROKER_HOST}:{BROKER_PORT})")
    # Retained "online"-Meldung: jeder NEUE Subscriber erfährt sofort,
    # dass die Maschine läuft -- auch wenn er sich erst später verbindet.
    client.publish(TOPIC_STATUS, payload="online", qos=1, retain=True)


def on_publish(client, userdata, mid, reason_code, properties):
    """Hook für die PUBACK-Bestätigung einer QoS-1/2-Nachricht."""
    pass


# --- Client einrichten ------------------------------------------------------
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=CLIENT_ID)
client.on_connect = on_connect
client.on_publish = on_publish

# Last Will & Testament: MUSS vor connect() gesetzt werden.
# Trennt der Sensor die Verbindung UNSAUBER (Stromausfall, Netzabbruch,
# Keep-Alive-Timeout), publiziert der Broker stellvertretend "offline".
client.will_set(TOPIC_STATUS, payload="offline", qos=1, retain=True)

client.connect(BROKER_HOST, BROKER_PORT, keepalive=KEEPALIVE)
client.loop_start()   # Netzwerk-Loop im Hintergrund-Thread

# --- Hauptschleife: Messwerte senden ----------------------------------------
print("[Sensor] Sende Temperatur- und Feuchtigkeitswerte (Strg+C für sauberes Beenden)...")
while running:
    payload = json.dumps({
        "wert": round(random.uniform(21.0, 24.5), 1),
        "einheit": "C",
        "zeit": time.strftime("%H:%M:%S"),
    })

    payload_humidity = json.dumps({
        "wert": round(random.uniform(40.0, 60.0), 1),
        "einheit": "%",
        "zeit": time.strftime("%H:%M:%S"),
    })
    # QoS 1 = "at least once": garantierte Zustellung an den Broker
    client.publish(TOPIC_TEMP, payload=payload, qos=1, retain=False)
    client.publish(TOPIC_HUMIDITY, payload=payload_humidity, qos=1, retain=False)
    print(f"[Sensor] -> {TOPIC_TEMP}: {payload}")
    print(f"[Sensor] -> {TOPIC_HUMIDITY}: {payload_humidity}")
    # In kleinen Schritten warten, damit das Stop-Signal sofort greift
    for _ in range(20):
        if not running:
            break
        time.sleep(0.1)

# --- Sauberes Beenden -------------------------------------------------------
# Wir melden uns SELBST ab. Dadurch greift das Last Will NICHT -- wir
# setzen "offline" bewusst und kontrolliert.
print("\n[Sensor] Sauberes Beenden -> publiziere 'offline'")
info = client.publish(TOPIC_STATUS, payload="offline", qos=1, retain=True)
info.wait_for_publish(timeout=2)   # sicherstellen, dass es den Broker erreicht
client.loop_stop()
client.disconnect()
