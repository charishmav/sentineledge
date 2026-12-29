import sys; sys.path.insert(0, "platform")
from detect import detect

def test_brute_force():
    assert detect([(i, "auth_fail", "x", 0) for i in range(5)]) == ["brute_force"]

def test_slow_attempts_ignored():
    assert detect([(i * 100, "auth_fail", "x", 0) for i in range(9)]) == []

def test_port_scan_needs_distinct_ports():
    assert detect([(1, "fw_drop", "x", 22)] * 20) == []
    assert detect([(1, "fw_drop", "x", p) for p in range(10)]) == ["port_scan"]
