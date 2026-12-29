import json, os, time
import psycopg
from sklearn.ensemble import IsolationForest
from app import queue
from detect import detect, WINDOW

def alert(db, site, ts, kind, ip):
    if not db.execute("SELECT 1 FROM alerts WHERE site=%s AND type=%s AND ip=%s AND ts>%s",
                      (site, kind, ip, ts - WINDOW)).fetchone():
        db.execute("INSERT INTO alerts VALUES(%s,%s,%s,%s)", (site, ts, kind, ip))

def anomaly(db, site, ts):
    """Compare this minute with the site's own previous 24 hours."""
    rows = db.execute("""SELECT floor(ts/60), count(*), count(DISTINCT ip), count(DISTINCT port)
        FROM events WHERE site=%s AND ts BETWEEN %s AND %s GROUP BY 1 ORDER BY 1""",
        (site, ts - 86400, ts)).fetchall()
    if not rows:
        return
    past, now = [r[1:] for r in rows[:-1]], rows[-1][1:]
    if len(past) >= 30 and now[0] > max(p[0] for p in past):
        if IsolationForest(random_state=1).fit(past).predict([now])[0] == -1:
            alert(db, site, ts, "anomaly", "-")

def process(batch):
    site, events = batch["site"], batch["events"]
    with psycopg.connect(os.environ["DB_URL"]) as db:
        for e in events:
            db.execute("INSERT INTO events VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                       (site, e["id"], e["ts"], e["kind"], e["ip"], e["port"]))
        for ip in {e["ip"] for e in events}:
            times = [e["ts"] for e in events if e["ip"] == ip]
            rows = db.execute("SELECT ts,kind,ip,port FROM events WHERE site=%s AND ip=%s AND ts BETWEEN %s AND %s",
                              (site, ip, min(times) - WINDOW, max(times) + WINDOW)).fetchall()
            for kind in detect(rows):
                alert(db, site, max(times), kind, ip)
        anomaly(db, site, max(e["ts"] for e in events))

if __name__ == "__main__":
    while queue.lmove("busy", "events", "RIGHT", "LEFT"):  # recover after a crash
        pass
    while True:
        item = queue.blmove("events", "busy", 0, "RIGHT", "LEFT")
        try:
            process(json.loads(item))
            queue.lrem("busy", 1, item)
        except psycopg.OperationalError as err:
            print("database unavailable:", err, flush=True)
            queue.lmove("busy", "events", "LEFT", "RIGHT")
            time.sleep(3)
        except Exception as err:
            print("bad batch moved to 'dead':", repr(err), flush=True)
            queue.lmove("busy", "dead", "LEFT", "RIGHT")
