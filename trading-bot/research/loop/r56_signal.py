"""ASIA-VXN paper signal (round 56): run any time after the VXN close (~16:15 NY) and before 18:00 NY.
Rule, frozen: if the last VXN close is above 67 % of the previous 252 closes -> LONG NQ at the 18:00 open, out at the
03:00 open (NY time). Otherwise no trade. Every run is appended to loop/r56_paper_log.csv (the forward record).
    python loop\\r56_signal.py
"""
import os, io, csv, datetime as dt, urllib.request
import pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
URL = "https://cdn.cboe.com/api/global/us_indices/daily_prices/VXN_History.csv"
LOCAL = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "vxn.csv")


def vxn():
    try:
        raw = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read().decode()
        src = "CBOE"
    except Exception as ex:
        raw = open(LOCAL, encoding="utf-8").read(); src = f"local file ({type(ex).__name__} on CBOE)"
    V = pd.read_csv(io.StringIO(raw)); V.index = pd.to_datetime(V["DATE"], format="%m/%d/%Y")
    return V["CLOSE"].astype(float).sort_index(), src


if __name__ == "__main__":
    V, src = vxn()
    last, d = float(V.iloc[-1]), V.index[-1].date()
    q = float((V.iloc[-253:-1] < last).mean())
    go = q > 0.67
    print(f"VXN {last:.2f} on {d} (source: {src}) | percentile vs previous 252 closes: {100 * q:.1f}% (threshold 67%)")
    print(">>> TONIGHT: LONG NQ at the 18:00 open, exit at the 03:00 open (NY time)" if go else ">>> TONIGHT: NO TRADE")
    if (dt.date.today() - d).days > 4: print("WARNING: the last VXN close is more than 4 days old - check the data before trading")
    p = os.path.join(H, "r56_paper_log.csv"); new = not os.path.exists(p)
    with open(p, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new: w.writerow(["run_at", "vxn_date", "vxn_close", "pct", "signal"])
        w.writerow([dt.datetime.now().strftime("%Y-%m-%d %H:%M"), d, f"{last:.2f}", f"{100 * q:.1f}", "LONG" if go else "NONE"])
