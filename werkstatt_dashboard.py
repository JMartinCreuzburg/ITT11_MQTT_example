#!/usr/bin/env python3
"""
SmartWorkshop - Dashboard (MQTT Subscriber)
===========================================

Hört die gesamte Werkstatt mit und gibt jede Nachricht aus. Demonstriert:

  * Wildcard-Abo (#)     -> ein Abo für alle Topics unterhalb von "werkstatt"
  * Retained Message     -> beim Start kommt SOFORT der letzte Status an
  * retain-/QoS-Flag      -> wir lesen die Metadaten jeder Nachricht aus

Tipp für den Unterricht: Starte dieses Dashboard ERST, NACHDEM der Sensor
schon lief. Du bekommst dann sofort die retained "online/offline"-Meldung,
obwohl der Sensor sie längst gesendet hat -> Aha-Effekt "Retained Message".

Verwendet paho-mqtt 2.x mit der aktuellen Callback-API (VERSION2).
"""

import paho.mqtt.client as mqtt

# --- Konfiguration ----------------------------------------------------------
BROKER_HOST = "localhost"
BROKER_PORT = 1883
CLIENT_ID = "werkstatt-dashboard"

# '#' ist das Multi-Level-Wildcard: alles unterhalb von "werkstatt".
# (Wildcards sind NUR beim Abonnieren erlaubt, nie beim Publizieren!)
TOPIC_FILTER = "werkstatt/#"


# --- Callbacks (neue paho 2.x Signatur, VERSION2) ---------------------------
def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        print(f"[Dashboard] Verbindung fehlgeschlagen: {reason_code}")
        return
    print(f"[Dashboard] Verbunden. Abonniere '{TOPIC_FILTER}' ...")
    # QoS 1 für das Abo. Effektive QoS = min(Publish-QoS, Abo-QoS).
    client.subscribe(TOPIC_FILTER, qos=1)


def on_subscribe(client, userdata, mid, reason_code_list, properties):
    # reason_code_list enthält pro Topic-Filter die vom Broker gewährte QoS.
    print(f"[Dashboard] Abo bestätigt, gewährte QoS: {reason_code_list}")


def on_message(client, userdata, message):
    """Wird für JEDE eingehende Nachricht aufgerufen."""
    payload = message.payload.decode("utf-8", errors="replace")
    # message.retain zeigt, ob diese Nachricht eine gespeicherte (retained)
    # Nachricht war -- typisch beim allerersten Empfang nach dem Verbinden.
    marker = " [RETAINED]" if message.retain else ""
    print(f"[Dashboard] {message.topic} (QoS {message.qos}){marker}: {payload}")


# --- Client einrichten und laufen lassen ------------------------------------
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=CLIENT_ID)
client.on_connect = on_connect
client.on_subscribe = on_subscribe
client.on_message = on_message

client.connect(BROKER_HOST, BROKER_PORT, keepalive=30)

print("[Dashboard] Lausche... (Strg+C zum Beenden)")
try:
    client.loop_forever()   # blockiert und verarbeitet Nachrichten
except KeyboardInterrupt:
    print("\n[Dashboard] Beende.")
    client.disconnect()
