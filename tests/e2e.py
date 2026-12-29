import subprocess, sys, time, requests

def get(site=None):
    cert = (f"certs/{site}.crt", f"certs/{site}.key") if site else None
    return requests.get("https://localhost:8443/alerts", cert=cert, verify="certs/ca.crt", timeout=5)
subprocess.run([sys.executable, "scripts/simulate.py", "logs/site-a/site-a.log"], check=True)
for _ in range(30):
    r = get("site-a")
    if r.ok and {"brute_force", "port_scan"} <= {a["type"] for a in r.json()}:
        break
    time.sleep(2)
else:
    sys.exit("FAIL: site A alerts missing")
assert get("site-b").json() == [], "tenant isolation broken"
try:
    r = get()
except requests.exceptions.SSLError:
    pass
else:
    if r.status_code != 400 or "No required SSL certificate was sent" not in r.text:
        sys.exit("FAIL: request without client certificate was accepted")
cert = ("certs/site-b.crt", "certs/site-b.key")
spoof = requests.get("https://localhost:8443/alerts", cert=cert, verify="certs/ca.crt",
                     headers={"X-Site": "site-a"}, timeout=5)
assert spoof.json() == [], "spoofed X-Site accepted"

event = [{"id": "dup-test", "ts": time.time(), "kind": "auth_fail", "ip": "192.0.2.99"}]
for _ in range(2):
    requests.post("https://localhost:8443/events", json=event, cert=cert,
                  verify="certs/ca.crt", timeout=5).raise_for_status()
time.sleep(5)
def compose(*args):
    return subprocess.run(["docker", "compose", "exec", "-T", *args], capture_output=True, text=True, check=True).stdout.strip()
count = compose("db", "psql", "-U", "sentinel", "-tAc", "SELECT count(*) FROM events WHERE id='dup-test'")
assert count == "1", "duplicate stored"
direct = """import urllib.request as u
try: u.urlopen(u.Request('http://localhost:8000/alerts', headers={'X-Site': 'site-a'}))
except u.HTTPError as e: print(e.code)"""
assert compose("api", "python", "-c", direct) == "403", "API accepted a request that skipped the gateway"
print("PASS: detection, isolation, mTLS, spoofing, deduplication, gateway trust")
