import sys, time
now = int(time.time())
with open(sys.argv[1], "a") as f:
    if "--baseline" in sys.argv:  # 40 minutes of normal noise for the anomaly model
        for m in range(40, 1, -1):
            for i in range(1 + m % 3):
                f.write(f"{now-m*60+i} sshd: Failed password for bob from 192.0.2.{i+1} port 4000\n")
    for i in range(8):
        f.write(f"{now} sshd: Failed password for root from 203.0.113.5 port 5000{i}\n")
    for p in range(20, 35):
        f.write(f"{now} FW: DROP SRC=198.51.100.7 DPT={p}\n")
