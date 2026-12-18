import json
import os
from datetime import datetime, timezone
import boto3
import paho.mqtt.client as mqtt
import psycopg2

MQTT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "telemetry/warehouse1/+/metrics")
PG_HOST = os.getenv("PG_HOST", "127.0.0.1")
PG_DB = os.getenv("PG_DB", "battery_telemetry")
PG_USER = os.getenv("PG_USER", "gc_admin")
PG_PASS = os.getenv("PG_PASS", "change_me_in_prod")
S3_BUCKET = os.getenv("S3_BUCKET", "gc-battery-telemetry-872138775318-aps1")
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")

s3 = boto3.client("s3", region_name=AWS_REGION)

def get_pg_conn():
    return psycopg2.connect(host=PG_HOST, dbname=PG_DB, user=PG_USER, password=PG_PASS)

def init_db():
    with get_pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS battery_telemetry (
                    id SERIAL PRIMARY KEY,
                    vehicle_id VARCHAR(64) NOT NULL,
                    soc_pct NUMERIC(5,2) NOT NULL,
                    temp_c NUMERIC(5,2) NOT NULL,
                    voltage_v NUMERIC(6,2) NOT NULL,
                    recorded_at TIMESTAMPTZ NOT NULL,
                    ingested_at TIMESTAMPTZ DEFAULT NOW()
                );
            """)
        conn.commit()

def on_connect(client, userdata, flags, reason_code, properties):
    print(f"[MQTT] Connected (rc={reason_code}), subscribing to {MQTT_TOPIC}", flush=True)
    client.subscribe(MQTT_TOPIC, qos=1)

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        vehicle_id = payload["vehicle_id"]
        soc = float(payload["soc_pct"])
        temp = float(payload["temp_c"])
        voltage = float(payload["voltage_v"])
        ts = payload.get("timestamp") or datetime.now(timezone.utc).isoformat()

        with get_pg_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO battery_telemetry (vehicle_id, soc_pct, temp_c, voltage_v, recorded_at)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (vehicle_id, soc, temp, voltage, ts),
                )
            conn.commit()

        key = f"raw/warehouse1/{vehicle_id}/{datetime.now(timezone.utc).strftime('%Y/%m/%d/%H%M%S%f')}.json"
        s3.put_object(Bucket=S3_BUCKET, Key=key, Body=json.dumps(payload).encode("utf-8"))
        print(f"[INGESTED] {vehicle_id} soc={soc}% temp={temp}C volt={voltage}V -> s3://{S3_BUCKET}/{key}", flush=True)
    except Exception as exc:
        print(f"[ERROR] Failed processing message: {exc}", flush=True)

init_db()
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gc-telemetry-worker")
client.on_connect = on_connect
client.on_message = on_message
client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
client.loop_forever()
