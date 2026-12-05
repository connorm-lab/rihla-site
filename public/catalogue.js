(function () {
  const root = document.getElementById("catalogue");
  const status = document.getElementById("catalogue-status");
  const money = new Intl.NumberFormat("en-AU", { style: "currency", currency: "AUD", minimumFractionDigits: 0 });

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  const SECTIONS = [
    { id: "sprays", name: "Sprays", types: ["spray"] },
    { id: "rollers", name: "Rollers", types: ["roller", "attar"] },
  ];

  function variantText(v) {
    const parts = [];
    if (typeof v.size_ml === "number") parts.push(v.size_ml + " ml");
    if (typeof v.price === "number") parts.push(money.format(v.price));
    return parts.join(", ");
  }

  function renderProduct(p, variants, baseUrl) {
    const item = el("li", "product");

    const withPhoto = variants.find((v) => typeof v.photo === "string" && v.photo);
    const photo = withPhoto ? withPhoto.photo : p.photo;
    if (typeof photo === "string" && photo) {
      const img = el("img", "product-photo");
      img.src = new URL(photo, baseUrl).href;
      img.alt = p.name;
      img.loading = "lazy";
      img.width = 600;
      img.height = 800;
      item.append(img);
    }

    const text = el("div", "product-text");
    text.append(el("h3", null, p.name));
    if (p.brand) text.append(el("p", "product-brand", p.brand));
    if (p.notes) text.append(el("p", "product-notes", p.notes));

    const list = el("ul", "variants");
    for (const v of variants) {
      const row = el("li", v.in_stock ? null : "sold-out", variantText(v));
      if (!v.in_stock) row.append(el("span", "stock", "Out of stock"));
      list.append(row);
    }
    text.append(list);

    item.append(text);
    return item;
  }

  function render(data, baseUrl) {
    const products = (data.products || [])
      .filter((p) => !p.hidden && p.name && Array.isArray(p.variants))
      .sort((a, b) => a.name.localeCompare(b.name, "en-AU"));

    const known = new Set((data.collections || []).map((c) => c.id));
    const inCollection = (p) => p.collection && known.has(p.collection);

    // Products without a collection are grouped by type. Products with one get a tab of their own.
    const groups = [];
    for (const s of SECTIONS) {
      const list = el("ul", "products");
      for (const p of products) {
        if (inCollection(p)) continue;
        const variants = p.variants
          .filter((v) => s.types.includes(v.type))
          .sort((a, b) => a.size_ml - b.size_ml);
        if (variants.length) list.append(renderProduct(p, variants, baseUrl));
      }
      if (list.children.length) groups.push({ section: s, list });
    }
    for (const c of data.collections || []) {
      const list = el("ul", "products");
      for (const p of products) {
        if (p.collection !== c.id) continue;
        const variants = p.variants.slice().sort((a, b) => a.size_ml - b.size_ml);
        if (variants.length) list.append(renderProduct(p, variants, baseUrl));
      }
      if (list.children.length) groups.push({ section: { id: c.id, name: c.name }, list });
    }

    if (!groups.length) {
      status.textContent = "New stock is on its way. Message us to ask what's available.";
      return;
    }
    status.remove();

    const tablist = el("div", "tabs");
    tablist.setAttribute("role", "tablist");
    tablist.setAttribute("aria-label", "Type of fragrance");
    root.append(tablist);

    const tabs = groups.map((g, i) => {
      const { section, list } = g;
      const tab = el("button", "tab", section.name + " (" + list.children.length + ")");
      tab.type = "button";
      tab.id = "tab-" + section.id;
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-controls", "panel-" + section.id);

      const panel = el("section", "tab-panel");
      panel.id = "panel-" + section.id;
      panel.setAttribute("role", "tabpanel");
      panel.setAttribute("aria-labelledby", tab.id);
      panel.tabIndex = 0;
      panel.append(list);

      tablist.append(tab);
      root.append(panel);
      return { tab, panel };
    });

    function select(index, focus) {
      tabs.forEach((t, i) => {
        const on = i === index;
        t.tab.setAttribute("aria-selected", on ? "true" : "false");
        t.tab.tabIndex = on ? 0 : -1;
        t.panel.hidden = !on;
      });
      if (focus) tabs[index].tab.focus();
      history.replaceState(null, "", "#" + groups[index].section.id);
    }

    tabs.forEach((t, i) => {
      t.tab.addEventListener("click", () => select(i, false));
      t.tab.addEventListener("keydown", (e) => {
        const last = tabs.length - 1;
        const keys = { ArrowRight: (i + 1) % tabs.length, ArrowLeft: (i + last) % tabs.length, Home: 0, End: last };
        if (e.key in keys) {
          e.preventDefault();
          select(keys[e.key], true);
        }
      });
    });

    const fromHash = groups.findIndex((g) => "#" + g.section.id === location.hash);
    select(fromHash >= 0 ? fromHash : 0, false);
  }

  const url = window.RIHLA_CONFIG && RIHLA_CONFIG.catalogueUrl;
  if (!url) {
    status.textContent = "The catalogue isn't available right now. Message us to ask what's in stock.";
    return;
  }

  fetch(url)
    .then((res) => {
      if (!res.ok) throw new Error(res.status);
      return res.json();
    })
    .then((data) => render(data, url))
    .catch(() => {
      status.textContent = "The catalogue couldn't be loaded. Please try again later, or message us to ask what's in stock.";
    });
})();
