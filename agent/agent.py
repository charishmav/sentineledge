import hashlib, os, re, time, requests

LOG = os.getenv("LOG", "/logs/site.log")
STATE = LOG + ".offset"
URL = os.getenv("URL", "https://gateway:8443/events")
CERT = (os.getenv("CERT", "/certs/site.crt"), os.getenv("KEY", "/certs/site.key"))
CA = os.getenv("CA", "/certs/ca.crt")
AUTH = re.compile(r"^(\d+(?:\.\d+)?) .*Failed password .* from (\S+)")
FW = re.compile(r"^(\d+(?:\.\d+)?) .*DROP SRC=(\S+) DPT=(\d+)")

def parse(line):
    if m := AUTH.match(line):
        return {"ts": float(m[1]), "kind": "auth_fail", "ip": m[2]}
    if m := FW.match(line):
        return {"ts": float(m[1]), "kind": "fw_drop", "ip": m[2], "port": int(m[3])}

while True:
    try:
        inode, offset = map(int, open(STATE).read().split()) if os.path.exists(STATE) else (0, 0)
        with open(LOG) as f:
            info = os.fstat(f.fileno())
            if info.st_ino != inode or info.st_size < offset:
                offset = 0
            f.seek(offset)
            events = []
            while len(events) < 100 and (line := f.readline()).endswith("\n"):
                key = f"{info.st_ino}:{offset}:{line}"
                offset = f.tell()
                if e := parse(line):
                    e["id"] = hashlib.sha256(key.encode()).hexdigest()
                    events.append(e)
        if events:
            requests.post(URL, json=events, cert=CERT, verify=CA, timeout=5).raise_for_status()
        # Saved only after delivery, so the log itself is the offline buffer.
        open(STATE, "w").write(f"{info.st_ino} {offset}")
    except (OSError, requests.RequestException) as err:
        print("retrying:", err, flush=True)
    time.sleep(2)
