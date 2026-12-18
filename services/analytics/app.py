import os
from fastapi import FastAPI, Header, HTTPException
import psycopg2

PG_HOST = os.getenv("PG_HOST", "127.0.0.1")
PG_DB = os.getenv("PG_DB", "battery_telemetry")
PG_USER = os.getenv("PG_USER", "gc_admin")
PG_PASS = os.getenv("PG_PASS", "change_me_in_prod")

app = FastAPI(title="GreenCubes Telemetry Analytics")

def get_conn():
    return psycopg2.connect(host=PG_HOST, dbname=PG_DB, user=PG_USER, password=PG_PASS)

@app.get("/health")
def health():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1;")
    return {"status": "ok", "service": "analytics"}

@app.get("/telemetry/latest")
def latest(limit: int = 10, x_user_role: str = Header(default="company_worker")):
    if x_user_role not in {"greencubes_admin", "company_admin", "company_worker"}:
        raise HTTPException(status_code=400, detail="Invalid role")
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, vehicle_id, soc_pct, temp_c, voltage_v, recorded_at
                FROM battery_telemetry
                ORDER BY id DESC
                LIMIT %s;
                """,
                (limit,),
            )
            rows = cur.fetchall()
    return [
        {
            "id": r[0],
            "vehicle_id": r[1],
            "soc_pct": float(r[2]),
            "temp_c": float(r[3]),
            "voltage_v": float(r[4]),
            "recorded_at": r[5].isoformat(),
        }
        for r in rows
    ]
