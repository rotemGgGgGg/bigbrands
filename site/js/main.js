/* Home page: poster, brand line, picks, full catalog, partners. */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const { esc, ils, card } = window.BB;
  const PAGE = 20;

  /* ---------- poster ---------- */
  function initHero() {
    const slides = Store.heroSlides();
    const stage = $("#slides"), dots = $("#heroDots");
    if (!slides.length) { $("#hero").hidden = true; return; }
    const productOf = (s) => Store.getProduct(s.productId || new URLSearchParams((s.link || "").split("?")[1]).get("id"));

    stage.innerHTML = slides.map((s, i) => {
      const fb = s.fallbackImage ? ` onerror="this.onerror=null;this.src='${esc(s.fallbackImage)}'"` : "";
      // optional imageMobile: a taller poster shown on phones instead of the wide one
      const mobile = s.imageMobile ? `<source media="(max-width: 760px)" srcset="${esc(s.imageMobile)}" />` : "";
      return `<a class="slide" href="${esc(s.link || "#")}" tabindex="-1" aria-hidden="true"><picture>${mobile}<img src="${esc(s.image)}" alt="${esc(s.alt || "")}"${i ? ' loading="lazy"' : ' fetchpriority="high"'}${fb} /></picture></a>`;
    }).join("");
    dots.innerHTML = slides.map((_, i) => `<button type="button" aria-label="מבצע ${i + 1} מתוך ${slides.length}"></button>`).join("");
    const els = [...stage.children], dotEls = [...dots.children];
    let index = 0, timer = null;

    function show(i) {
      index = (i + slides.length) % slides.length;
      els.forEach((el, k) => el.classList.toggle("active", k === index));
      dotEls.forEach((el, k) => { el.classList.toggle("active", k === index); el.setAttribute("aria-current", String(k === index)); });
      const s = slides[index], p = productOf(s);
      $("#heroName").textContent = p ? p.name : (s.alt || "");
      $("#heroPrice").textContent = p && p.price ? ils(p.price) : "";
      $("#heroCta").href = s.link || "#";
    }
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const stop = () => { clearInterval(timer); timer = null; };
    const play = () => { stop(); if (!still && slides.length > 1) timer = setInterval(() => show(index + 1), 6500); };
    const go = (step) => { show(index + step); play(); };

    $("#heroNext").onclick = () => go(1);
    $("#heroPrev").onclick = () => go(-1);
    dotEls.forEach((b, i) => (b.onclick = () => { show(i); play(); }));
    const hero = $("#hero");
    hero.addEventListener("mouseenter", stop);
    hero.addEventListener("mouseleave", play);
    hero.addEventListener("focusin", stop);
    hero.addEventListener("focusout", play);
    document.addEventListener("visibilitychange", () => (document.hidden ? stop() : play()));

    let x0 = null;
    stage.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; }, { passive: true });
    stage.addEventListener("touchend", (e) => {
      if (x0 == null) return;
      const dx = e.changedTouches[0].clientX - x0; x0 = null;
      if (Math.abs(dx) > 40) go(dx > 0 ? 1 : -1); // RTL: dragging right brings the next poster
    }, { passive: true });

    if (slides.length < 2) $(".hero-ctrl").hidden = true;
    show(0); play();
  }

  /* ---------- brand line ---------- */
  function initBrands() {
    const list = Store.getProducts();
    const names = [...new Set([...Store.brands(), "Apple"])];
    $("#brandStrip").innerHTML = names.map((b) => {
      const img = `<img src="assets/brands/${b.toLowerCase()}.png" alt="${esc(b)}" loading="lazy" onerror="this.parentNode.remove()" />`;
      return list.some((p) => p.brand === b)
        ? `<a href="products.html?brand=${encodeURIComponent(b)}" data-brand="${esc(b)}" aria-label="מוצרי ${esc(b)}">${img}</a>`
        : `<span data-brand="${esc(b)}">${img}</span>`;
    }).join("");
  }

  /* ---------- picks ---------- */
  function initPicks() {
    $("#featuredGrid").innerHTML = Store.featured()
      .map((f) => { const p = Store.getProduct(f.productId); return p ? card(p, { tag: f.tag }) : ""; }).join("");
  }

  /* ---------- catalog ---------- */
  function initCatalog() {
    const all = Store.getProducts();
    const cats = ["הכול", ...Store.categories().slice(1).filter((c) => all.some((p) => p.category === c))];
    let cat = "הכול", shown = PAGE;
    const pills = $("#pills"), grid = $("#allGrid"), more = $("#moreBtn"), sort = $("#sort");

    pills.innerHTML = cats.map((c) => `<button type="button" class="pill" data-cat="${esc(c)}">${esc(c)}</button>`).join("");
    function render() {
      let list = cat === "הכול" ? all.slice() : all.filter((p) => p.category === cat);
      if (sort.value === "low") list.sort((a, b) => (a.price || 0) - (b.price || 0));
      if (sort.value === "high") list.sort((a, b) => (b.price || 0) - (a.price || 0));
      grid.innerHTML = list.slice(0, shown).map((p) => card(p)).join("");
      $("#allCount").textContent = list.length + " דגמים";
      const left = list.length - shown;
      more.hidden = left <= 0;
      if (left > 0) more.textContent = `הצג עוד ${left} דגמים`;
      pills.querySelectorAll(".pill").forEach((b) => { const on = b.dataset.cat === cat; b.classList.toggle("active", on); b.setAttribute("aria-pressed", String(on)); });
    }
    pills.onclick = (e) => { const b = e.target.closest(".pill"); if (!b) return; cat = b.dataset.cat; shown = PAGE; render(); };
    sort.onchange = render;
    more.onclick = () => { shown = Infinity; render(); };
    render();
  }

  /* ---------- partners ---------- */
  function initPartners() {
    $("#partnersGrid").innerHTML = Store.partners().map((p) => `
      <article class="partner">
        <div class="plogo">${p.image ? `<img class="plogo-img" src="${esc(p.image)}" alt="${esc(p.name)}" loading="lazy" onerror="this.replaceWith(document.createTextNode(this.alt))" />` : esc(p.name)}</div>
        <p class="quote">${esc(p.quote)}</p>
        <div class="person">${esc(p.person)}</div>
      </article>`).join("");
  }

  function boot() { initHero(); initBrands(); initPicks(); initCatalog(); initPartners(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
