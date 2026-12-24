"""Writes range_streak_history.wrun.ts: the recorded trades of version B (final_trades.csv) as an OpenMarket indicator for ANY chart interval.
The trades were computed on 1-minute bars and ticks; the chart only places them, so a 1h or 4h chart shows the same results.    python make_history.py"""
import csv, pandas as pd
R = [r for r in csv.DictReader(open("final_trades.csv")) if r["version"] == "B"]; ep = lambda d, m: int(pd.Timestamp(f"{d} {m}").tz_localize("America/New_York").timestamp() // 60)
E = [ep(r["date"], r["minute"]) for r in R]; X = [ep(r["date"], r["exit"]) for r in R]; assert E == sorted(E) and X == sorted(X)
def arr(n, v): return f"const {n}: i32[] = [\n" + "\n".join("  " + ", ".join(map(str, v[i:i + 20])) + "," for i in range(0, len(v), 20)) + "\n];"
data = "\n".join([arr("ENTRY", E), arr("HELD", [b - a for a, b in zip(E, X)]), arr("KIND", [(1 if r["side"] == "long" else -1) * (1 + int(r["adds"])) for r in R]), arr("POINTS", [round(float(r["pts"]) * 100) for r in R])])
open("range_streak_history.wrun.ts", "w", encoding="utf-8", newline="\n").write(open("history_template.txt", encoding="utf-8").read().replace("/*DATA*/", data).replace("/*N*/", str(len(R))).replace("/*FROM*/", R[0]["date"]).replace("/*TO*/", R[-1]["date"]))
