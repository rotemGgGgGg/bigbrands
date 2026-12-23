"""How long his +4 / 60 trades last on the tick year (for the seconds / HFT question)."""
import json, os, numpy as np
T = os.environ["BT_TMP"]; M = json.load(open(os.path.join(T, "pay_ticks.json"))); X = np.fromfile(os.path.join(T, "pay_ticks.bin"), np.float32).reshape(-1, 9)
s = [q for q in M["sets"] if q["kind"] == "bot" and (q["tp"], q["sl"], q["tx"]) == (4, 60, 0)][0]; x = X[s["a"]:s["b"]]; t = (x[:, 2] - x[:, 1]) * 60; w = x[:, 7] > 0
print("trades", len(x), "winners", int(w.sum()), "| winners' time in seconds: median", round(float(np.median(t[w])), 1), {f"<= {k}s": f"{np.mean(t[w] <= k):.0%}" for k in (1, 5, 10, 30, 60)})
