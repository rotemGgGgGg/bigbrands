// Flow desktop: the same Flow (edge-lab/public/flow) in its own window. No browser, no server window.
// Files come from the repo folder when it exists, so a `git pull` updates the app without a rebuild;
// otherwise from the copy packed inside the exe.
const { app, BrowserWindow, Menu, shell } = require("electron");
const http = require("http"), fs = require("fs"), path = require("path");

const PORT = 3017;                                   // fixed, so Flow's saved settings (localStorage) stay put
const REPO = process.env.FLOW_DIR || path.join(process.env.USERPROFILE || "", "bigbrands", "trading-bot", "edge-lab", "public");
const DEV = path.join(__dirname, "..", "edge-lab", "public");
const PACKED = path.join(process.resourcesPath || "", "public");
const ROOT = [REPO, DEV, PACKED].find(p => p && fs.existsSync(path.join(p, "flow", "index.html")));   // edge-lab/public: serves /flow and /img
const TYPES = { ".webp": "image/webp", ".jpg": "image/jpeg", ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
  ".json": "application/json", ".png": "image/png", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".ico": "image/x-icon" };

// speed: never slow Flow down when the window is behind another one; use the GPU even on blocklisted drivers
app.commandLine.appendSwitch("disable-renderer-backgrounding");
app.commandLine.appendSwitch("disable-background-timer-throttling");
app.commandLine.appendSwitch("disable-backgrounding-occluded-windows");
app.commandLine.appendSwitch("ignore-gpu-blocklist");
app.commandLine.appendSwitch("enable-gpu-rasterization");
app.commandLine.appendSwitch("enable-zero-copy");

if (!app.requestSingleInstanceLock()) app.quit();

function serve() {
  return new Promise((resolve, reject) => {
    const srv = http.createServer((req, res) => {
      let p = decodeURIComponent((req.url || "/").split("?")[0]);
      if (p === "/" || p === "/flow" || p === "/flow/") p = "/flow/index.html";
      if (!p.startsWith("/flow/") && !p.startsWith("/img/")) { res.writeHead(404); return res.end(); }
      const f = path.normalize(path.join(ROOT, p));
      if (!f.startsWith(ROOT)) { res.writeHead(403); return res.end(); }
      fs.readFile(f, (err, buf) => {
        if (err) { res.writeHead(404); return res.end(); }
        res.writeHead(200, { "Content-Type": TYPES[path.extname(f)] || "application/octet-stream", "Cache-Control": "no-store" });
        res.end(buf);
      });
    });
    srv.on("error", reject);
    srv.listen(PORT, "127.0.0.1", () => resolve(srv));
  });
}

const STATE = path.join(app.getPath("userData"), "window.json");
function loadState() { try { return JSON.parse(fs.readFileSync(STATE, "utf8")); } catch { return { width: 1600, height: 950, max: true }; } }

async function main() {
  if (!ROOT) { require("electron").dialog.showErrorBox("Flow", "Flow files not found.\nExpected: " + REPO); return app.quit(); }
  try { await serve(); } catch (e) { require("electron").dialog.showErrorBox("Flow", "Port " + PORT + " is busy - is Flow already open?\n" + e.message); return app.quit(); }
  const st = loadState();
  const win = new BrowserWindow({
    width: st.width, height: st.height, x: st.x, y: st.y, backgroundColor: "#070b14", title: "Flow", show: false,
    autoHideMenuBar: true,
    webPreferences: { backgroundThrottling: false, contextIsolation: true, nodeIntegration: false, spellcheck: false }
  });
  Menu.setApplicationMenu(null);
  if (st.max) win.maximize();
  win.once("ready-to-show", () => win.show());
  win.webContents.setWindowOpenHandler(({ url }) => { shell.openExternal(url); return { action: "deny" }; });
  win.webContents.on("before-input-event", (e, i) => {
    if (i.type !== "keyDown") return;
    if (i.key === "F11") { win.setFullScreen(!win.isFullScreen()); e.preventDefault(); }
    else if (i.key === "F5" || (i.control && i.key.toLowerCase() === "r")) { win.webContents.reloadIgnoringCache(); e.preventDefault(); }
    else if (i.key === "F12") { win.webContents.toggleDevTools(); e.preventDefault(); }
  });
  win.on("close", () => { const b = win.getNormalBounds(); try { fs.writeFileSync(STATE, JSON.stringify({ ...b, max: win.isMaximized() })); } catch {} });
  win.loadURL(`http://127.0.0.1:${PORT}/flow/index.html`);
  if (process.env.FLOW_SHOT) win.webContents.once("did-finish-load", () => setTimeout(async () => {   // self-check: screenshot, then quit
    const img = await win.webContents.capturePage(); fs.writeFileSync(process.env.FLOW_SHOT, img.toPNG());
    const info = await win.webContents.executeJavaScript("JSON.stringify({title: document.title, canvas: !!document.querySelector('#cv'), gpu: (() => { try { const c = document.createElement('canvas').getContext('webgl2'); return !!c; } catch { return false; } })()})");
    console.log("FLOW_SELFCHECK " + info + " root=" + ROOT); app.quit();
  }, 4000));
}

app.on("second-instance", () => { const w = BrowserWindow.getAllWindows()[0]; if (w) { if (w.isMinimized()) w.restore(); w.focus(); } });
app.whenReady().then(main);
app.on("window-all-closed", () => app.quit());
