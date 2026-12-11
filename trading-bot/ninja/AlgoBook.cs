// AlgoBook - NinjaTrader 8: the NQ legs of The Algo v2 (research/prop/algo5.py, round 71b book), one leg per strategy instance.
// Add the strategy once PER LEG on the same MNQ 1-minute chart (each instance keeps its own position, so legs that overlap or
// point opposite ways never cancel each other). Rules are copied from the research code named on each leg; minute m below is
// the research index: minutes since 18:00 New York of the bar's START (m 930 = the 09:30 bar). A decision "at the close of
// minute m" sends a market order on that bar's close, so it fills at the open of minute m + 1 - the research price.
//
//  RDM      lab/algo_build.py + prop/algo_checks.rdm_series. At the close of 09:44: today = close 09:44 vs open 09:00,
//           yesterday = RTH 09:30 open -> 15:59 close. If they disagree, go with TODAY. Stop 1 % from the fill. Out at the
//           close of 15:45. Skip if the previous session is > 4 days back.
//  NB       prop/algo_checks.nb_day (NB_FINAL: k 1, trail band, VWAP confirm), the same code as NoiseBandProp.cs but with NO
//           hard stop (the book version). Every half hour 10:00 .. 15:30, flat 15:55.
//  ASIAVXN  loop/r54_58.r56. VXN close (the last one before the session) above 67 % of its previous 252 closes -> long from
//           the 18:00 open to the 03:00 open. The order goes in at the 16:59 close, so it fills at the 18:00 reopen.
//           VXN is downloaded here (CBOE first, FRED second); every decision prints the VXN date it used.
//  R31      loop/r31_onexhaust. Overnight range (18:00 .. 09:29) > 1.5 x its average of the previous 20 sessions -> AGAINST the
//           overnight move (09:30 open vs 18:00 open) from the 09:30 open to the close of 11:59.
//  R40      loop/r40_margincall (k 2, "fell"). Yesterday's RTH return < -2 x the std of the 20 RTH returns before it, and
//           the 09:59 close is below the 09:30 open -> long at 10:00, out at the close of 15:54.
//  R54      loop/r54_58.r54. The ISO week after the monthly-opex week (3rd Friday): long from the first session's 09:30
//           open to the last session's 15:55. Skipped if the week has fewer than 3 sessions.
//  R58      loop/r54_58.r58. The month's last session: long from the 15:59 close to the next session's 09:30 open.
//           Skipped when either session is in a quarterly roll week (3rd-Friday week of Mar/Jun/Sep/Dec or the week before).
// Contracts per leg: from research/lab/algo_sizes.py (equal-risk weights of the book at the chosen account and level).
// Chart: MNQ 12-26 (front month), 1 Minute, Trading hours "CME US Index Futures ETH", Days to load 60.
// Journal: every fill goes to Documents\NinjaTrader 8\algobook_journal.csv (leg, time NY, action, price, contracts).
#region Using declarations
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net;
using System.Threading.Tasks;
using NinjaTrader.Cbi;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
#endregion

namespace NinjaTrader.NinjaScript.Strategies
{
    public enum AlgoLeg { RDM, NB, ASIAVXN, R31, R40, R54, R58 }

    public class AlgoBook : Strategy
    {
        private class Sess
        {
            public DateTime D; public double O0 = double.NaN, O900 = double.NaN, O930 = double.NaN, C1319 = double.NaN;
            public double OnH = double.MinValue, OnL = double.MaxValue;
        }

        private TimeZoneInfo ny;
        private readonly List<Sess> done = new List<Sess>();
        private Sess cur;
        private const string L = "L", S = "S";
        // noise band
        private readonly List<double[]> nbHist = new List<double[]>();
        private double[] nbToday; private double nbCumPV, nbCumV, nbLastClose = double.NaN, nbPrevClose = double.NaN;
        // VXN
        private List<KeyValuePair<DateTime, double>> vxn; private string vxnSrc = "-"; private Task<List<KeyValuePair<DateTime, double>>> vxnTask;
        private DateTime r54Week = DateTime.MinValue;

        [NinjaScriptProperty, Display(Name = "Leg", Order = 1, GroupName = "AlgoBook")]
        public AlgoLeg Leg { get; set; }

        [NinjaScriptProperty, Range(1, 100), Display(Name = "Contracts", Order = 2, GroupName = "AlgoBook")]
        public int Contracts { get; set; }

        [NinjaScriptProperty, Display(Name = "Market holidays (yyyy-MM-dd, comma)", Order = 3, GroupName = "AlgoBook")]
        public string Holidays { get; set; }

        protected override void OnStateChange()
        {
            if (State == State.SetDefaults)
            {
                Name = "AlgoBook";
                Description = "The Algo v2 NQ legs - one leg per instance (see the header of AlgoBook.cs).";
                Calculate = Calculate.OnBarClose;
                EntriesPerDirection = 1;
                EntryHandling = EntryHandling.AllEntries;
                IsExitOnSessionCloseStrategy = false;              // ASIAVXN, R54 and R58 hold through the 17:00 close
                BarsRequiredToTrade = 0;
                StartBehavior = StartBehavior.WaitUntilFlat;
                Leg = AlgoLeg.RDM; Contracts = 1;
                Holidays = "2026-12-25,2027-01-01,2027-03-26,2027-12-24";
            }
            else if (State == State.Configure)
            {
                ny = TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time");
                if (Leg == AlgoLeg.RDM) { SetStopLoss(L, CalculationMode.Percent, 0.01, false); SetStopLoss(S, CalculationMode.Percent, 0.01, false); }
                ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
            }
            else if (State == State.DataLoaded)
            {
                Print(string.Format("{0} loaded: {1} bars, first {2}, last {3}", Leg, BarsArray[0].Count,
                    BarsArray[0].Count > 0 ? BarsArray[0].GetTime(0).ToString("yyyy-MM-dd HH:mm") : "-", BarsArray[0].Count > 0 ? BarsArray[0].GetTime(BarsArray[0].Count - 1).ToString("yyyy-MM-dd HH:mm") : "-"));
                if (Leg == AlgoLeg.ASIAVXN)
                {
                    vxn = LoadVxn();                                   // before the historical bars, so every past day has VXN
                    Print(vxn.Count >= 300 ? string.Format("ASIAVXN VXN from {0}: {1} closes, last {2:yyyy-MM-dd} = {3}", vxnSrc, vxn.Count, vxn[vxn.Count - 1].Key, vxn[vxn.Count - 1].Value)
                                           : "ASIAVXN VXN DOWNLOAD FAILED (CBOE and FRED) - this leg will not trade");
                }
            }
            else if (State == State.Realtime)
                Print(string.Format("{0} LIVE now: {1} past sessions in memory (R31 / R40 need 21, NB has {2} of 14 full RTH days){3}", Leg, done.Count, nbHist.Count,
                    Leg == AlgoLeg.ASIAVXN ? (vxn == null ? ", VXN not loaded yet" : ", VXN to " + vxn[vxn.Count - 1].Key.ToString("yyyy-MM-dd")) : ""));
        }

        // ---------- calendar ----------
        private HashSet<DateTime> hol;
        private bool IsTradingDay(DateTime d)
        {
            if (hol == null) hol = new HashSet<DateTime>((Holidays ?? "").Split(',').Select(x => x.Trim()).Where(x => x.Length == 10)
                                                         .Select(x => DateTime.ParseExact(x, "yyyy-MM-dd", CultureInfo.InvariantCulture)));
            return d.DayOfWeek != DayOfWeek.Saturday && d.DayOfWeek != DayOfWeek.Sunday && !hol.Contains(d.Date);
        }
        private DateTime NextTradingDay(DateTime d) { var x = d.AddDays(1); while (!IsTradingDay(x)) x = x.AddDays(1); return x; }
        private static DateTime ThirdFriday(int y, int m) { var d = new DateTime(y, m, 1); while (d.DayOfWeek != DayOfWeek.Friday) d = d.AddDays(1); return d.AddDays(14); }
        private static DateTime Monday(DateTime d) { int k = ((int)d.DayOfWeek + 6) % 7; return d.Date.AddDays(-k); }
        private static bool InRollWeek(DateTime d)
        {
            foreach (int m in new[] { 3, 6, 9, 12 })
            {
                var tf = ThirdFriday(d.Year, m);
                if (Monday(d) == Monday(tf) || Monday(d) == Monday(tf.AddDays(-7))) return true;
            }
            return false;
        }
        private static bool IsWeekAfterOpex(DateTime d)
        {
            var fri = Monday(d).AddDays(-3);                       // the Friday of the previous week
            return fri == ThirdFriday(fri.Year, fri.Month);
        }

        // ---------- VXN ----------
        private List<KeyValuePair<DateTime, double>> LoadVxn()
        {
            var outp = new List<KeyValuePair<DateTime, double>>();
            try
            {
                using (var wc = new WebClient())
                {
                    wc.Headers.Add("User-Agent", "Mozilla/5.0");
                    string txt = wc.DownloadString("https://cdn.cboe.com/api/global/us_indices/daily_prices/VXN_History.csv");
                    foreach (var line in txt.Split('\n').Skip(1))
                    {
                        var p = line.Trim().Split(',');
                        DateTime dd; double v;
                        if (p.Length >= 5 && DateTime.TryParseExact(p[0], "MM/dd/yyyy", CultureInfo.InvariantCulture, DateTimeStyles.None, out dd)
                            && double.TryParse(p[4], NumberStyles.Float, CultureInfo.InvariantCulture, out v)) outp.Add(new KeyValuePair<DateTime, double>(dd, v));
                    }
                }
            }
            catch (Exception) { }
            if (outp.Count >= 300) vxnSrc = "CBOE";
            if (outp.Count < 300)
            {
                outp.Clear();
                try
                {
                    using (var wc = new WebClient())
                    {
                        string txt = wc.DownloadString("https://fred.stlouisfed.org/graph/fredgraph.csv?id=VXNCLS");
                        foreach (var line in txt.Split('\n').Skip(1))
                        {
                            var p = line.Trim().Split(',');
                            DateTime dd; double v;
                            if (p.Length == 2 && DateTime.TryParseExact(p[0], "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out dd)
                                && double.TryParse(p[1], NumberStyles.Float, CultureInfo.InvariantCulture, out v)) outp.Add(new KeyValuePair<DateTime, double>(dd, v));
                        }
                    }
                }
                catch (Exception) { }
                if (outp.Count >= 300) vxnSrc = "FRED";
            }
            return outp.OrderBy(x => x.Key).ToList();
        }

        /// <summary>percentile of the last VXN close dated before 'session' within its previous 252 closes; NaN if unknown.</summary>
        private double VxnPct(DateTime session, out DateTime used)
        {
            used = DateTime.MinValue;
            if (vxn == null || vxn.Count < 300) return double.NaN;
            int p = vxn.FindLastIndex(x => x.Key < session.Date);
            if (p < 252) return double.NaN;
            used = vxn[p].Key; double v = vxn[p].Value; int below = 0;
            for (int j = p - 252; j < p; j++) if (vxn[j].Value < v) below++;
            return below / 252.0;
        }

        // ---------- journal ----------
        protected override void OnExecutionUpdate(Execution execution, string executionId, double price, int quantity, MarketPosition marketPosition, string orderId, DateTime time)
        {
            try
            {
                DateTime t = TimeZoneInfo.ConvertTime(time, Core.Globals.GeneralOptions.TimeZoneInfo, ny);
                string path = Path.Combine(Core.Globals.UserDataDir, "algobook_journal.csv");
                if (!File.Exists(path)) File.AppendAllText(path, "leg,time_ny,order,side,price,contracts,account\n");
                File.AppendAllText(path, string.Format(CultureInfo.InvariantCulture, "{0},{1:yyyy-MM-dd HH:mm:ss},{2},{3},{4},{5},{6}\n",
                    Leg, t, execution.Order != null ? execution.Order.Name : "", marketPosition, price, quantity, Account != null ? Account.Name : ""));
            }
            catch (Exception) { }
        }

        private void Say(DateTime t, string msg) { Print(string.Format("{0} {1:yyyy-MM-dd HH:mm} NY  {2}", Leg, t, msg)); }

        private void GoLong(string why, DateTime t) { if (Position.MarketPosition == MarketPosition.Flat) { EnterLong(Contracts, L); Say(t, "LONG  " + why); } }
        private void GoShort(string why, DateTime t) { if (Position.MarketPosition == MarketPosition.Flat) { EnterShort(Contracts, S); Say(t, "SHORT " + why); } }
        private void Flat(string why, DateTime t)
        {
            if (Position.MarketPosition == MarketPosition.Long) { ExitLong("exit", L); Say(t, "FLAT  " + why); }
            else if (Position.MarketPosition == MarketPosition.Short) { ExitShort("exit", S); Say(t, "FLAT  " + why); }
        }

        // ---------- bars ----------
        protected override void OnBarUpdate()
        {
            if (BarsInProgress != 0 || BarsPeriod.BarsPeriodType != BarsPeriodType.Minute || BarsPeriod.Value != 1) return;
            DateTime te = TimeZoneInfo.ConvertTime(Time[0], Core.Globals.GeneralOptions.TimeZoneInfo, ny);   // bar END, New York
            DateTime ts = te.AddMinutes(-1);                                                                 // bar START
            int m = ((ts.Hour * 60 + ts.Minute) - 18 * 60 + 1440) % 1440;                                    // research minute
            DateTime sd = ts.AddHours(6).Date;                                                               // session (trading day)

            if (cur == null || sd != cur.D)
            {
                if (cur != null) { done.Add(cur); if (done.Count > 60) done.RemoveAt(0); }
                cur = new Sess { D = sd, O0 = Open[0] };
            }
            if (m == 900) cur.O900 = Open[0];
            if (m == 930) cur.O930 = Open[0];
            if (m < 930) { cur.OnH = Math.Max(cur.OnH, High[0]); cur.OnL = Math.Min(cur.OnL, Low[0]); }
            if (m == 1319) cur.C1319 = Close[0];
            Sess prev = done.Count > 0 ? done[done.Count - 1] : null;
            bool last = Bars.IsLastBarOfSession;                                                             // early closes (half days)

            switch (Leg)
            {
                case AlgoLeg.RDM:
                    if (m == 944 && prev != null && (cur.D - prev.D).TotalDays <= 4 && !double.IsNaN(cur.O900) && !double.IsNaN(prev.O930) && !double.IsNaN(prev.C1319))
                    {
                        int ts_ = Math.Sign(Close[0] - cur.O900), ys = Math.Sign(prev.C1319 - prev.O930);
                        if (ts_ != 0 && ys != 0 && ts_ != ys)
                        {
                            string why = string.Format(CultureInfo.InvariantCulture, "today {0:+0.00;-0.00} vs yesterday {1:+0.00;-0.00}", Close[0] - cur.O900, prev.C1319 - prev.O930);
                            if (ts_ > 0) GoLong(why, te); else GoShort(why, te);
                        }
                    }
                    if (m == 1305 || last) Flat(last ? "session end (early close)" : "15:45", te);
                    break;

                case AlgoLeg.NB: Nb(m, te); if (last) Flat("session end (early close)", te); break;

                case AlgoLeg.ASIAVXN:
                    if (m == 1374 && vxnTask == null) vxnTask = Task.Run(() => LoadVxn());          // 16:54: refresh after the 16:15 VXN close
                    if (vxnTask != null && vxnTask.IsCompleted) { if (vxnTask.Result.Count >= 300) vxn = vxnTask.Result; vxnTask = null; }
                    if (m == 1379 || (last && m < 1379))                                            // 16:59 close (or an early close) -> fills at the 18:00 reopen
                    {
                        DateTime next = NextTradingDay(cur.D), used; double pc = VxnPct(next, out used);
                        string why = double.IsNaN(pc) ? "VXN unknown" : string.Format(CultureInfo.InvariantCulture, "VXN {0:yyyy-MM-dd} pct {1:F2}{2}", used, pc, used < cur.D ? " (STALE: today's close not out yet)" : "");
                        if (!double.IsNaN(pc) && pc > 0.67) GoLong(why + " -> session " + next.ToString("yyyy-MM-dd"), te); else Say(te, "no trade, " + why);
                    }
                    if (m == 539) Flat("03:00", te);
                    break;

                case AlgoLeg.R31:
                    if (m == 929 && done.Count >= 20 && cur.OnH > cur.OnL)
                    {
                        double avg = done.Skip(done.Count - 20).Average(x => x.OnH - x.OnL), q = (cur.OnH - cur.OnL) / avg;
                        int side = -Math.Sign(Close[0] - cur.O0);
                        if (q > 1.5 && side != 0)
                        {
                            string why = string.Format(CultureInfo.InvariantCulture, "overnight range x{0:F2}, night {1:+0.00;-0.00}", q, Close[0] - cur.O0);
                            if (side > 0) GoLong(why, te); else GoShort(why, te);
                        }
                    }
                    if (m == 1079 || last) Flat(last ? "session end (early close)" : "12:00", te);
                    break;

                case AlgoLeg.R40:
                    if (m == 959 && done.Count >= 21 && prev != null && (cur.D - prev.D).TotalDays <= 4 && !double.IsNaN(cur.O930))
                    {
                        var r = done.Skip(done.Count - 21).Select(x => x.C1319 / x.O930 - 1).ToList();   // 20 before yesterday + yesterday
                        if (r.All(x => !double.IsNaN(x)))
                        {
                            double ry = r[20]; var b = r.Take(20).ToList(); double mu = b.Average();
                            double sdv = Math.Sqrt(b.Sum(x => (x - mu) * (x - mu)) / (b.Count - 1)), z = ry / sdv;
                            if (z < -2.0 && Close[0] < cur.O930) GoLong(string.Format(CultureInfo.InvariantCulture, "yesterday z {0:F2}, 10:00 below the open", z), te);
                        }
                    }
                    if (m == 1314 || last) Flat(last ? "session end (early close)" : "15:55", te);
                    break;

                case AlgoLeg.R54:
                    if (m == 929 && IsWeekAfterOpex(cur.D) && r54Week != Monday(cur.D))
                    {
                        int n = 0; for (var d = Monday(cur.D); d < Monday(cur.D).AddDays(5); d = d.AddDays(1)) if (IsTradingDay(d)) n++;
                        r54Week = Monday(cur.D);
                        if (n >= 3) GoLong("week after opex (" + n + " sessions)", te); else Say(te, "week after opex has " + n + " sessions - skipped");
                    }
                    if ((m == 1314 || last) && Monday(NextTradingDay(cur.D)) != Monday(cur.D)) Flat("last session of the week, " + (last ? "session end" : "15:55"), te);
                    break;

                case AlgoLeg.R58:
                    if (m == 1319 || (last && m < 1319))                                            // 15:59 close, or an early close
                    {
                        DateTime nx = NextTradingDay(cur.D);
                        if (nx.Month != cur.D.Month && (nx - cur.D).TotalDays <= 4 && !InRollWeek(cur.D) && !InRollWeek(nx)) GoLong("month end -> " + nx.ToString("yyyy-MM-dd"), te);
                    }
                    if (m == 929) Flat("09:30", te);
                    break;
            }
        }

        // ---------- noise band (NoiseBandProp.cs without the hard stop) ----------
        private void Nb(int m, DateTime te)
        {
            const int RTH = 390; int slot = m - 930;
            if (slot == 0)
            {
                nbToday = new double[RTH]; for (int k = 0; k < RTH; k++) nbToday[k] = double.NaN;
                nbPrevClose = nbLastClose; nbCumPV = 0; nbCumV = 0;
            }
            if (nbToday == null || slot < 0 || slot >= RTH || double.IsNaN(cur.O930)) return;
            double v = Volume[0] > 0 ? Volume[0] : 1;
            nbCumPV += (High[0] + Low[0] + Close[0]) / 3.0 * v; nbCumV += v; double vwap = nbCumPV / nbCumV;
            nbToday[slot] = Math.Abs(Close[0] / cur.O930 - 1);
            bool mark = slot >= 29 && slot <= 359 && (slot - 29) % 30 == 0;                     // closes of 09:59 .. 15:29
            if (mark && nbHist.Count >= 14 && !double.IsNaN(nbPrevClose))
            {
                double sig = 0; int n = 0;
                for (int r = nbHist.Count - 14; r < nbHist.Count; r++) if (!double.IsNaN(nbHist[r][slot])) { sig += nbHist[r][slot]; n++; }
                if (n > 0)
                {
                    sig /= n;
                    double up = Math.Max(cur.O930, nbPrevClose) * (1 + sig), lo = Math.Min(cur.O930, nbPrevClose) * (1 - sig), px = Close[0];
                    MarketPosition mp = Position.MarketPosition;
                    int want = mp == MarketPosition.Long ? 1 : mp == MarketPosition.Short ? -1 : 0;
                    if (want == 1 && px < up) want = 0;
                    if (want == -1 && px > lo) want = 0;
                    if (want == 0) { if (px > up && px > vwap) want = 1; else if (px < lo && px < vwap) want = -1; }
                    string why = string.Format(CultureInfo.InvariantCulture, "close {0} up {1:F2} lo {2:F2} vwap {3:F2}", px, up, lo, vwap);
                    if (want == 1 && mp != MarketPosition.Long) { EnterLong(Contracts, L); Say(te, "LONG  " + why); }
                    else if (want == -1 && mp != MarketPosition.Short) { EnterShort(Contracts, S); Say(te, "SHORT " + why); }
                    else if (want == 0 && mp != MarketPosition.Flat) Flat(why, te);
                }
            }
            if (slot == 384) Flat("15:55", te);
            if (slot == RTH - 1)
            {
                nbLastClose = Close[0]; bool full = true;
                for (int k = 0; k < RTH; k++) if (double.IsNaN(nbToday[k])) { full = false; break; }
                if (full) { nbHist.Add(nbToday); if (nbHist.Count > 60) nbHist.RemoveAt(0); }
            }
        }
    }
}
