import hmac, json, os
from typing import Literal
import psycopg, redis
from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.responses import FileResponse
from prometheus_client import Counter, Gauge, generate_latest
from pydantic import BaseModel, Field

app = FastAPI()
queue = redis.Redis(host="redis")
ACCEPTED = Counter("events_accepted", "Events accepted")
BACKLOG = Gauge("queue_backlog", "Batches waiting")
BACKLOG.set_function(lambda: queue.llen("events"))

def query(sql, args=()):
    with psycopg.connect(os.environ["DB_URL"]) as db:
        return db.execute(sql, args).fetchall()

def site(x_site: str = Header(), x_gateway_key: str = Header("")):
    if not hmac.compare_digest(x_gateway_key.encode(), os.environ["GATEWAY_KEY"].encode()):
        raise HTTPException(403, "not from gateway")
    if not query("SELECT 1 FROM sites WHERE name=%s AND active", (x_site,)):
        raise HTTPException(403, "site not registered")
    return x_site

class Event(BaseModel):
    id: str = Field(max_length=64)
    ts: float
    kind: Literal["auth_fail", "fw_drop"]
    ip: str = Field(max_length=45)
    port: int = Field(0, ge=0, le=65535)

DEAD = Gauge("dead_batches", "Batches that failed processing")
DEAD.set_function(lambda: queue.llen("dead"))

@app.post("/events", status_code=202)
def ingest(events: list[Event], name: str = Depends(site)):
    if events:
        queue.lpush("events", json.dumps({"site": name, "events": [e.model_dump() for e in events]}))
        ACCEPTED.inc(len(events))
    return {"accepted": len(events)}

@app.get("/alerts")
def alerts(name: str = Depends(site)):
    rows = query("SELECT ts,type,ip FROM alerts WHERE site=%s ORDER BY ts DESC LIMIT 100", (name,))
    return [{"ts": t, "type": k, "ip": i} for t, k, i in rows]

@app.get("/")
def dashboard(name: str = Depends(site)):
    return FileResponse("dashboard.html")

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type="text/plain")
