"""Blind replay day list (PLAYBOOK_V1.md section 1), run once on the PC:
    python manual\\make_days.py
-> manual/days.csv          day_id only (public)
   manual/key/days_key.csv  day_id -> real date, price offset, direction  (HIDDEN: do not open it until scoring)
   manual/data/<day_id>.json  the day's bars for the replay server, prices shifted by the day's offset, no dates
250 RDM signal days 2014-2026 (FOMC skipped), drawn with a fixed seed and shuffled. Refuses to overwrite an existing key."""
import os, sys, json, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import common as K

N_DAYS, SEED = 250, 20261218


def main():
    key = os.path.join(H, "key", "days_key.csv")
    if os.path.exists(key) and "--force" not in sys.argv:
        sys.exit("key/days_key.csv exists: the day list is already drawn (and maybe replayed). Not overwriting.")
    print("loading NQ ...", flush=True)
    D = K.load()
    sig = [(s, K.signal(D, s)) for s in range(15, len(D["C"])) if 2014 <= D["d"][s].year <= 2026]
    sig = [(s, d) for s, d in sig if d != 0]
    rng = np.random.default_rng(SEED)
    pick = rng.choice(len(sig), min(N_DAYS, len(sig)), replace=False)
    rng.shuffle(pick)
    os.makedirs(os.path.join(H, "key"), exist_ok=True); os.makedirs(os.path.join(H, "data"), exist_ok=True)
    rows = []
    for i, p in enumerate(pick):
        s, d = sig[p]; did = f"D{i + 1:03d}"
        # offset: the day's 09:30 open is shown at a random level between 10,000 and 20,000 (on the tick grid)
        target = rng.uniform(10000, 20000)
        off = round((target - D["O"][s, K.M0930]) / K.TICK) * K.TICK
        bars = []
        # previous RTH (09:30-16:00) on fake day 0, then the session from 18:00 (fake day 0 evening, day 1 morning) to 16:00
        for day, ss, a, b in ((0, s - 1, K.M0930, K.M1600), (1, s, 0, K.M1600)):
            for m in range(a, b):
                clock = (m + 1080) % 1440; fake_day = day if not (day == 1 and m < 360) else 0
                t = 946684800 + fake_day * 86400 + clock * 60       # 2000-01-01 UTC + day + NY clock, shown as HH:MM only
                bars.append([t] + [round(float(D[k][ss, m]) + off, 2) for k in "OHLC"])
        n945 = next(i_ for i_, b_ in enumerate(bars) if b_[0] == 946684800 + 86400 + (9 * 60 + 45) * 60)   # index of the 09:45 bar
        meta = dict(day_id=did, side=d, atr=round(float(D["atr14"][s]), 2), stop_min=round(0.10 * float(D["atr14"][s]), 2),
                    stop_max=round(0.35 * float(D["atr14"][s]), 2), open0900=round(float(D["O"][s, K.M0900]) + off, 2),
                    reveal_start=n945, n=len(bars), t1200=946684800 + 86400 + 12 * 3600, t1555=946684800 + 86400 + (15 * 60 + 55) * 60)
        json.dump(dict(meta=meta, bars=bars), open(os.path.join(H, "data", f"{did}.json"), "w"))
        rows.append(f"{did},{D['d'][s].date()},{off},{d}")
    open(key, "w").write("day_id,date,offset,side\n" + "\n".join(rows) + "\n")
    open(os.path.join(H, "days.csv"), "w").write("day_id\n" + "\n".join(r.split(",")[0] for r in rows) + "\n")
    print(f"{len(sig)} signal days 2014-2026 (FOMC skipped); drew {len(rows)} -> days.csv, key/days_key.csv, data/*.json")


if __name__ == "__main__":
    main()
