// Edge Lab intro: ~10 s on black, once per browser session. Click, tap or any key skips it.
// 0-3.2 s  logo draws itself + "Edge Lab" + loading bar · 3.4-6.4 s built by ✳ · deployed on ♥ · 6.6-9.4 s welcome · fade.
(() => {
  try { if (sessionStorage.getItem("edge.intro") === "1") return; sessionStorage.setItem("edge.intro", "1"); } catch { /* private mode: play it */ }
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches, T = reduce ? 0.35 : 1;
  const claude = `<svg viewBox="0 0 32 32" width="34" height="34" aria-label="Claude"><g stroke="#d97757" stroke-width="3" stroke-linecap="round">${[0, 30, 60, 90, 120, 150].map((a) => { const r = a * Math.PI / 180; return `<line x1="${16 - 12 * Math.cos(r)}" y1="${16 - 12 * Math.sin(r)}" x2="${16 + 12 * Math.cos(r)}" y2="${16 + 12 * Math.sin(r)}"/>`; }).join("")}</g></svg>`;
  const lovable = `<svg viewBox="0 0 32 32" width="34" height="34" aria-label="Lovable"><defs><linearGradient id="ilg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ff8a3d"/><stop offset=".5" stop-color="#ff3d77"/><stop offset="1" stop-color="#7a5cff"/></linearGradient></defs><path d="M16 28S4 20.5 4 12.2A6.4 6.4 0 0 1 16 8.6a6.4 6.4 0 0 1 12 3.6C28 20.5 16 28 16 28z" fill="url(#ilg)"/></svg>`;
  const css = `
  #edge-intro{position:fixed;inset:0;z-index:99999;background:#000;display:grid;place-items:center;color:#f4f4f5;font-family:Geist,Inter,system-ui,sans-serif;cursor:pointer;transition:opacity ${0.9 * T}s ease;overflow:hidden}
  #edge-intro.out{opacity:0;pointer-events:none}
  #edge-intro .scene{position:absolute;display:flex;flex-direction:column;align-items:center;gap:22px;opacity:0;transform:translateY(10px);transition:opacity ${0.7 * T}s ease,transform ${0.9 * T}s cubic-bezier(.2,.7,.2,1)}
  #edge-intro .scene.on{opacity:1;transform:none} #edge-intro .scene.off{opacity:0;transform:translateY(-10px)}
  #edge-intro .mark{width:150px;height:150px;display:grid;place-items:center;background:radial-gradient(circle,rgba(var(--accent-rgb,239,75,75),.2),transparent 62%)}
  #edge-intro .mark i{display:block;width:100%;height:100%;background:linear-gradient(135deg,var(--accent,#ef4b4b),var(--accent-2,#b3323a));-webkit-mask:url(img/edge-lab-logo.png) center/contain no-repeat;mask:url(img/edge-lab-logo.png) center/contain no-repeat;clip-path:inset(0 100% 0 0);animation:ei-wipe ${1.5 * T}s cubic-bezier(.6,0,.2,1) ${0.25 * T}s forwards}
  #edge-intro .name{font-size:clamp(40px,8vw,72px);font-weight:600;letter-spacing:-.045em;display:flex}
  #edge-intro .name span{opacity:0;transform:translateY(8px);animation:ei-up ${0.5 * T}s ease forwards}
  #edge-intro .bar{width:min(260px,60vw);height:2px;background:#18181b;border-radius:2px;overflow:hidden}
  #edge-intro .bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--accent-2),var(--accent));animation:ei-load ${2.6 * T}s cubic-bezier(.4,0,.2,1) ${0.2 * T}s forwards}
  #edge-intro .pct{font-family:"Geist Mono",ui-monospace,monospace;font-size:12px;letter-spacing:.2em;color:#6b6b73}
  #edge-intro .row{display:flex;gap:44px;align-items:center;font-size:15px;color:#a1a1aa;letter-spacing:.02em}
  #edge-intro .row div{display:flex;align-items:center;gap:12px;opacity:0;animation:ei-up ${0.6 * T}s ease forwards}
  #edge-intro .row div:nth-child(2){animation-delay:${0.5 * T}s} #edge-intro .row svg{filter:drop-shadow(0 0 14px rgba(255,255,255,.08))}
  #edge-intro .hello{font-size:clamp(34px,6vw,60px);font-weight:500;letter-spacing:-.035em}
  #edge-intro .hello em{font-style:normal;background:linear-gradient(90deg,var(--fg),var(--accent));-webkit-background-clip:text;background-clip:text;color:transparent}
  #edge-intro .sub{color:#6b6b73;font-size:14px;letter-spacing:.04em}
  #edge-intro .skip{position:absolute;bottom:24px;right:28px;font-family:"Geist Mono",ui-monospace,monospace;font-size:11px;letter-spacing:.18em;color:#3f3f46}
  #edge-intro .glow{position:absolute;width:620px;height:620px;border-radius:50%;background:radial-gradient(circle,rgba(var(--accent-rgb,231,71,71),.13),transparent 65%);filter:blur(20px);animation:ei-breathe ${6 * T}s ease-in-out infinite}
  @keyframes ei-wipe{to{clip-path:inset(0 0 0 0)}} @keyframes ei-up{to{opacity:1;transform:none}} @keyframes ei-load{to{width:100%}}
  @keyframes ei-breathe{0%,100%{transform:scale(.9);opacity:.7}50%{transform:scale(1.08);opacity:1}}`;
  const st = document.createElement("style"); st.textContent = css; document.head.append(st);
  const el = document.createElement("div"); el.id = "edge-intro"; el.setAttribute("role", "presentation");
  el.innerHTML = `<div class="glow"></div>
    <div class="scene" id="ei1"><div class="mark"><i role="img" aria-label="Edge Lab"></i></div>
      <div class="name">${[..."Edge Lab"].map((c, i) => `<span style="animation-delay:${(0.9 + i * 0.07) * T}s">${c === " " ? "&nbsp;" : c}</span>`).join("")}</div>
      <div class="bar"><i></i></div><div class="pct" id="eipct">LOADING 0%</div></div>
    <div class="scene" id="ei2"><div class="row"><div>built by ${claude}</div><div>deployed on ${lovable}</div></div></div>
    <div class="scene" id="ei3"><div class="hello">Welcome, <em>Mr. Rotem.</em></div><div class="sub">your edge is ready</div></div>
    <div class="skip">CLICK TO SKIP</div>`;
  const mount = () => document.body.append(el);
  document.body ? mount() : document.addEventListener("DOMContentLoaded", mount);
  const timers = [], at = (s, f) => timers.push(setTimeout(f, s * 1000 * T)), $ = (id) => el.querySelector(id);
  let done = false;
  const finish = () => { if (done) return; done = true; timers.forEach(clearTimeout); el.classList.add("out"); setTimeout(() => { el.remove(); st.remove(); }, 1000 * T); };
  at(0.05, () => $("#ei1").classList.add("on"));
  const t0 = performance.now(), pct = () => { if (done) return; const p = Math.min(100, Math.round(((performance.now() - t0) / (2800 * T)) * 100)); const n = $("#eipct"); if (n) n.textContent = `LOADING ${p}%`; if (p < 100) requestAnimationFrame(pct); else if (n) n.textContent = "READY"; };
  requestAnimationFrame(pct);
  at(3.2, () => { $("#ei1").classList.replace("on", "off"); });
  at(3.6, () => $("#ei2").classList.add("on"));
  at(6.3, () => { $("#ei2").classList.replace("on", "off"); });
  at(6.7, () => $("#ei3").classList.add("on"));
  at(9.6, finish);
  el.addEventListener("click", finish); addEventListener("keydown", finish, { once: true });
})();
