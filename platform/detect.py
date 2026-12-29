WINDOW = 60
RULES = {"auth_fail": ("brute_force", 5), "fw_drop": ("port_scan", 10)}

def detect(events):
    """events: (ts, kind, ip, port) for one site and one IP. Returns alert types."""
    found = []
    for kind, (name, limit) in RULES.items():
        rows = sorted((e for e in events if e[1] == kind), key=lambda e: e[0])
        for i, first in enumerate(rows):
            win = [e for e in rows[i:] if e[0] - first[0] <= WINDOW]
            count = len({e[3] for e in win}) if kind == "fw_drop" else len(win)
            if count >= limit:
                found.append(name)
                break
    return found
