/* Listing page: products.html, ?category=…, ?brand=…, ?series=…, ?search=… */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const { esc, card, match, catUrl } = window.BB;

  const SERIES_LABELS = {
    X: "ThinkPad X · אולטרה-קלים",
    T: "ThinkPad T · עסקיים",
    L: "ThinkPad L · חסכוניים",
    P: "ThinkPad P · תחנות עבודה",
    ThinkCentre: "ThinkCentre · נייחים",
    ThinkStation: "ThinkStation · תחנות עבודה",
  };

  function render() {
    const u = new URLSearchParams(location.search);
    const brand = u.get("brand"), category = u.get("category"), series = u.get("series"), search = (u.get("search") || "").trim();
    let list = Store.getProducts(), title = "כל המוצרים";

    if (search) { list = list.filter((p) => match(p, search)); title = `תוצאות עבור "${search}"`; }
    else if (brand) { list = list.filter((p) => p.brand === brand); title = "מוצרי " + brand; }
    else if (category) { list = list.filter((p) => p.category === category); title = category; }

    const cats = Store.categories().slice(1);
    $("#catPills").innerHTML = [`<a class="pill${!brand && !category && !search ? " active" : ""}" href="products.html">הכול</a>`]
      .concat(cats.map((c) => `<a class="pill${category === c ? " active" : ""}" href="${catUrl(c)}">${esc(c)}</a>`)).join("");

    const sf = $("#seriesFilter");
    const found = brand === "Lenovo" ? [...new Set(list.map((p) => p.series).filter(Boolean))] : [];
    sf.hidden = !found.length;
    if (found.length) {
      const chip = (val, label) => `<a class="series-chip${(series || "") === val ? " active" : ""}" href="products.html?brand=Lenovo${val ? "&series=" + encodeURIComponent(val) : ""}">${esc(label)}</a>`;
      sf.innerHTML = chip("", "כל הסדרות") + found.map((s) => chip(s, SERIES_LABELS[s] || s)).join("");
      if (series) { list = list.filter((p) => p.series === series); title += " · " + (SERIES_LABELS[series] || series).split(" · ")[0]; }
    }

    $("#pageTitle").textContent = title;
    document.title = title + " — BIG BRANDS";
    $("#pageCount").textContent = list.length + " דגמים";
    $("#grid").innerHTML = list.map((p) => card(p)).join("");
    $("#empty").hidden = list.length > 0;
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", render); else render();
})();
