/* Site chrome shared by every storefront page: header, category row, side menu,
   search, footer, and the product tile. Loaded right after <header id="header">
   so the header is in place before first paint. */
(function () {
  "use strict";
  const d = document, root = d.documentElement;
  const THEME_KEY = "bigbrands.theme";
  try { const t = localStorage.getItem(THEME_KEY); if (t) root.dataset.theme = t; } catch {}

  const PHONE = "050-880-8076", WA = "https://wa.me/972508808076", MAIL = "bigbrands10@gmail.com";
  const CATS = ["מחשבים חדשים", "יד שנייה", "באנדלים", "מסכים", "אביזרים"];

  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const ils = (n) => Number(n).toLocaleString("he-IL") + " ₪";
  const products = () => (window.Store?.getProducts?.() || window.SITE_DATA?.products || []);
  const catUrl = (c) => "products.html?category=" + encodeURIComponent(c);
  const productUrl = (p) => "product.html?id=" + encodeURIComponent(p.id);
  const svg = (path, size = 22, sw = 1.7) =>
    `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${path}</svg>`;
  const I = {
    menu: svg('<path d="M4 7h16M4 12h16M4 17h16"/>'),
    search: svg('<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/>'),
    user: svg('<circle cx="12" cy="8" r="3.6"/><path d="M5 20c.6-3.6 3.4-5.4 7-5.4s6.400 1.800 7 5.400"/>'),
    sun: '<span class="i-sun">' + svg('<circle cx="12" cy="12" r="3.8"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.600 5.600 7 7M17 17l1.400 1.400M18.400 5.600 17 7M7 17l-1.400 1.400"/>') + "</span>",
    moon: '<span class="i-moon">' + svg('<path d="M20 14.500A8 8 0 0 1 9.500 4a8 8 0 1 0 10.500 10.500Z"/>') + "</span>",
    bag: svg('<path d="M6 8h12l1 12H5L6 8Z"/><path d="M9 8V7a3 3 0 0 1 6 0v1"/>'),
    close: svg('<path d="M6 6l12 12M18 6 6 18"/>'),
    plus: '<span class="i-plus">' + svg('<path d="M12 5v14M5 12h14"/>', 18, 2) + "</span>",
    check: '<span class="i-check">' + svg('<path d="m5 12 5 5 9-10"/>', 18, 2.2) + "</span>",
    laptop: '<path d="M5 6.500h14v9H5zM2.500 18.500h19"/>',
    desktop: '<path d="M4 5h16v11H4zM9 20h6M12 16v4"/>',
  };

  /* ---------- product tile ---------- */
  const isDesktop = (p) => /נייח|mini|tiny|micro|sff|desk|station|centre|מסך|monitor/i.test((p.name || "") + " " + (p.specs || "").split("|")[0]);
  const placeholder = (kind) => `<svg class="device" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${kind === "desktop" ? I.desktop : I.laptop}</svg>`;
  function media(p, eager) {
    const kind = isDesktop(p) ? "desktop" : "laptop";
    if (!p.image) return placeholder(kind);
    return `<img class="device" src="${esc(p.image)}" alt="${esc(p.name)}" decoding="async"${eager ? "" : ' loading="lazy"'} data-kind="${kind}" onerror="BB.fallback(this)" />`;
  }
  function fallback(img) {
    const t = d.createElement("template");
    t.innerHTML = placeholder(img.dataset.kind);
    img.replaceWith(t.content.firstElementChild);
  }
  function shortSpecs(p) {
    const parts = String(p.specs || "").split("|").map((s) => s.replace(/\([^)]*\)/g, "").trim()).filter(Boolean);
    // each part is isolated so mixed Hebrew/Latin specs keep their order
    return (parts.length >= 4 ? parts.slice(1, 4) : parts.slice(0, 3)).map((x) => `<bdi>${esc(x)}</bdi>`).join(" · ");
  }
  function card(p, opt = {}) {
    const tag = opt.tag ?? p.badge;
    const sale = /מבצע|חיסכון/.test(tag || "");
    const url = productUrl(p);
    return `<article class="p-card" data-id="${esc(p.id)}">
      <div class="p-top">
        ${tag ? `<span class="p-tag${sale ? " sale" : ""}">${esc(tag)}</span>` : ""}
        <a class="p-media" href="${url}" tabindex="-1" aria-hidden="true">${media(p)}</a>
        <button class="add" type="button" data-id="${esc(p.id)}" aria-label="הוספה לעגלה: ${esc(p.name)}" title="הוספה לעגלה">${I.plus}${I.check}</button>
      </div>
      <a class="pname" href="${url}">${esc(p.name)}</a>
      <div class="pspecs">${shortSpecs(p)}</div>
      <div class="pprice${p.wasPrice ? " sale" : ""}"><span class="pnow">${p.price ? ils(p.price) : "לבירור מחיר"}</span>${p.wasPrice ? `<s class="pwas">${ils(p.wasPrice)}</s>` : ""}</div>
    </article>`;
  }
  function match(p, query) {
    const hay = [p.name, p.brand, p.mpn, p.category, p.specs].join(" ").toLowerCase();
    return query.toLowerCase().split(/\s+/).filter(Boolean).every((w) => hay.includes(w));
  }
  window.BB = { esc, ils, card, media, fallback, match, products, productUrl, catUrl, shortSpecs };

  /* ---------- header ---------- */
  const header = d.getElementById("header");
  if (header) {
    header.innerHTML = `
      <div class="hd">
        <div class="hd-side">
          <button class="hd-btn has-label" id="menuBtn" type="button" aria-haspopup="dialog" aria-expanded="false" aria-label="תפריט">${I.menu}<span>תפריט</span></button>
          <button class="hd-btn" id="searchBtn" type="button" aria-expanded="false" aria-label="חיפוש">${I.search}</button>
        </div>
        <a class="logo" href="index.html" aria-label="BIG BRANDS — לדף הבית"><img class="logo-img" src="assets/logo.png" alt="BIG BRANDS — Computing for Business" width="138" height="46" /></a>
        <div class="hd-side hd-end">
          <a class="hd-btn" href="/admin/" aria-label="כניסה לחשבון" title="כניסה">${I.user}</a>
          <button class="hd-btn" id="themeToggle" type="button" aria-label="מצב כהה / בהיר" title="מצב כהה / בהיר">${I.sun}${I.moon}</button>
          <button class="hd-btn" id="cartBtn" type="button" aria-label="עגלת קניות" title="עגלת קניות">${I.bag}<span class="count" id="cartCount" hidden>0</span></button>
        </div>
      </div>
      <div class="search-panel" id="searchPanel" hidden>
        <div class="search-inner">
          <form class="search-form" id="searchForm" role="search" action="products.html">
            <input id="searchInput" name="search" type="search" placeholder="מה מחפשים? דגם, מותג, מק״ט…" autocomplete="off" aria-label="חיפוש מוצרים" />
            <button aria-label="חפש">${I.search}</button>
          </form>
          <div class="search-results" id="searchResults"></div>
        </div>
      </div>`;

    const here = new URLSearchParams(location.search).get("category");
    const nav = d.createElement("nav");
    nav.className = "hd-nav"; nav.setAttribute("aria-label", "קטגוריות");
    nav.innerHTML = [`<a href="products.html"${/products/.test(location.pathname) && !location.search ? ' aria-current="page"' : ""}>כל המוצרים</a>`]
      .concat(CATS.map((c) => `<a href="${catUrl(c)}"${here === c ? ' aria-current="page"' : ""}>${c}</a>`)).join("");
    header.after(nav);

    d.getElementById("themeToggle").onclick = () => {
      const next = root.dataset.theme === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try { localStorage.setItem(THEME_KEY, next); } catch {}
    };

    const count = d.getElementById("cartCount");
    new MutationObserver(() => { count.hidden = !(Number(count.textContent) > 0); }).observe(count, { childList: true, characterData: true, subtree: true });

    /* search */
    const panel = d.getElementById("searchPanel"), input = d.getElementById("searchInput"),
      results = d.getElementById("searchResults"), sBtn = d.getElementById("searchBtn");
    const renderResults = () => {
      const q = input.value.trim();
      if (!q) {
        results.innerHTML = `<div class="pills" style="justify-content:flex-start;padding-block:16px 0">${CATS.map((c) => `<a class="pill" href="${catUrl(c)}">${c}</a>`).join("")}</div>`;
        return;
      }
      const found = products().filter((p) => match(p, q));
      results.innerHTML = found.length
        ? found.slice(0, 6).map((p) => `<a class="search-row" href="${productUrl(p)}"><span class="thumb">${p.image ? `<img src="${esc(p.image)}" alt="" onerror="this.remove()" />` : ""}</span><b>${esc(p.name)}</b><span>${p.price ? ils(p.price) : ""}</span></a>`).join("")
          + (found.length > 6 ? `<a class="search-all" href="products.html?search=${encodeURIComponent(q)}">לכל ${found.length} התוצאות</a>` : "")
        : `<p class="search-note">לא מצאנו מוצרים עבור "${esc(q)}". אפשר לנסות שם מותג או דגם.</p>`;
    };
    const setSearch = (open) => {
      panel.hidden = !open; sBtn.setAttribute("aria-expanded", String(open));
      if (!open) return;
      if (!products().length && !d.querySelector("script[data-bb-data]")) {
        const s = d.createElement("script"); s.src = "js/data.js"; s.dataset.bbData = "1"; s.onload = renderResults; d.head.appendChild(s);
      }
      renderResults(); input.focus();
    };
    sBtn.onclick = () => setSearch(panel.hidden);
    input.oninput = renderResults;
    d.getElementById("searchForm").onsubmit = (e) => { if (!input.value.trim()) e.preventDefault(); };
    d.addEventListener("click", (e) => { if (!panel.hidden && !header.contains(e.target)) setSearch(false); });

    /* side menu */
    let scrim, drawer;
    const mBtn = d.getElementById("menuBtn");
    function buildDrawer() {
      const list = products(), n = (f) => list.filter(f).length;
      const brands = [...new Set(list.map((p) => p.brand).filter(Boolean))];
      scrim = d.createElement("div"); scrim.className = "drawer-scrim";
      drawer = d.createElement("aside"); drawer.className = "drawer";
      drawer.setAttribute("role", "dialog"); drawer.setAttribute("aria-label", "תפריט");
      const cnt = (x) => (list.length ? `<small>${x}</small>` : "");
      drawer.innerHTML = `
        <div class="drawer-head"><span>תפריט</span><button class="hd-btn" type="button" data-close aria-label="סגירה">${I.close}</button></div>
        <nav class="drawer-sec">
          <a class="drawer-link" href="products.html">כל המוצרים ${cnt(list.length)}</a>
          ${CATS.map((c) => `<a class="drawer-link" href="${catUrl(c)}">${c} ${cnt(n((p) => p.category === c))}</a>`).join("")}
        </nav>
        ${brands.length ? `<nav class="drawer-sec small"><h3>מותגים</h3>${brands.map((b) => `<a class="drawer-link" href="products.html?brand=${encodeURIComponent(b)}">${esc(b)} ${cnt(n((p) => p.brand === b))}</a>`).join("")}</nav>` : ""}
        <nav class="drawer-sec small"><h3>שירות לקוחות</h3>
          <a class="drawer-link" href="tel:${PHONE.replace(/-/g, "")}">${PHONE}</a>
          <a class="drawer-link" href="${WA}" target="_blank" rel="noopener">WhatsApp</a>
          <a class="drawer-link" href="shipping.html">משלוחים</a>
          <a class="drawer-link" href="warranty.html">אחריות</a>
          <a class="drawer-link" href="returns.html">ביטולים והחזרות</a>
        </nav>`;
      d.body.append(scrim, drawer);
      scrim.onclick = () => setMenu(false);
      drawer.querySelector("[data-close]").onclick = () => setMenu(false);
    }
    function setMenu(open) {
      if (open && !drawer) buildDrawer();
      if (!drawer) return;
      // next frame, so a freshly inserted drawer animates in
      requestAnimationFrame(() => { scrim.classList.toggle("open", open); drawer.classList.toggle("open", open); });
      d.body.classList.toggle("is-locked", open);
      mBtn.setAttribute("aria-expanded", String(open));
      if (open) setSearch(false); else mBtn.focus();
    }
    mBtn.onclick = () => setMenu(true);
    d.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      if (!panel.hidden) { setSearch(false); sBtn.focus(); }
      if (drawer?.classList.contains("open")) setMenu(false);
    });
  }

  /* tick on the tile's add button (cart.js does the adding) */
  d.addEventListener("click", (e) => {
    const b = e.target.closest?.(".p-card .add");
    if (!b) return;
    b.classList.add("done");
    setTimeout(() => b.classList.remove("done"), 1100);
  }, true);

  /* ---------- footer ---------- */
  function footer() {
    const f = d.getElementById("footer");
    if (!f) return;
    f.innerHTML = `
      <div class="container footer-grid">
        <div>
          <img class="ft-logo" src="assets/logo.png" alt="BIG BRANDS" width="120" height="40" loading="lazy" />
          <p class="ft-about">מחשבים חדשים ומחודשים, מסכים ופתרונות מחשוב לעסק ולבית.</p>
        </div>
        <div>
          <h4>שירות לקוחות</h4>
          <ul>
            <li><a href="tel:${PHONE.replace(/-/g, "")}">${PHONE}</a></li>
            <li><a href="mailto:${MAIL}">${MAIL}</a></li>
            <li><a href="${WA}" target="_blank" rel="noopener">WhatsApp</a></li>
            <li><a href="products.html">כל המוצרים</a></li>
          </ul>
        </div>
        <div>
          <h4>מידע ומדיניות</h4>
          <ul>
            <li><a href="terms.html">תקנון ותנאי שימוש</a></li>
            <li><a href="privacy.html">מדיניות פרטיות</a></li>
            <li><a href="shipping.html">משלוחים</a></li>
            <li><a href="returns.html">ביטולים והחזרות</a></li>
            <li><a href="warranty.html">אחריות</a></li>
            <li><a href="accessibility.html">הצהרת נגישות</a></li>
          </ul>
        </div>
        <div>
          <h4>פרטי החברה</h4>
          <p class="company-line"><b>ביג ברנדס בע"מ</b></p>
          <p class="company-line">רוטשילד 55, ראשון לציון</p>
          <p class="company-line">א'–ה' 09:00–18:00 · ו' 09:00–13:00</p>
        </div>
      </div>
      <div class="legal">
        <div class="container">
          <p>כל המחירים באתר כוללים מע"מ אלא אם צוין אחרת, ונכונים למועד פרסומם בלבד. ייתכנו טעויות סופר, אי-התאמות במפרט, בתיאור, בתמונות או במחיר. התמונות להמחשה בלבד. החברה רשאית לעדכן מחירים, מפרטים וזמינות מלאי בכל עת.</p>
          <p>המכירה והשירות כפופים לתקנון האתר, למדיניות הפרטיות ולמדיניות הביטולים וההחזרות בהתאם לחוק הגנת הצרכן, התשמ"א-1981. האחריות חלה בהתאם לתנאי האחריות הנלווים לכל מוצר.</p>
          <div class="bottom"><span>© ${new Date().getFullYear()} ביג ברנדס בע"מ. כל הזכויות שמורות.</span><a href="accessibility.html">הצהרת נגישות</a></div>
        </div>
      </div>`;
  }
  if (d.readyState === "loading") d.addEventListener("DOMContentLoaded", footer); else footer();
})();
