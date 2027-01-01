import random
import importlib.util
spec = importlib.util.spec_from_file_location("s", "oltin.py"); s = importlib.util.module_from_spec(spec); spec.loader.exec_module(s)
found = {"BUY": 0, "SELL": 0}
for seed in range(200):
    random.seed(seed); p = 3500.0; drift = random.choice([-1.5, 1.5]); c = []
    for i in range(600):
        o = p; p += drift + random.gauss(0, 8)
        c.append({"open": o, "close": p, "high": max(o, p) + 3, "low": min(o, p) - 3})
    t = s.signal(c)
    if t:
        side = t.split()[1]; found[side] += 1
        n = {l.split(":")[0]: float(l.split(":")[1]) for l in t.split("\n")[1:4]}
        assert (n["SL"] < n["Narx"] < n["TP"]) if side == "BUY" else (n["TP"] < n["Narx"] < n["SL"])
print("OK", found)
assert s.rsi(list(range(100))) == 100
