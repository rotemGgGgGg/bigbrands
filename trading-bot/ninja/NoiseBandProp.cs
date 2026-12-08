// NoiseBandProp - NinjaTrader 8 strategy: the noise band, prop version (research/prop rounds 64-67).
// The same rule as research/prop/nb_prop.py (checked = the book engine nb_day):
//   noise(minute)  = average over the last 14 full sessions of |close / open(09:30) - 1| at that RTH minute
//   upper band     = max(open 09:30, previous 16:00 close) x (1 + noise)
//   lower band     = min(open 09:30, previous 16:00 close) x (1 - noise)
//   every half hour 10:00 .. 15:30 New York, on the close of the 1-minute bar that ends at the mark:
//     long  if close > upper AND close > RTH VWAP      short if close < lower AND close < RTH VWAP
//     a long exits when the close is back under upper, a short when back over lower (a flip is allowed at the same mark)
//   hard stop 40 NQ points from the fill (a resting stop) | everything flat at 15:55 New York | market orders.
// Chart: MNQ (or NQ) 1 Minute, Trading hours = the instrument default (ETH is fine: the code uses New York RTH minutes),
// Days to load >= 30 (the band needs 14 full sessions). Calculate = On bar close (default here).
// Live: Lucid FLEX 25K, 1 MNQ. Not Pro: its 40 % consistency rule blocks the payouts of this rule (round 65).
#region Using declarations
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using NinjaTrader.Cbi;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
#endregion

namespace NinjaTrader.NinjaScript.Strategies
{
    public class NoiseBandProp : Strategy
    {
        private const int RTH = 390;                    // 09:30 .. 15:59, one slot per minute (slot 0 = the 09:30 minute)
        private TimeZoneInfo ny;
        private readonly List<double[]> hist = new List<double[]>();
        private double[] today;
        private double open930 = double.NaN, prevClose = double.NaN, lastClose = double.NaN, cumPV, cumV;
        private DateTime day = DateTime.MinValue;

        [NinjaScriptProperty, Range(5, 60), Display(Name = "Noise lookback (sessions)", Order = 1, GroupName = "Noise band")]
        public int Lookback { get; set; }

        [NinjaScriptProperty, Range(1, 20), Display(Name = "Contracts", Order = 2, GroupName = "Noise band")]
        public int Quantity { get; set; }

        [NinjaScriptProperty, Range(0, 500), Display(Name = "Hard stop (points, 0 = off)", Order = 3, GroupName = "Noise band")]
        public double HardStopPoints { get; set; }

        protected override void OnStateChange()
        {
            if (State == State.SetDefaults)
            {
                Name = "NoiseBandProp";
                Description = "Noise band intraday momentum, prop version (hard stop 40, flat 15:55 NY).";
                Calculate = Calculate.OnBarClose;
                EntriesPerDirection = 1;
                EntryHandling = EntryHandling.AllEntries;
                IsExitOnSessionCloseStrategy = true;
                ExitOnSessionCloseSeconds = 60;
                BarsRequiredToTrade = 0;
                StartBehavior = StartBehavior.WaitUntilFlat;
                Lookback = 14;
                Quantity = 1;
                HardStopPoints = 40;
            }
            else if (State == State.Configure)
            {
                ny = TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time");
                if (HardStopPoints > 0) SetStopLoss(CalculationMode.Ticks, Math.Round(HardStopPoints / 0.25));
            }
        }

        protected override void OnBarUpdate()
        {
            if (BarsInProgress != 0 || BarsPeriod.BarsPeriodType != BarsPeriodType.Minute || BarsPeriod.Value != 1) return;
            DateTime t = TimeZoneInfo.ConvertTime(Time[0], Core.Globals.GeneralOptions.TimeZoneInfo, ny);   // bar END time, New York
            int slot = t.Hour * 60 + t.Minute - 571;                                                       // bar ending 09:31 = slot 0

            if (slot == 0)                                                                                  // new RTH session
            {
                today = new double[RTH];
                for (int k = 0; k < RTH; k++) today[k] = double.NaN;
                open930 = Open[0]; prevClose = lastClose; cumPV = 0; cumV = 0; day = t.Date;
            }
            if (today == null || slot < 0 || slot >= RTH || t.Date != day) return;

            double v = Volume[0] > 0 ? Volume[0] : 1;
            cumPV += (High[0] + Low[0] + Close[0]) / 3.0 * v; cumV += v;
            double vwap = cumPV / cumV;
            today[slot] = Math.Abs(Close[0] / open930 - 1);

            bool mark = slot >= 29 && slot <= 359 && (slot - 29) % 30 == 0;                                 // bars ending 10:00 .. 15:30
            if (mark && hist.Count >= Lookback && !double.IsNaN(prevClose))
            {
                double sig = 0; int n = 0;
                for (int r = hist.Count - Lookback; r < hist.Count; r++) if (!double.IsNaN(hist[r][slot])) { sig += hist[r][slot]; n++; }
                if (n > 0)
                {
                    sig /= n;
                    double up = Math.Max(open930, prevClose) * (1 + sig), lo = Math.Min(open930, prevClose) * (1 - sig), px = Close[0];
                    MarketPosition mp = Position.MarketPosition;
                    int want = mp == MarketPosition.Long ? 1 : mp == MarketPosition.Short ? -1 : 0;
                    if (want == 1 && px < up) want = 0;
                    if (want == -1 && px > lo) want = 0;
                    if (want == 0)
                    {
                        if (px > up && px > vwap) want = 1;
                        else if (px < lo && px < vwap) want = -1;
                    }
                    if (want == 1 && mp != MarketPosition.Long) EnterLong(Quantity, "NB long");            // reverses a short by itself
                    else if (want == -1 && mp != MarketPosition.Short) EnterShort(Quantity, "NB short");   // reverses a long by itself
                    else if (want == 0 && mp == MarketPosition.Long) ExitLong("NB exit", "NB long");
                    else if (want == 0 && mp == MarketPosition.Short) ExitShort("NB exit", "NB short");
                    Print(string.Format("{0:yyyy-MM-dd HH:mm} NY  close {1}  up {2:F2}  lo {3:F2}  vwap {4:F2}  -> {5}", t, px, up, lo, vwap, want));
                }
            }

            if (slot == 384)                                                                                // bar ending 15:55: flat
            {
                if (Position.MarketPosition == MarketPosition.Long) ExitLong("15:55", "NB long");
                if (Position.MarketPosition == MarketPosition.Short) ExitShort("15:55", "NB short");
            }
            if (slot == RTH - 1)                                                                            // bar ending 16:00: store the day
            {
                lastClose = Close[0];
                bool full = true;
                for (int k = 0; k < RTH; k++) if (double.IsNaN(today[k])) { full = false; break; }
                if (full) { hist.Add(today); if (hist.Count > 60) hist.RemoveAt(0); }
            }
        }
    }
}
