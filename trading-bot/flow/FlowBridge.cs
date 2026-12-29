// FlowBridge - NinjaTrader 8 indicator. Sends the chart instrument's live trades and order book (DOM) to the Edge Lab
// "Flow" page on the same PC over a local WebSocket (ws://127.0.0.1:8765). Display only: it places no orders.
// Install: NinjaTrader 8 -> New -> NinjaScript Editor -> Indicators -> right-click -> New Indicator -> name it FlowBridge
//          -> replace everything with this file -> F5 (compile). Then: a 1-minute NQ chart -> Indicators -> FlowBridge.
//          For history turn ON "Tick Replay" in the chart's Data Series settings. Only the last "Tick history (hours)"
//          of trades is kept (footprint / bubbles / ladder); older days go as plain 1-minute candles (fast to load).
// Protocol (JSON text frames, one array per send; sent the moment data arrives, or batched over FlushMs if > 0):
//   [<unix ms>,<price>,<size>,1|-1|0]                                      trade (last = aggressor: 1 buy at ask, -1 sell at bid)
//   {"k":"b","t":<minute start ms>,"o":..,"h":..,"l":..,"c":..,"v":..}    1-minute candle (history only, before the trades)
//   {"k":"p","t":<minute start ms>,"l":[<tick>,<bid>,<ask>,<tick step>,<bid>,<ask>,..]}  volume per price of an older minute
//                 (after the candles; "Profile history (days)" trading days before the trades; tick = price / tick size)
//   {"k":"e"}                                                              end of history for this client
//   {"k":"d","sd":"a"|"b","op":0|1|2,"i":<level>,"p":<price>,"s":<size>}  order book (op 0 add, 1 update, 2 remove)
//   {"k":"i","sym":"NQ 12-26","tick":0.25,"pv":20,"nb":<candles>,"nt":<trades>}  instrument + history size, sent on connect
// 23 Dec 2026 ORDERS (off by default): with "Trading enabled" on, Flow can send brackets for the accounts listed in
// "Allowed accounts" (default Sim101 only). Entry market or limit; stop + target are real NinjaTrader orders (OCO), placed
// the moment the entry fills, at the distance Flow asked for FROM THE FILL PRICE - so they stay on even if Flow closes.
// Every command is checked here again: allowed account, NQ/MNQ/ES/MES of this chart's expiry, size <= "Max contracts",
// stop below / target above the price for a long (mirror for a short). A rejected stop flattens that trade at once.
//   Flow -> bridge: {"cmd":"br","id","acct","sym":"MNQ","side":1|-1,"qty","type":"MKT"|"LMT","px","sl":<pts>,"tp":<pts>}
//                   {"cmd":"mv","id","w":"sl"|"tp"|"e","px"}  {"cmd":"close","id"}  {"cmd":"flat","acct"}
//                   {"cmd":"be","id"} stop to entry  {"cmd":"trail","id","pts"} (0 = off)  {"cmd":"part","id"} half out at market
//                   {"cmd":"lim","acct","usd"} Flow's daily loss limit (can only make the bridge's tighter)
//   Daily loss lock: realized + open P&L of the account <= -limit -> everything on that index flattened, new orders refused
//   until 18:00 New York. Trailing stop and auto breakeven (abe=1 on "br": stop to entry at +1R) run HERE, on every price.
//   bridge -> Flow: {"k":"br","id","acct","sym","side","qty","st":"pending|open|closed|cancelled|rejected","e","sl","tp","x","why","err"}
//                   {"k":"pos","acct","sym","q":<signed>,"avg"}   {"k":"err","id","err"}
// 22 Dec 2026 speed rework: trades kept by time (TickHours) instead of a huge count, compact trade arrays (about half the
// bytes), candles for older days, and a new client gets the history and then every live message without a gap.
#region Using declarations
using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.ComponentModel.DataAnnotations;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using NinjaTrader.Cbi;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
#endregion

namespace NinjaTrader.NinjaScript.Indicators
{
    public class FlowBridge : Indicator
    {
        private TcpListener listener;
        private Thread acceptThread, flushThread;
        private class Client { public NetworkStream Ns; public volatile bool Ready; public long SnapSeq; public readonly List<string> Pend = new List<string>(); public readonly object Lk = new object(); }
        private struct Tk { public long Ts, Seq; public string Msg; }
        private readonly List<Client> clients = new List<Client>();
        private readonly object clientLock = new object();
        private readonly ConcurrentQueue<KeyValuePair<long, string>> queue = new ConcurrentQueue<KeyValuePair<long, string>>();  // key = trade seq (0 = book)
        private readonly List<Tk> backlog = new List<Tk>();                  // trades of the last TickHours (sent to new clients)
        private readonly List<string> candles = new List<string>();          // closed 1-minute candles (sent to new clients first)
        private struct Pm { public long T; public string Msg; }
        private readonly List<Pm> profMins = new List<Pm>();                 // closed minutes: volume per price, one short message each
        private readonly SortedDictionary<int, double[]> profCur = new SortedDictionary<int, double[]>();   // the minute being built: tick -> bid, ask
        private long profT = -1;
        private readonly object backlogLock = new object();
        private long seq;
        private volatile bool running;
        private readonly AutoResetEvent wake = new AutoResetEvent(false);   // set on every new message: send at once, no timer wait
        private static readonly CultureInfo IC = CultureInfo.InvariantCulture;
        private static readonly DateTime Epoch = new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc);

        [NinjaScriptProperty, Range(1024, 65535), Display(Name = "Port", Order = 1, GroupName = "FlowBridge")]
        public int Port { get; set; }

        [NinjaScriptProperty, Range(0, 1000), Display(Name = "Batch window (ms, 0 = send at once)", Order = 2, GroupName = "FlowBridge", Description = "0 = every trade is sent the moment it arrives (lowest delay). A few ms groups bursts into fewer frames.")]
        public int FlushMs { get; set; }

        [NinjaScriptProperty, Range(0, 5000000), Display(Name = "Max trades kept for new clients", Order = 3, GroupName = "FlowBridge")]
        public int MaxBacklog { get; set; }

        [NinjaScriptProperty, Range(1, 720), Display(Name = "Tick history (hours)", Order = 5, GroupName = "FlowBridge", Description = "Trades kept for footprint / bubbles / ladder. 24 = about one day. More = slower to load in the browser.")]
        public int TickHours { get; set; }

        [NinjaScriptProperty, Range(0, 365), Display(Name = "Candle history (days)", Order = 6, GroupName = "FlowBridge", Description = "1-minute candles sent for older days (needs a 1-minute chart). 0 = off.")]
        public int CandleDays { get; set; }

        [Range(0, 20), Display(Name = "Profile history (days)", Order = 7, GroupName = "FlowBridge", Description = "Trading days before the tick history that also get volume per price (for drawn volume profiles). Needs Tick Replay and enough days loaded on the chart. 0 = off.")]
        public int ProfileDays { get; set; }

        [NinjaScriptProperty, Display(Name = "Trading enabled", Order = 10, GroupName = "Orders", Description = "Off = Flow can only look. On = Flow can send brackets to the allowed accounts.")]
        public bool TradingEnabled { get; set; }

        [NinjaScriptProperty, Display(Name = "Allowed accounts (comma)", Order = 11, GroupName = "Orders", Description = "Account names Flow may trade, comma separated. APEX* = every account starting with APEX. Nothing else is touched.")]
        public string AllowedAccounts { get; set; }

        [NinjaScriptProperty, Range(1, 50), Display(Name = "Max contracts per order", Order = 12, GroupName = "Orders")]
        public int MaxContracts { get; set; }

        [NinjaScriptProperty, Range(0, 100000), Display(Name = "Daily loss limit $ (0 = off)", Order = 13, GroupName = "Orders", Description = "Realized + open P&L of the account at or below minus this: flatten and refuse new orders until 18:00 New York.")]
        public int DailyLossLimit { get; set; }

        [NinjaScriptProperty, Display(Name = "NinjaTrader time zone (Windows id)", Order = 4, GroupName = "FlowBridge", Description = "Same as Tools > Options > General > Time zone. Eastern Standard Time = New York, Israel Standard Time = Israel, UTC = UTC.")]
        public string TimeZoneId { get; set; }

        protected override void OnStateChange()
        {
            if (State == State.SetDefaults)
            {
                Description = "Streams live trades and DOM to the Edge Lab Flow page (ws://127.0.0.1:Port). Display only.";
                Name = "FlowBridge";
                Calculate = Calculate.OnEachTick;
                IsOverlay = true;
                IsSuspendedWhileInactive = false;
                Port = 8765; FlushMs = 0; MaxBacklog = 3000000; TimeZoneId = "Eastern Standard Time"; TickHours = 24; CandleDays = 20; ProfileDays = 3;
                TradingEnabled = false; AllowedAccounts = "Sim101"; MaxContracts = 10; DailyLossLimit = 300;
            }
            else if (State == State.DataLoaded)
            {
                running = true;
                // NinjaTrader often builds the new instance (chart reload, Playback date change) BEFORE it terminates the
                // old one, so the port can still be taken for a moment: keep trying to bind in the background.
                acceptThread = new Thread(AcceptLoop) { IsBackground = true, Name = "FlowBridgeAccept" }; acceptThread.Start();
                flushThread = new Thread(FlushLoop) { IsBackground = true, Name = "FlowBridgeFlush" }; flushThread.Start();
            }
            else if (State == State.Terminated)
            {
                running = false; wake.Set();
                lock (brLock) { foreach (var a in hooked) { try { a.OrderUpdate -= OnOrderUpdate; a.PositionUpdate -= OnPositionUpdate; a.ExecutionUpdate -= OnExecUpdate; } catch { } } hooked.Clear(); }
                try { if (listener != null) listener.Stop(); } catch { }
                lock (clientLock) { foreach (var c in clients) { try { c.Ns.Close(); } catch { } } clients.Clear(); }
            }
        }

        // closed 1-minute candles for the days before the trade history (NinjaTrader stamps a bar with its END time)
        protected override void OnBarUpdate()
        {
            if (CandleDays <= 0 || CurrentBar < 1 || !IsFirstTickOfBar) return;
            if (BarsPeriod.BarsPeriodType != BarsPeriodType.Minute || BarsPeriod.Value != 1) return;
            string c = string.Format(IC, "{{\"k\":\"b\",\"t\":{0},\"o\":{1},\"h\":{2},\"l\":{3},\"c\":{4},\"v\":{5}}}",
                Ms(Time[1]) - 60000, Open[1], High[1], Low[1], Close[1], Volume[1]);
            lock (backlogLock)
            {
                candles.Add(c); int cap = CandleDays * 1440;
                if (candles.Count > cap + cap / 10) candles.RemoveRange(0, candles.Count - cap);
            }
        }

        // sums the trades of each minute per price (called under backlogLock, trades come in time order)
        private void AddProfile(long ts, double price, double vol, int a)
        {
            long t = ts - ts % 60000L;
            if (t != profT)
            {
                if (profT >= 0 && t > profT && profCur.Count > 0)
                {
                    var sb = new StringBuilder("{\"k\":\"p\",\"t\":").Append(profT).Append(",\"l\":["); int last = 0; bool first = true;
                    foreach (var kv in profCur)
                    {
                        if (!first) sb.Append(','); first = false;
                        sb.Append(kv.Key - last).Append(',').Append(kv.Value[0].ToString(IC)).Append(',').Append(kv.Value[1].ToString(IC)); last = kv.Key;
                    }
                    profMins.Add(new Pm { T = profT, Msg = sb.Append("]}").ToString() });
                    int cap = ProfileDays * 1380 + TickHours * 60;           // 1380 = minutes in one trading day
                    if (profMins.Count > cap + 600) profMins.RemoveRange(0, profMins.Count - cap);
                }
                profCur.Clear(); profT = t;
            }
            int k = (int)Math.Round(price / TickSize); double[] v;
            if (!profCur.TryGetValue(k, out v)) profCur[k] = v = new double[2];
            if (a < 0) v[0] += vol; else if (a > 0) v[1] += vol; else { v[0] += vol / 2; v[1] += vol / 2; }
        }

        private int FirstAtOrAfter(long t)       // backlog is in time order: binary search
        {
            int lo = 0, hi = backlog.Count;
            while (lo < hi) { int m = (lo + hi) >> 1; if (backlog[m].Ts < t) lo = m + 1; else hi = m; }
            return lo;
        }

        // NinjaTrader stamps ticks in ITS time zone (Tools > Options > General > Time zone), not the PC's, so convert from
        // that zone (setting "NinjaTrader time zone"; default New York) instead of ToUniversalTime().
        private TimeZoneInfo ntTz;
        private long Ms(DateTime t)
        {
            if (ntTz == null) { try { ntTz = TimeZoneInfo.FindSystemTimeZoneById(TimeZoneId); } catch { ntTz = TimeZoneInfo.Local; } }
            if (t.Kind == DateTimeKind.Utc) return (long)(t - Epoch).TotalMilliseconds;
            return (long)(TimeZoneInfo.ConvertTimeToUtc(DateTime.SpecifyKind(t, DateTimeKind.Unspecified), ntTz) - Epoch).TotalMilliseconds;
        }

        protected override void OnMarketData(MarketDataEventArgs e)
        {
            if (e.MarketDataType != MarketDataType.Last) return;
            int a = e.Ask > 0 && e.Price >= e.Ask ? 1 : e.Bid > 0 && e.Price <= e.Bid ? -1 : 0;
            long ts = Ms(e.Time); lastPx = e.Price;
            if (TradingEnabled && State == State.Realtime && Environment.TickCount - manageT > 200 && !managing) { manageT = Environment.TickCount; managing = true; ThreadPool.QueueUserWorkItem(_ => { try { ManageBrs(); } catch (Exception ex) { Print("FlowBridge manage: " + ex.Message); } finally { managing = false; } }); }
            string msg = string.Format(IC, "[{0},{1},{2},{3}]", ts, e.Price, e.Volume, a);
            bool live = State == State.Realtime;
            lock (backlogLock)
            {
                long s = ++seq;
                if (ProfileDays > 0) AddProfile(ts, e.Price, e.Volume, a);
                backlog.Add(new Tk { Ts = ts, Seq = s, Msg = msg });
                // keep only the last TickHours. Trimmed in one big step (30 min over), not one item per trade: RemoveRange
                // shifts the whole list, and doing that on every trade would stall NinjaTrader's data thread
                long cut = ts - (long)TickHours * 3600000L;
                if (backlog[0].Ts < cut - 1800000L) backlog.RemoveRange(0, FirstAtOrAfter(cut));
                if (MaxBacklog > 0 && backlog.Count > MaxBacklog + MaxBacklog / 10) backlog.RemoveRange(0, backlog.Count - MaxBacklog);
                if (live) queue.Enqueue(new KeyValuePair<long, string>(s, msg));
            }
            if (live) wake.Set();
        }

        protected override void OnMarketDepth(MarketDepthEventArgs e)
        {
            if (e.MarketDataType != MarketDataType.Ask && e.MarketDataType != MarketDataType.Bid) return;
            int op = e.Operation == Operation.Add ? 0 : e.Operation == Operation.Update ? 1 : 2;
            queue.Enqueue(new KeyValuePair<long, string>(0, string.Format(IC, "{{\"k\":\"d\",\"sd\":\"{0}\",\"op\":{1},\"i\":{2},\"p\":{3},\"s\":{4}}}",
                e.MarketDataType == MarketDataType.Ask ? "a" : "b", op, e.Position, e.Price, e.Volume)));
            wake.Set();
        }

        // ------------------------------------------------------------------ orders (only with Trading enabled)
        private class Br { public string Id, Sym, St = "pending", Why = "", Err = ""; public Account Acct; public Instrument Inst; public int Side, Qty; public Order E, Sl, Tp, X; public double SlOff, TpOff, SlPx, TpPx, Fill, ExitPx, Trail, R1, Rz; public bool Abe, BeDone; public int TrailT; public readonly List<Order> Parts = new List<Order>(), Adds = new List<Order>(); }
        private volatile bool managing; private int manageT, pnlT, pnlErrT;
        private readonly Dictionary<string, string> lockDay = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        private readonly Dictionary<string, double> flowLim = new Dictionary<string, double>(StringComparer.OrdinalIgnoreCase);
        private static string TradeDay() { TimeZoneInfo ny; try { ny = TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time"); } catch { ny = TimeZoneInfo.Local; } return TimeZoneInfo.ConvertTimeFromUtc(DateTime.UtcNow, ny).AddHours(6).ToString("yyyy-MM-dd"); }   // new day at 18:00 NY
        private double LossLimit(Account a) { double l = DailyLossLimit, f; if (flowLim.TryGetValue(a.Name, out f) && f > 0) l = l > 0 ? Math.Min(l, f) : f; return l; }
        private bool IsLocked(Account a) { string d; lock (lockDay) return lockDay.TryGetValue(a.Name, out d) && d == TradeDay(); }
        private readonly Dictionary<string, Br> brs = new Dictionary<string, Br>();
        private readonly List<Account> hooked = new List<Account>();
        private readonly object brLock = new object();
        private volatile bool lastSet; private double lastPxV;
        private double lastPx { get { return lastPxV; } set { lastPxV = value; lastSet = true; } }
        private static readonly Regex KV = new Regex("\"(\\w+)\"\\s*:\\s*(?:\"([^\"]*)\"|(-?[0-9.eE+]+))");
        private static string Esc(string s) { return (s ?? "").Replace("\\", "\\\\").Replace("\"", "'"); }

        private List<Account> AllowedAccts()
        {
            var names = new HashSet<string>((AllowedAccounts ?? "").Split(',').Select(x => x.Trim()).Where(x => x.Length > 0), StringComparer.OrdinalIgnoreCase);
            // exact account name OR the name shown in Control Center > Accounts > Display name
            // "APEX*" = every account whose name (or display name) starts with APEX
            var pre = names.Where(x => x.EndsWith("*") && x.Length > 1).Select(x => x.TrimEnd('*')).ToList();
            Func<string, bool> ok = n => !string.IsNullOrEmpty(n) && (names.Contains(n) || pre.Any(p => n.StartsWith(p, StringComparison.OrdinalIgnoreCase)));
            lock (Account.All) return Account.All.Where(a => ok(a.Name) || ok(a.DisplayName)).ToList();
        }
        private void HookAccounts()
        {
            lock (brLock) foreach (var a in AllowedAccts()) if (!hooked.Contains(a)) { a.OrderUpdate += OnOrderUpdate; a.PositionUpdate += OnPositionUpdate; a.ExecutionUpdate += OnExecUpdate; hooked.Add(a); }
        }
        private void OutMsg(string json) { queue.Enqueue(new KeyValuePair<long, string>(0, json)); wake.Set(); }   // one message; FlushLoop wraps the batch in [ ]
        private void FailMsg(string id, string err) { Print("FlowBridge order: " + err); OutMsg(string.Format(IC, "{{\"k\":\"err\",\"id\":\"{0}\",\"err\":\"{1}\"}}", Esc(id), Esc(err))); }
        private void PushBr(Br b)
        {
            OutMsg(string.Format(IC, "{{\"k\":\"br\",\"id\":\"{0}\",\"acct\":\"{1}\",\"sym\":\"{2}\",\"side\":{3},\"qty\":{4},\"st\":\"{5}\",\"e\":{6},\"sl\":{7},\"tp\":{8},\"x\":{9},\"why\":\"{10}\",\"err\":\"{11}\",\"lmt\":{12},\"tr\":{13},\"abe\":{14},\"be\":{15},\"rz\":{16}}}",
                Esc(b.Id), Esc(b.Acct.Name), b.Sym, b.Side, b.Qty, b.St, b.Fill, b.SlPx, b.TpPx, b.ExitPx, b.Why, Esc(b.Err), b.E != null && b.E.OrderType == OrderType.Limit ? b.E.LimitPrice : 0,
                b.Trail, b.Abe ? 1 : 0, b.BeDone ? 1 : 0, b.Rz));
        }
        private void PushPos(Account a, Position p)
        {
            int q = p.MarketPosition == MarketPosition.Long ? p.Quantity : p.MarketPosition == MarketPosition.Short ? -p.Quantity : 0;
            OutMsg(string.Format(IC, "{{\"k\":\"pos\",\"acct\":\"{0}\",\"sym\":\"{1}\",\"q\":{2},\"avg\":{3}}}", Esc(a.Name), p.Instrument.MasterInstrument.Name, q, q == 0 ? 0 : p.AveragePrice));
        }
        private void PushAllState()
        {
            foreach (var a in AllowedAccts()) { Position[] ps; lock (a.Positions) ps = a.Positions.ToArray(); foreach (var p in ps) if (SameIndex(p.Instrument)) PushPos(a, p); }
            lock (brLock) foreach (var b in brs.Values) PushBr(b);
        }
        private static string Root(string n) { return n == "MNQ" || n == "MES" ? n.Substring(1) : n; }    // MNQ -> NQ, MES -> ES
        private bool SameIndex(Instrument i) { return Root(i.MasterInstrument.Name) == Root(Instrument.MasterInstrument.Name); }
        private Instrument ResolveSym(string sym)
        {
            string[] ok = { "NQ", "MNQ", "ES", "MES" }; if (!ok.Contains(sym)) return null;
            if (Root(sym) != Root(Instrument.MasterInstrument.Name)) return null;   // only the same index as this chart
            return Instrument.GetInstrument(sym + " " + Instrument.Expiry.ToString("MM-yy", IC));
        }
        private double Rt(Instrument i, double px) { return i.MasterInstrument.RoundToTickSize(px); }
        private bool SideOk(int side, double stop, double target, double px) { return side > 0 ? (stop < px && (target <= 0 || target > px)) : (stop > px && (target <= 0 || target < px)); }

        private void ReadLoop(Client c)
        {
            try
            {
                var ns = c.Ns;
                while (running)
                {
                    int b0 = ns.ReadByte(), b1 = ns.ReadByte(); if (b0 < 0 || b1 < 0) break;
                    int op = b0 & 0x0F; long len = b1 & 0x7F; bool masked = (b1 & 0x80) != 0;
                    if (len == 126) { var x = ReadN(ns, 2); len = (x[0] << 8) | x[1]; }
                    else if (len == 127) { var x = ReadN(ns, 8); len = 0; for (int i = 0; i < 8; i++) len = (len << 8) | x[i]; }
                    if (len > 1 << 20) break;
                    byte[] mask = masked ? ReadN(ns, 4) : null, data = ReadN(ns, (int)len);
                    if (masked) for (int i = 0; i < data.Length; i++) data[i] ^= mask[i % 4];
                    if (op == 8) break;
                    if (op == 1) { string t = Encoding.UTF8.GetString(data); ThreadPool.QueueUserWorkItem(_ => OnCommand(t)); }
                }
            }
            catch { }
        }
        private static byte[] ReadN(NetworkStream ns, int n)
        {
            var b = new byte[n]; int got = 0;
            while (got < n) { int r = ns.Read(b, got, n - got); if (r <= 0) throw new Exception("closed"); got += r; }
            return b;
        }

        private void OnCommand(string json)
        {
            var v = new Dictionary<string, string>();
            foreach (Match m in KV.Matches(json)) v[m.Groups[1].Value] = m.Groups[2].Success && m.Groups[2].Length > 0 || !m.Groups[3].Success ? m.Groups[2].Value : m.Groups[3].Value;
            string cmd, id; v.TryGetValue("cmd", out cmd); if (!v.TryGetValue("id", out id)) id = "";
            Func<string, double> num = k => { string x; double d; return v.TryGetValue(k, out x) && double.TryParse(x, NumberStyles.Float, IC, out d) ? d : double.NaN; };
            try
            {
                if (!TradingEnabled) { FailMsg(id, "Trading is OFF in FlowBridge (indicator settings > Orders > Trading enabled)"); return; }
                HookAccounts();
                if (cmd == "br") NewBracket(id, v, num);
                else if (cmd == "mv") MoveBr(id, v.ContainsKey("w") ? v["w"] : "", num("px"));
                else if (cmd == "close") CloseBr(id);
                else if (cmd == "flat") FlatAcct(v.ContainsKey("acct") ? v["acct"] : "");
                else if (cmd == "state") PushAllState();
                else if (cmd == "be") { Br b = GetBr(id); if (b == null || b.St != "open") FailMsg(id, "breakeven needs an open trade"); else MoveBr(id, "sl", b.Fill); }
                else if (cmd == "trail") { Br b = GetBr(id); double pts = num("pts"); if (b == null || b.St != "open") FailMsg(id, "trail needs an open trade"); else { b.Trail = pts > 0 ? pts : 0; PushBr(b); } }
                else if (cmd == "part") HalfOut(id);
                else if (cmd == "mvo") MoveOrder(v.ContainsKey("acct") ? v["acct"] : "", v.ContainsKey("oid") ? v["oid"] : "", num("px"));
                else if (cmd == "cxo") CancelOrder(v.ContainsKey("acct") ? v["acct"] : "", v.ContainsKey("oid") ? v["oid"] : "");
                else if (cmd == "flatsym") { string an, sy; v.TryGetValue("acct", out an); v.TryGetValue("sym", out sy); var a = AllowedAccts().FirstOrDefault(x => x.Name.Equals(an ?? "", StringComparison.OrdinalIgnoreCase)); var i = ResolveSym(sy ?? ""); if (a == null || i == null) FailMsg("", "cannot close " + sy); else a.Flatten(new[] { i }); }
                else if (cmd == "lim") { string an; v.TryGetValue("acct", out an); double u = num("usd"); lock (lockDay) { flowLim[an ?? ""] = u > 0 ? u : 0; lockDay.Remove(an ?? ""); } PushPnl(true); }   // a new limit re-checks the lock: still past it = locked again at once
            }
            catch (Exception ex) { FailMsg(id, ex.Message); }
        }

        private void NewBracket(string id, Dictionary<string, string> v, Func<string, double> num)
        {
            string an, sym, typ; v.TryGetValue("acct", out an); v.TryGetValue("sym", out sym); v.TryGetValue("type", out typ);
            var acct = AllowedAccts().FirstOrDefault(a => a.Name.Equals(an ?? "", StringComparison.OrdinalIgnoreCase));
            if (acct == null) { FailMsg(id, "account '" + an + "' is not in Allowed accounts"); return; }
            if (IsLocked(acct)) { FailMsg(id, "DAILY LOSS LIMIT hit - no new orders until 18:00 New York"); return; }
            var inst = ResolveSym(sym ?? ""); if (inst == null) { FailMsg(id, "symbol " + sym + " not allowed on this chart"); return; }
            int side = (int)num("side"), qty = (int)num("qty"); double slOff = num("sl"), tpOff = num("tp"), px = num("px");
            if (side != 1 && side != -1) { FailMsg(id, "bad side"); return; }
            if (qty < 1 || qty > MaxContracts) { FailMsg(id, "size " + qty + " is over Max contracts (" + MaxContracts + ")"); return; }
            if (!(slOff > 0)) { FailMsg(id, "every order needs a stop"); return; }
            if (!lastSet) { FailMsg(id, "no live price yet"); return; }
            bool lmt = typ == "LMT"; double refPx = lmt ? Rt(inst, px) : lastPx;
            if (lmt && !(refPx > 0)) { FailMsg(id, "bad limit price"); return; }
            if (lmt && Math.Abs(refPx - lastPx) > 0.02 * lastPx) { FailMsg(id, "limit price too far from the market"); return; }
            lock (brLock) if (brs.ContainsKey(id)) { FailMsg(id, "duplicate order id"); return; }
            // one position per account + symbol, like TradingView: the same side ADDS to the open trade (average price, one
            // stop + target for all of it); the opposite side is refused - it would net the position but leave the open
            // trade's stop / target working, and that order could later open a position nobody asked for.
            Br same, opp; lock (brLock) { opp = brs.Values.FirstOrDefault(x => (x.St == "open" || x.St == "pending") && x.Acct == acct && x.Sym == sym && x.Side != side); same = brs.Values.FirstOrDefault(x => x.St == "open" && x.Acct == acct && x.Sym == sym && x.Side == side); }
            if (opp != null) { FailMsg(id, "You have a " + (opp.Side > 0 ? "LONG" : "SHORT") + " " + sym + " " + (opp.St == "open" ? "open" : "working") + " - close it first (x / Close), then trade the other way"); return; }
            if (same != null)
            {
                if (lmt) { FailMsg(id, "adding with a limit is not supported - use market BUY / SELL to add"); return; }
                if (same.Qty + qty > MaxContracts) { FailMsg(id, "adding " + qty + " would make " + (same.Qty + qty) + " - over Max contracts (" + MaxContracts + ")"); return; }
                var add = acct.CreateOrder(inst, side > 0 ? OrderAction.Buy : OrderAction.SellShort, OrderType.Market, OrderEntry.Manual, TimeInForce.Day, qty, 0, 0, "", "FlowA", Core.Globals.MaxDate, null);
                lock (brLock) same.Adds.Add(add);
                acct.Submit(new[] { add });
                return;
            }
            var b = new Br { Id = id, Sym = sym, Acct = acct, Inst = inst, Side = side, Qty = qty, SlOff = slOff, TpOff = tpOff > 0 ? tpOff : 0, Abe = num("abe") == 1 };
            b.SlPx = Rt(inst, refPx - side * slOff); b.TpPx = b.TpOff > 0 ? Rt(inst, refPx + side * b.TpOff) : 0;
            var act = side > 0 ? OrderAction.Buy : OrderAction.SellShort;
            b.E = acct.CreateOrder(inst, act, lmt ? OrderType.Limit : OrderType.Market, OrderEntry.Manual, TimeInForce.Day, qty, lmt ? refPx : 0, 0, "", "FlowE", Core.Globals.MaxDate, null);
            lock (brLock) brs[id] = b;
            PushBr(b);
            acct.Submit(new[] { b.E });
        }

        private void PlaceExits(Br b)
        {
            var act = b.Side > 0 ? OrderAction.Sell : OrderAction.BuyToCover; string oco = "FB" + b.Id + DateTime.Now.Ticks;
            b.Sl = b.Acct.CreateOrder(b.Inst, act, OrderType.StopMarket, OrderEntry.Manual, TimeInForce.Gtc, b.Qty, 0, b.SlPx, b.TpPx > 0 ? oco : "", "FlowSL", Core.Globals.MaxDate, null);
            if (b.TpPx > 0) b.Tp = b.Acct.CreateOrder(b.Inst, act, OrderType.Limit, OrderEntry.Manual, TimeInForce.Gtc, b.Qty, b.TpPx, 0, oco, "FlowTP", Core.Globals.MaxDate, null);
            b.Acct.Submit(b.Tp != null ? new[] { b.Sl, b.Tp } : new[] { b.Sl });
        }

        private void OnOrderUpdate(object sender, OrderEventArgs e)
        {
            Br hit = null;
            lock (brLock) foreach (var b in brs.Values) if (e.Order == b.E || e.Order == b.Sl || e.Order == b.Tp || e.Order == b.X || b.Parts.Contains(e.Order) || b.Adds.Contains(e.Order)) { hit = b; break; }
            if (SameIndex(e.Order.Instrument)) PushOrders(true);
            if (hit == null) return;
            var o = e.Order; var st = e.OrderState; bool bad = st == OrderState.Rejected || st == OrderState.Cancelled;
            if (o == hit.E)
            {
                if (st == OrderState.Filled && hit.St == "pending")
                {
                    hit.Fill = e.AverageFillPrice; hit.Qty = e.Filled > 0 ? e.Filled : hit.Qty; hit.St = "open";
                    if (hit.SlOff > 0 && hit.E.OrderType == OrderType.Market) { hit.SlPx = Rt(hit.Inst, hit.Fill - hit.Side * hit.SlOff); if (hit.TpOff > 0) hit.TpPx = Rt(hit.Inst, hit.Fill + hit.Side * hit.TpOff); }
                    hit.R1 = Math.Abs(hit.Fill - hit.SlPx);
                    var h = hit; ThreadPool.QueueUserWorkItem(_ => { try { PlaceExits(h); } catch (Exception ex) { FailMsg(h.Id, "stop not placed: " + ex.Message + " - flattening"); EmergencyExit(h); } });
                }
                else if (bad && hit.St == "pending") { hit.St = st == OrderState.Rejected ? "rejected" : "cancelled"; hit.Err = e.Comment ?? ""; }
            }
            else if (hit.Adds.Contains(o))
            {
                if (st == OrderState.Filled && hit.St == "open")
                {
                    int q = e.Filled; hit.Fill = (hit.Fill * hit.Qty + e.AverageFillPrice * q) / (hit.Qty + q); hit.Qty += q;
                    var chg = new List<Order>(); foreach (var x in new[] { hit.Sl, hit.Tp }) if (IsWorking(x)) { x.QuantityChanged = hit.Qty; chg.Add(x); }
                    var h = hit; if (chg.Count > 0) ThreadPool.QueueUserWorkItem(_ => { try { h.Acct.Change(chg.ToArray()); } catch (Exception ex) { FailMsg(h.Id, "stop / target not resized: " + ex.Message + " - check NinjaTrader"); } });
                }
                else if (st == OrderState.Rejected) hit.Err = "add rejected: " + (e.Comment ?? "");
            }
            else if (hit.Parts.Contains(o))
            {
                if (st == OrderState.Filled) hit.Rz += (e.AverageFillPrice - hit.Fill) * hit.Side * e.Filled * hit.Inst.MasterInstrument.PointValue;
                else if (st == OrderState.Rejected) hit.Err = "half-out rejected: " + (e.Comment ?? "");
            }
            else if (o == hit.Sl || o == hit.Tp || o == hit.X)
            {
                if (st == OrderState.Filled) { hit.ExitPx = e.AverageFillPrice; hit.St = "closed"; hit.Why = o == hit.Sl ? "sl" : o == hit.Tp ? "tp" : "manual"; }
                else if (o == hit.Sl && st == OrderState.Rejected && hit.St == "open") { hit.Err = "stop rejected: " + (e.Comment ?? "") + " - flattening"; var h = hit; ThreadPool.QueueUserWorkItem(_ => EmergencyExit(h)); }
            }
            PushBr(hit);
        }
        private void OnPositionUpdate(object sender, PositionEventArgs e) { if (SameIndex(e.Position.Instrument)) PushPos(e.Position.Account, e.Position); }

        private bool IsWorking(Order o) { return o != null && (o.OrderState == OrderState.Working || o.OrderState == OrderState.Accepted || o.OrderState == OrderState.Submitted || o.OrderState == OrderState.ChangeSubmitted || o.OrderState == OrderState.ChangePending || o.OrderState == OrderState.TriggerPending); }
        private void EmergencyExit(Br b)
        {
            try
            {
                var w = new[] { b.Sl, b.Tp }.Where(IsWorking).ToArray(); if (w.Length > 0) b.Acct.Cancel(w);
                b.X = b.Acct.CreateOrder(b.Inst, b.Side > 0 ? OrderAction.Sell : OrderAction.BuyToCover, OrderType.Market, OrderEntry.Manual, TimeInForce.Day, b.Qty, 0, 0, "", "FlowX", Core.Globals.MaxDate, null);
                b.Acct.Submit(new[] { b.X });
            }
            catch (Exception ex) { FailMsg(b.Id, "EXIT FAILED - close it in NinjaTrader now: " + ex.Message); }
        }

        private void MoveBr(string id, string which, double px)
        {
            Br b; lock (brLock) brs.TryGetValue(id, out b);
            if (b == null) { FailMsg(id, "unknown order"); return; }
            if (!(px > 0)) { FailMsg(id, "bad price"); return; }
            px = Rt(b.Inst, px);
            if (which == "e")
            {
                if (b.St != "pending" || b.E.OrderType != OrderType.Limit || !IsWorking(b.E)) { FailMsg(id, "entry can only move while the limit is working"); return; }
                double d = px - b.E.LimitPrice; b.E.LimitPriceChanged = px; b.Acct.Change(new[] { b.E }); b.SlPx = Rt(b.Inst, b.SlPx + d); if (b.TpPx > 0) b.TpPx = Rt(b.Inst, b.TpPx + d); PushBr(b); return;
            }
            double refPx = b.St == "pending" && b.E.OrderType == OrderType.Limit ? b.E.LimitPrice : lastPx;
            if (which == "sl")
            {
                if (!SideOk(b.Side, px, 0, refPx)) { FailMsg(id, "stop must stay " + (b.Side > 0 ? "below" : "above") + " the price"); PushBr(b); return; }
                b.SlPx = px; if (b.St == "pending") b.SlOff = 0;
                if (IsWorking(b.Sl)) { b.Sl.StopPriceChanged = px; b.Acct.Change(new[] { b.Sl }); }
            }
            else if (which == "tp")
            {
                if (!SideOk(b.Side, b.Side > 0 ? refPx - 1e9 : refPx + 1e9, px, refPx)) { FailMsg(id, "target must stay " + (b.Side > 0 ? "above" : "below") + " the price"); PushBr(b); return; }
                b.TpPx = px; if (b.St == "pending") b.TpOff = 0;
                if (IsWorking(b.Tp)) { b.Tp.LimitPriceChanged = px; b.Acct.Change(new[] { b.Tp }); }
            }
            PushBr(b);
        }

        // every working order on this index (Flow's own and any other: DOM, chart trader, an old session), so Flow can draw,
        // move and cancel them - nothing is ever left invisible
        private int ordT;
        private void PushOrders(bool force)
        {
            if (!force && Environment.TickCount - ordT < 400) return; ordT = Environment.TickCount;
            foreach (var a in AllowedAccts())
            {
                Order[] os; lock (a.Orders) os = a.Orders.Where(o => IsWorking(o) && SameIndex(o.Instrument)).ToArray();
                var sb = new StringBuilder(); bool first = true;
                foreach (var o in os)
                {
                    string br = ""; lock (brLock) foreach (var b in brs.Values) if (o == b.Sl || o == b.Tp || o == b.E) { br = b.Id; break; }
                    bool stp = o.OrderType == OrderType.StopMarket || o.OrderType == OrderType.StopLimit;
                    int side = o.OrderAction == OrderAction.Buy || o.OrderAction == OrderAction.BuyToCover ? 1 : -1;
                    if (!first) sb.Append(','); first = false;
                    sb.Append(string.Format(IC, "{{\"oid\":\"{0}\",\"sym\":\"{1}\",\"side\":{2},\"qty\":{3},\"type\":\"{4}\",\"px\":{5},\"br\":\"{6}\"}}",
                        Esc(o.OrderId), o.Instrument.MasterInstrument.Name, side, o.Quantity - o.Filled, stp ? "STP" : o.OrderType == OrderType.Limit ? "LMT" : "MKT", stp ? o.StopPrice : o.LimitPrice, Esc(br)));
                }
                OutMsg(string.Format(IC, "{{\"k\":\"ords\",\"acct\":\"{0}\",\"list\":[{1}]}}", Esc(a.Name), sb.ToString()));
            }
        }
        // fills (any source) for the entry / exit arrows on the chart: today's at connect, then each new one
        private string ExJson(Account a, IEnumerable<Execution> xs)
        {
            var sb = new StringBuilder(); bool first = true;
            foreach (var x in xs)
            {
                if (x == null || x.Instrument == null || !SameIndex(x.Instrument)) continue;
                if (!first) sb.Append(','); first = false;
                sb.Append(string.Format(IC, "{{\"id\":\"{0}\",\"sym\":\"{1}\",\"side\":{2},\"q\":{3},\"px\":{4},\"ts\":{5}}}",
                    Esc(x.ExecutionId), x.Instrument.MasterInstrument.Name, x.MarketPosition == MarketPosition.Long ? 1 : -1, x.Quantity, x.Price, Ms(x.Time)));
            }
            return first ? null : string.Format(IC, "{{\"k\":\"ex\",\"acct\":\"{0}\",\"list\":[{1}]}}", Esc(a.Name), sb.ToString());
        }
        private void PushExecs()
        {
            foreach (var a in AllowedAccts())
            {
                Execution[] xs; lock (a.Executions) xs = a.Executions.Where(x => x.Time > DateTime.Now.AddHours(-30)).ToArray();
                string j = ExJson(a, xs); if (j != null) OutMsg(j);
            }
        }
        private void OnExecUpdate(object sender, ExecutionEventArgs e)
        {
            try { var x = e.Execution; if (x == null) return; string j = ExJson(x.Account, new[] { x }); if (j != null) OutMsg(j); } catch (Exception ex) { Print("FlowBridge exec: " + ex.Message); }
        }

        private Order FindOrder(Account a, string oid) { lock (a.Orders) return a.Orders.FirstOrDefault(o => o.OrderId == oid && IsWorking(o)); }
        private void MoveOrder(string an, string oid, double px)
        {
            var a = AllowedAccts().FirstOrDefault(x => x.Name.Equals(an ?? "", StringComparison.OrdinalIgnoreCase)); var o = a == null ? null : FindOrder(a, oid);
            if (o == null) { FailMsg("", "that order is no longer working"); PushOrders(true); return; }
            px = Rt(o.Instrument, px);
            if (o.OrderType == OrderType.StopMarket || o.OrderType == OrderType.StopLimit) o.StopPriceChanged = px; else o.LimitPriceChanged = px;
            lock (brLock) foreach (var b in brs.Values) { if (o == b.Sl) b.SlPx = px; if (o == b.Tp) b.TpPx = px; }
            a.Change(new[] { o });
        }
        private void CancelOrder(string an, string oid)
        {
            var a = AllowedAccts().FirstOrDefault(x => x.Name.Equals(an ?? "", StringComparison.OrdinalIgnoreCase)); var o = a == null ? null : FindOrder(a, oid);
            if (o == null) { FailMsg("", "that order is no longer working"); PushOrders(true); return; }
            a.Cancel(new[] { o });
        }

        private Br GetBr(string id) { Br b; lock (brLock) brs.TryGetValue(id, out b); return b; }

        // half out at market; the stop and target keep protecting the rest
        private void HalfOut(string id)
        {
            Br b = GetBr(id); if (b == null || b.St != "open") { FailMsg(id, "half-out needs an open trade"); return; }
            if (b.Qty < 2) { FailMsg(id, "half-out needs 2+ contracts (this trade has " + b.Qty + ")"); return; }
            int q = b.Qty / 2, rest = b.Qty - q;
            var chg = new List<Order>(); foreach (var o in new[] { b.Sl, b.Tp }) if (IsWorking(o)) { o.QuantityChanged = rest; chg.Add(o); }
            if (chg.Count > 0) b.Acct.Change(chg.ToArray());
            var p = b.Acct.CreateOrder(b.Inst, b.Side > 0 ? OrderAction.Sell : OrderAction.BuyToCover, OrderType.Market, OrderEntry.Manual, TimeInForce.Day, q, 0, 0, "", "FlowP", Core.Globals.MaxDate, null);
            lock (brLock) b.Parts.Add(p); b.Qty = rest; PushBr(b);
            b.Acct.Submit(new[] { p });
        }

        // every ~200 ms on live prices: auto breakeven at +1R, trailing stop, daily loss lock
        private void ManageBrs()
        {
            double px = lastPx; Br[] open; lock (brLock) open = brs.Values.Where(x => x.St == "open").ToArray();
            foreach (var b in open)
            {
                if (!IsWorking(b.Sl)) continue; double tick = b.Inst.MasterInstrument.TickSize, want = double.NaN;
                if (b.Abe && !b.BeDone && b.R1 > 0 && (px - b.Fill) * b.Side >= b.R1) { b.BeDone = true; if ((b.Fill - b.SlPx) * b.Side > 0) want = b.Fill; }
                if (b.Trail > 0) { double t = Rt(b.Inst, px - b.Side * b.Trail); if ((t - (double.IsNaN(want) ? b.SlPx : want)) * b.Side >= tick && Environment.TickCount - b.TrailT > 300) want = t; }
                if (!double.IsNaN(want) && (want - b.SlPx) * b.Side > 0 && (px - want) * b.Side > 0)
                { b.TrailT = Environment.TickCount; b.SlPx = Rt(b.Inst, want); b.Sl.StopPriceChanged = b.SlPx; b.Acct.Change(new[] { b.Sl }); PushBr(b); }
            }
            PushPnl(false); PushOrders(false);
        }
        private void PushPnl(bool force)
        {
            if (!force && Environment.TickCount - pnlT < 1000) return; pnlT = Environment.TickCount;
            foreach (var a in AllowedAccts())
            {
                double r = 0, u = 0, lim = LossLimit(a);
                try { r = a.Get(AccountItem.RealizedProfitLoss, Currency.UsDollar); u = a.Get(AccountItem.UnrealizedProfitLoss, Currency.UsDollar); }
                catch (Exception ex) { if (Environment.TickCount - pnlErrT > 30000) { pnlErrT = Environment.TickCount; FailMsg("", "P&L read failed on " + a.Name + ": " + ex.Message); } }
                if (lim > 0 && r + u <= -lim && !IsLocked(a))
                {
                    lock (lockDay) lockDay[a.Name] = TradeDay();
                    FailMsg("", "DAILY LOSS LIMIT $" + lim + " hit on " + a.Name + " - flattened, no new orders until 18:00 New York");
                    try { FlatAcct(a.Name); } catch (Exception ex) { FailMsg("", "FLATTEN FAILED - close it in NinjaTrader now: " + ex.Message); }
                }
                OutMsg(string.Format(IC, "{{\"k\":\"pnl\",\"acct\":\"{0}\",\"r\":{1},\"u\":{2},\"lim\":{3},\"lock\":{4}}}", Esc(a.Name), Math.Round(r, 2), Math.Round(u, 2), lim, IsLocked(a) ? "true" : "false"));
            }
        }

        private void CloseBr(string id)
        {
            Br b; lock (brLock) brs.TryGetValue(id, out b);
            if (b == null) { FailMsg(id, "unknown order"); return; }
            if (b.St == "pending") { if (IsWorking(b.E)) b.Acct.Cancel(new[] { b.E }); return; }
            if (b.St == "open") EmergencyExit(b);
        }

        private void FlatAcct(string an)
        {
            var acct = AllowedAccts().FirstOrDefault(a => a.Name.Equals(an ?? "", StringComparison.OrdinalIgnoreCase)); if (acct == null) { FailMsg("", "account not allowed"); return; }
            var insts = new List<Instrument>(); foreach (var s in new[] { "NQ", "MNQ", "ES", "MES" }) { var i = ResolveSym(s); if (i != null) insts.Add(i); }
            acct.Flatten(insts);                                          // closes the positions and cancels the working orders of these instruments
        }

        // ------------------------------------------------------------------ WebSocket (minimal RFC 6455 server, text frames)
        private void AcceptLoop()
        {
            int tries = 0;
            while (running && listener == null)
            {
                try { var l = new TcpListener(IPAddress.Loopback, Port); l.Start(); listener = l; Print("FlowBridge: listening on ws://127.0.0.1:" + Port); }
                catch (Exception ex) { if (tries++ % 20 == 0) Print("FlowBridge: port " + Port + " busy, retrying (" + ex.Message + ")"); Thread.Sleep(500); }
            }
            while (running)
            {
                Client c = null;
                try
                {
                    TcpClient tc = listener.AcceptTcpClient();
                    tc.NoDelay = true; tc.SendBufferSize = 1 << 20;
                    NetworkStream ns = tc.GetStream();
                    if (!Handshake(ns)) { tc.Close(); continue; }
                    // snapshot + register in one step: live messages after the snapshot are held for this client (Pend) and
                    // sent right after the history, so nothing is missed and nothing is sent twice
                    c = new Client { Ns = ns }; string[] cs, ts, ps;
                    lock (backlogLock)
                    {
                        long t0 = backlog.Count > 0 ? backlog[0].Ts - backlog[0].Ts % 60000L : long.MaxValue;       // minutes with trades do not need it
                        ps = profMins.Where(x => x.T < t0).Select(x => x.Msg).ToArray();
                        cs = candles.ToArray(); ts = new string[backlog.Count];
                        for (int i = 0; i < ts.Length; i++) ts[i] = backlog[i].Msg;
                        c.SnapSeq = seq;
                        lock (clientLock) clients.Add(c);
                    }
                    string info = string.Format(IC, "{{\"k\":\"i\",\"sym\":\"{0}\",\"tick\":{1},\"pv\":{2},\"nb\":{3},\"nt\":{4},\"trade\":{5},\"accts\":[{6}],\"max\":{7}}}",
                        Instrument.FullName, Instrument.MasterInstrument.TickSize, Instrument.MasterInstrument.PointValue, cs.Length + ps.Length, ts.Length,
                        TradingEnabled ? "true" : "false", string.Join(",", AllowedAccts().Select(a => "\"" + Esc(a.Name) + "\"")), MaxContracts);
                    Send(ns, "[" + info + "]");
                    for (int i = 0; i < cs.Length; i += 20000) Send(ns, "[" + string.Join(",", cs, i, Math.Min(20000, cs.Length - i)) + "]");
                    for (int i = 0; i < ps.Length; i += 1000) Send(ns, "[" + string.Join(",", ps, i, Math.Min(1000, ps.Length - i)) + "]");
                    for (int i = 0; i < ts.Length; i += 50000) Send(ns, "[" + string.Join(",", ts, i, Math.Min(50000, ts.Length - i)) + "]");
                    Send(ns, "[{\"k\":\"e\"}]");
                    var rt = new Thread(() => ReadLoop(c)) { IsBackground = true, Name = "FlowBridgeRead" }; rt.Start();
                    // never let the order / P&L side drop the chart connection: an error here is printed and shown in Flow
                    if (TradingEnabled) { try { HookAccounts(); PushAllState(); PushOrders(true); PushExecs(); } catch (Exception ex) { FailMsg("", "orders state: " + ex.Message); } try { PushPnl(true); } catch (Exception ex) { FailMsg("", "P&L: " + ex.Message); } }
                    while (true)
                    {
                        string[] p;
                        lock (c.Lk) { if (c.Pend.Count == 0) { c.Ready = true; break; } p = c.Pend.ToArray(); c.Pend.Clear(); }
                        foreach (string m in p) Send(ns, m);
                    }
                }
                catch
                {
                    if (c != null) { lock (clientLock) clients.Remove(c); try { c.Ns.Close(); } catch { } }
                    if (!running) return;
                }
            }
        }

        private static bool Handshake(NetworkStream ns)
        {
            var buf = new byte[8192]; int n = ns.Read(buf, 0, buf.Length);
            string req = Encoding.UTF8.GetString(buf, 0, n);
            string key = null;
            foreach (string line in req.Split(new[] { "\r\n" }, StringSplitOptions.None))
                if (line.StartsWith("Sec-WebSocket-Key:", StringComparison.OrdinalIgnoreCase)) key = line.Substring(18).Trim();
            if (key == null) return false;
            string accept;
            using (var sha = SHA1.Create())
                accept = Convert.ToBase64String(sha.ComputeHash(Encoding.UTF8.GetBytes(key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11")));
            byte[] resp = Encoding.UTF8.GetBytes("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " + accept + "\r\n\r\n");
            ns.Write(resp, 0, resp.Length);
            return true;
        }

        private static void Send(NetworkStream ns, string text)
        {
            byte[] p = Encoding.UTF8.GetBytes(text); byte[] h;
            if (p.Length < 126) h = new byte[] { 0x81, (byte)p.Length };
            else if (p.Length <= ushort.MaxValue) h = new byte[] { 0x81, 126, (byte)(p.Length >> 8), (byte)p.Length };
            else { h = new byte[10]; h[0] = 0x81; h[1] = 127; long L = p.Length; for (int i = 0; i < 8; i++) h[9 - i] = (byte)(L >> (8 * i)); }
            ns.Write(h, 0, h.Length); ns.Write(p, 0, p.Length);
        }

        private void FlushLoop()
        {
            var sb = new StringBuilder(); var items = new List<KeyValuePair<long, string>>();
            while (running)
            {
                wake.WaitOne(250);                       // wakes the moment a trade / book change arrives
                if (FlushMs > 0) Thread.Sleep(FlushMs);  // optional batch window
                if (queue.IsEmpty) continue;
                items.Clear(); KeyValuePair<long, string> kv;
                while (queue.TryDequeue(out kv)) items.Add(kv);
                string payload = Join(sb, items, -1);
                lock (clientLock)
                {
                    for (int i = clients.Count - 1; i >= 0; i--)
                    {
                        Client c = clients[i];
                        try
                        {
                            if (c.Ready) { Send(c.Ns, payload); continue; }
                            lock (c.Lk)
                            {
                                if (c.Ready) Send(c.Ns, payload);
                                else { string p = Join(sb, items, c.SnapSeq); if (p != null) c.Pend.Add(p); }   // still loading history
                            }
                        }
                        catch { try { c.Ns.Close(); } catch { } clients.RemoveAt(i); }
                    }
                }
            }
        }

        // "[a,b,...]" of the queued messages; trades already in a client's history snapshot (seq <= after) are left out
        private static string Join(StringBuilder sb, List<KeyValuePair<long, string>> items, long after)
        {
            sb.Clear(); sb.Append('['); bool first = true;
            foreach (var kv in items)
            {
                if (after >= 0 && kv.Key != 0 && kv.Key <= after) continue;
                if (!first) sb.Append(','); sb.Append(kv.Value); first = false;
            }
            if (first) return null;
            sb.Append(']'); return sb.ToString();
        }
    }
}
