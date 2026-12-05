(function () {
  const root = document.getElementById("catalogue");
  const status = document.getElementById("catalogue-status");
  const TYPES = { spray: "Spray", roller: "Roller", attar: "Attar" };
  const money = new Intl.NumberFormat("en-AU", { style: "currency", currency: "AUD", minimumFractionDigits: 0 });

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function variantText(v) {
    const parts = [];
    const type = TYPES[v.type];
    if (type) parts.push(type);
    if (typeof v.size_ml === "number") parts.push(v.size_ml + " ml");
    if (typeof v.price === "number") parts.push(money.format(v.price));
    return parts.join(", ");
  }

  function renderProduct(p, baseUrl) {
    const item = el("li", "product");

    if (typeof p.photo === "string" && p.photo) {
      const img = el("img", "product-photo");
      img.src = new URL(p.photo, baseUrl).href;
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

    const variants = Array.isArray(p.variants) ? p.variants : [];
    if (variants.length) {
      const list = el("ul", "variants");
      for (const v of variants) {
        const row = el("li", v.in_stock ? null : "sold-out", variantText(v));
        if (!v.in_stock) row.append(el("span", "stock", "Out of stock"));
        list.append(row);
      }
      text.append(list);
    }

    item.append(text);
    return item;
  }

  function render(data, baseUrl) {
    const products = (data.products || []).filter((p) => !p.hidden && p.name);
    let shown = 0;

    for (const c of data.collections || []) {
      const inCollection = products
        .filter((p) => p.collection === c.id)
        .sort((a, b) => a.name.localeCompare(b.name, "en-AU"));
      if (!inCollection.length) continue;

      const section = el("section", "info collection");
      section.id = c.id;
      section.append(el("h2", null, c.name));
      const list = el("ul", "products");
      for (const p of inCollection) list.append(renderProduct(p, baseUrl));
      section.append(list);
      root.append(section);
      shown += inCollection.length;
    }

    if (shown) {
      status.remove();
    } else {
      status.textContent = "New stock is on its way. Message us to ask what's available.";
    }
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
