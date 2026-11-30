"""Daily BTC / ETH candles from Binance's public market-data endpoint (free, no key, no account).
Writes $EDGE_DATA/crypto/<SYMBOL>_1d.csv (d, o, h, l, c) - BTCUSDT from 2017-08, ETHUSDT from 2017-08.

    python turtle\\fetch_crypto.py            (BTCUSDT ETHUSDT)
    python turtle\\fetch_crypto.py SOLUSDT    (any Binance spot symbol)
"""
import os, sys, json, time, urllib.request, pandas as pd

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
URL = "https://data-api.binance.vision/api/v3/klines?symbol={s}&interval=1d&limit=1000&startTime={t}"


def fetch(sym):
    rows, t = [], 1500000000000                                       # 2017-07-14
    while True:
        with urllib.request.urlopen(URL.format(s=sym, t=t), timeout=60) as r: k = json.loads(r.read())
        if not k: break
        rows += [(pd.to_datetime(x[0], unit="ms"), float(x[1]), float(x[2]), float(x[3]), float(x[4])) for x in k]
        t = k[-1][0] + 86400000
        if len(k) < 1000: break
        time.sleep(0.3)
    df = pd.DataFrame(rows, columns=["d", "o", "h", "l", "c"]).drop_duplicates("d")
    df = df[df.d < pd.Timestamp.now("UTC").tz_localize(None).normalize()]          # closed days only
    os.makedirs(DATA + "crypto", exist_ok=True); df.to_csv(DATA + f"crypto/{sym}_1d.csv", index=False)
    print(f"{sym}: {len(df)} days {df.d.min().date()} .. {df.d.max().date()} -> {DATA}crypto/{sym}_1d.csv")


if __name__ == "__main__":
    for s in (sys.argv[1:] or ["BTCUSDT", "ETHUSDT"]): fetch(s.upper())
