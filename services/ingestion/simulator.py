import json
import os
import random
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

MQTT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
VEHICLES = ["veh-01", "veh-02", "veh-03"]

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gc-battery-sim")
client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
client.loop_start()

try:
    for i in range(10):
        for v in VEHICLES:
            topic = f"telemetry/warehouse1/{v}/metrics"
            data = {
                "vehicle_id": v,
                "soc_pct": round(random.uniform(35.0, 99.0), 2),
                "temp_c": round(random.uniform(24.0, 44.0), 2),
                "voltage_v": round(random.uniform(46.5, 52.4), 2),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            client.publish(topic, json.dumps(data), qos=1)
            print(f"[PUB] {topic} -> {data}", flush=True)
        time.sleep(1)
finally:
    client.loop_stop()
    client.disconnect()
