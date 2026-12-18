const $ = (selector) => document.querySelector(selector);
const pageName = location.pathname.split("/").filter(Boolean)[0] || "dashboard";
const titles = { dashboard: "Overview", products: "Products", customers: "Customers", orders: "Orders", analytics: "Analytics", statistics: "Statistics", recommendations: "Recommendations" };
const descriptions = {
  dashboard: "How the store is performing: revenue, orders, customers and what sells.",
  products: "Browse the catalogue, check stock and ratings, and open any product for its sales history.",
  customers: "Search customers, filter by segment, and open one to see their orders and tastes.",
  orders: "Every order with its status and value. Open one to see what was in it.",
  analytics: "Revenue, product performance and customer segments, straight from the database.",
  statistics: "The statistical analysis: distributions, trend, correlation, and hypothesis tests.",
  recommendations: "Pick a customer to see which products to suggest, and why.",
};
let chart;

function showNotice(message) {
  const notice = $("#notice");
  notice.textContent = message;
  notice.hidden = !message;
}

async function getJson(url) {
  const response = await fetch(url);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Could not load data.");
  return data;
}

function money(value) {
  return `GHS ${Number(value || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function dateParams() {
  const params = new URLSearchParams();
  if ($("#date-from").value) params.set("from", $("#date-from").value);
  if ($("#date-to").value) params.set("to", $("#date-to").value);
  return params;
}

function cell(value) {
  const td = document.createElement("td");
  td.textContent = value ?? "-";
  return td;
}

function fillTable(body, rows, columns) {
  body.replaceChildren();
  for (const row of rows) {
    const tr = document.createElement("tr");
    for (const [key, format] of columns) tr.append(cell(format ? format(row[key]) : row[key]));
    body.append(tr);
  }
}

async function loadCategories() {
  const categories = await getJson("/api/categories");
  const select = $("#category-filter");
  for (const category of categories) {
    const option = document.createElement("option");
    option.value = category.id;
    option.textContent = category.name;
    select.append(option);
  }
}

const wholeNumber = (value) => Number(value || 0).toLocaleString(undefined, { maximumFractionDigits: 0 });

function showChart(boxId, emptyId, hasData, draw) {
  $(`#${boxId}`).hidden = !hasData;
  $(`#${emptyId}`).hidden = hasData;
  if (hasData) draw($(`#${boxId}`));
}

function drawCategoryMix(categories) {
  const box = $("#category-mix");
  const rows = categories.filter((row) => Number(row.revenue) > 0);
  box.replaceChildren();
  $("#mix-empty").hidden = rows.length > 0;
  if (!rows.length) return;
  const bar = document.createElement("div");
  bar.className = "mix-bar";
  bar.setAttribute("role", "img");
  bar.setAttribute("aria-label", "Revenue share by category");
  const list = document.createElement("ul");
  list.className = "mix-legend";
  rows.forEach((row, index) => {
    const color = Charts.PALETTE[index % Charts.PALETTE.length];
    const segment = document.createElement("span");
    segment.style.flex = `${Number(row.revenue)} 1 0`;
    segment.style.background = color;
    segment.title = `${row.category}: ${money(row.revenue)} (${row.share_percent}%)`;
    bar.append(segment);
    const item = document.createElement("li");
    item.innerHTML = `<i class="swatch" style="background:${color}"></i><span>${escapeHtml(row.category)}</span><span class="share">${row.share_percent}%</span><span class="money">${money(row.revenue)}</span>`;
    list.append(item);
  });
  box.append(bar, list);
}

async function loadDashboard() {
  const params = dateParams();
  const [data, chartData, categories] = await Promise.all([
    getJson(`/api/dashboard?${params}`),
    getJson(`/api/dashboard/charts?${params}`),
    getJson(`/api/analysis/revenue?${new URLSearchParams({ group_by: "category", ...Object.fromEntries(params) })}`),
  ]);
  const items = [
    ["Total revenue (GHS)", wholeNumber(data.revenue), "Paid, shipped and delivered orders"],
    ["Orders", wholeNumber(data.orders), "All statuses"],
    ["Customers", wholeNumber(data.customers), "Registered accounts"],
    ["Products", wholeNumber(data.products), "In the catalogue"],
  ];
  $("#summary-cards").innerHTML = items.map(([label, value, hint]) => `<div class="readout-item"><span class="r-label">${label}</span><strong class="r-value">${value}</strong><span class="r-hint">${hint}</span></div>`).join("");
  $("#latest-date").textContent = data.latest_data_date ? `Latest order: ${new Date(data.latest_data_date).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" })}` : "No data loaded yet";

  drawCategoryMix(categories);
  const monthly = chartData.monthly;
  showChart("revenue-chart", "chart-empty", monthly.some((row) => Number(row.revenue) > 0), (box) =>
    Charts.line(box, { labels: monthly.map((row) => row.month), series: [{ name: "Revenue (GHS)", values: monthly.map((row) => Number(row.revenue)) }], yFormat: (v) => `${Math.round(v / 1000)}k`, yTitle: "GHS", label: "Revenue over time" }));
  showChart("status-chart", "status-empty", chartData.statuses.some((row) => Number(row.orders) > 0), (box) =>
    Charts.doughnut(box, { labels: chartData.statuses.map((row) => row.status), values: chartData.statuses.map((row) => Number(row.orders)), colors: Charts.STATUS_COLORS, centerLabel: "orders", label: "Order status distribution" }));
  showChart("products-chart", "products-chart-empty", chartData.top_products.some((row) => Number(row.units) > 0), (box) =>
    Charts.bars(box, { labels: chartData.top_products.map((row) => row.name), values: chartData.top_products.map((row) => Number(row.units)), horizontal: true, label: "Top-selling products by units" }));
  showChart("activity-chart", "activity-empty", monthly.some((row) => Number(row.customers) > 0), (box) =>
    Charts.line(box, { labels: monthly.map((row) => row.month), series: [{ name: "Customers", values: monthly.map((row) => Number(row.customers)), color: Charts.PALETTE[1] }], yTitle: "Customers", label: "Purchasing customers per month" }));
}

const PER_PAGE = 25;
let tablePage = 1;
let currentQuery = null;   // what the table is showing, used by paging and CSV export

async function getPage(url) {
  const response = await fetch(url);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Could not load data.");
  return { rows: data, total: Number(response.headers.get("X-Total-Count") || data.length) };
}

function updatePager(total) {
  const pager = $("#pager");
  pager.hidden = !total || total <= PER_PAGE;
  if (pager.hidden) return;
  const from = (tablePage - 1) * PER_PAGE + 1;
  const to = Math.min(total, tablePage * PER_PAGE);
  $("#pager-info").textContent = `Showing ${from}–${to} of ${total}`;
  $("#page-prev").disabled = tablePage <= 1;
  $("#page-next").disabled = to >= total;
}

function clickable(tr, handler) {
  tr.className = "clickable";
  tr.tabIndex = 0;
  tr.addEventListener("click", handler);
  tr.addEventListener("keydown", (event) => { if (event.key === "Enter") handler(); });
}

async function loadProducts() {
  const params = new URLSearchParams();
  if ($("#category-filter").value) params.set("category_id", $("#category-filter").value);
  if ($("#search").value.trim()) params.set("search", $("#search").value.trim());
  params.set("sort_by", $("#sort-filter").value || "name");
  currentQuery = { endpoint: "/api/products", params, paged: false };
  const { rows } = await getPage(`/api/products?${params}`);
  const head = $("#table-head");
  head.innerHTML = "<tr><th>Product</th><th>Category</th><th>Price (GHS)</th><th>Stock</th><th>Stock status</th><th>Rating</th></tr>";
  const body = $("#table-body"); body.replaceChildren();
  for (const row of rows) {
    const tr = document.createElement("tr");
    const productCell = document.createElement("td"); productCell.innerHTML = `<span class="product-thumb"><svg class="icon"><use href="#i-products"/></svg></span><b class="link-cell">${escapeHtml(row.name)}</b>`;
    tr.append(productCell, cell(row.category), cell(money(row.price)), cell(row.stock_quantity));
    const stock = document.createElement("td"); stock.innerHTML = `<span class="badge stock-${row.stock_status}">${row.stock_status.replaceAll("_", " ")}</span>`;
    tr.append(stock, cell(row.average_rating ? `${row.average_rating} / 5 (${row.review_count})` : "No reviews"));
    clickable(tr, () => openProduct(row.id));
    body.append(tr);
  }
  $("#table-empty").hidden = rows.length > 0;
  updatePager(0);
}

async function loadCustomers() {
  const params = new URLSearchParams();
  if ($("#search").value.trim()) params.set("search", $("#search").value.trim());
  if ($("#category-filter").value) params.set("segment", $("#category-filter").value);
  params.set("sort_by", $("#sort-filter").value || "name");
  currentQuery = { endpoint: "/api/customers", params, paged: true, max: 500 };
  const paged = new URLSearchParams(params); paged.set("page", tablePage); paged.set("per_page", PER_PAGE);
  const { rows, total } = await getPage(`/api/customers?${paged}`);
  $("#table-head").innerHTML = "<tr><th>Name</th><th>Email</th><th>Location</th><th>Segment</th><th>Orders</th><th>Spending (GHS)</th></tr>";
  const body = $("#table-body"); body.replaceChildren();
  for (const row of rows) {
    const tr = document.createElement("tr");
    const name = document.createElement("td"); name.innerHTML = `<b class="link-cell">${escapeHtml(row.first_name)} ${escapeHtml(row.last_name)}</b>`;
    tr.append(name, cell(row.email), cell(row.location), cell(row.segment), cell(row.order_count), cell(money(row.spending)));
    clickable(tr, () => openCustomer(row.id));
    body.append(tr);
  }
  $("#table-empty").hidden = rows.length > 0;
  updatePager(total);
}

async function loadOrders() {
  const params = new URLSearchParams();
  if ($("#category-filter").value) params.set("status", $("#category-filter").value);
  if ($("#search").value.trim()) params.set("search", $("#search").value.trim());
  currentQuery = { endpoint: "/api/orders", params, paged: true, max: 200 };
  const paged = new URLSearchParams(params); paged.set("page", tablePage); paged.set("per_page", PER_PAGE);
  const { rows, total } = await getPage(`/api/orders?${paged}`);
  $("#table-head").innerHTML = "<tr><th>Order</th><th>Date</th><th>Customer</th><th>Status</th><th>Total (GHS)</th><th>Items</th></tr>";
  const body = $("#table-body"); body.replaceChildren();
  for (const row of rows) {
    const tr = document.createElement("tr");
    const id = document.createElement("td"); id.innerHTML = `<b class="link-cell">#${row.id}</b>`;
    tr.append(id, cell(row.order_date), cell(row.customer));
    const status = document.createElement("td"); status.innerHTML = `<span class="badge status-${row.order_status.toLowerCase()}">${row.order_status}</span>`;
    tr.append(status, cell(money(row.total_amount)), cell(row.item_count));
    clickable(tr, () => openOrder(row.id));
    body.append(tr);
  }
  $("#table-empty").hidden = rows.length > 0;
  updatePager(total);
}

async function exportCsv() {
  if (!currentQuery) return;
  const button = $("#export-csv");
  button.disabled = true;
  try {
    let all = [];
    for (let page = 1; ; page++) {
      const params = new URLSearchParams(currentQuery.params);
      if (currentQuery.paged) { params.set("page", page); params.set("per_page", currentQuery.max); }
      const { rows, total } = await getPage(`${currentQuery.endpoint}?${params}`);
      all = all.concat(rows);
      if (!currentQuery.paged || !rows.length || all.length >= total) break;
    }
    if (!all.length) { showNotice("Nothing to export."); return; }
    const headers = Object.keys(all[0]);
    const quote = (value) => `"${String(value ?? "").replaceAll('"', '""')}"`;
    const csv = [headers.join(","), ...all.map((row) => headers.map((key) => quote(row[key])).join(","))].join("\r\n");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob(["\ufeff" + csv], { type: "text/csv;charset=utf-8" }));
    link.download = `${pageName}-${new Date().toISOString().slice(0, 10)}.csv`;
    link.click();
    URL.revokeObjectURL(link.href);
  } catch (error) {
    showNotice(error.message);
  } finally {
    button.disabled = false;
  }
}

/* ---------- detail pop-ups ---------- */
function openModal(title, subtitle, html) {
  $("#modal-title").textContent = title;
  $("#modal-body").innerHTML = (subtitle ? `<p class="modal-sub">${escapeHtml(subtitle)}</p>` : "") + html;
  $("#modal").hidden = false;
}
function closeModal() { $("#modal").hidden = true; }
const kv = (pairs) => `<div class="kv">${pairs.map(([label, value]) => `<div><b>${escapeHtml(String(value))}</b><span>${escapeHtml(label)}</span></div>`).join("")}</div>`;
const miniTable = (head, rows) => `<div class="table-wrap"><table><thead><tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;

async function openProduct(id) {
  try {
    const [p, together] = await Promise.all([getJson(`/api/products/${id}`), getJson(`/api/analysis/together?product_id=${id}&min_support=2&n=5`)]);
    const maxCount = Math.max(1, ...p.rating_counts.map((r) => r.review_count));
    const ratings = [5, 4, 3, 2, 1].map((star) => {
      const count = p.rating_counts.find((r) => r.rating === star)?.review_count || 0;
      return `<div class="bar-row"><span>${star} star${star === 1 ? "" : "s"}</span><i><b style="width:${100 * count / maxCount}%"></b></i><span>${count}</span></div>`;
    }).join("");
    openModal(p.name, p.category, kv([
      ["Price", money(p.price)], ["In stock", p.stock_quantity], ["Units sold", p.units_sold], ["Revenue", money(p.revenue)],
      ["Orders", p.order_count], ["Average rating", p.average_rating ? Number(p.average_rating).toFixed(2) : "–"], ["Reviews", p.review_count],
    ]) + `<h3>Rating breakdown</h3>${ratings}`
      + `<h3>Frequently bought together</h3>` + (together.length ? together.map((t) => `<span class="pill">${escapeHtml(t.name)} · ${t.orders_together} orders (${t.share_percent}%)</span>`).join("") : '<p class="muted">Not enough shared orders yet.</p>')
      + `<h3>Latest reviews</h3>` + (p.reviews.length ? p.reviews.map((r) => `<div class="review"><b>${r.rating} out of 5</b> ${escapeHtml(r.customer)} · ${escapeHtml(String(r.review_date).slice(5, 16))}<br>${escapeHtml(r.review_comment || "No comment.")}</div>`).join("") : '<p class="muted">No reviews yet.</p>'));
  } catch (error) { showNotice(error.message); }
}

async function openCustomer(id) {
  try {
    const [c, recs] = await Promise.all([getJson(`/api/customers/${id}`), getJson(`/api/recommendations/${id}?n=4`)]);
    openModal(`${c.first_name} ${c.last_name}`, `${c.email} · ${c.location || "Unknown location"} · joined ${String(c.registration_date).slice(5, 16)}`, kv([
      ["Segment", c.segment], ["Orders", c.order_count], ["Spending", money(c.spending)], ["Average order", money(c.average_order_value)],
    ]) + `<h3>Category preferences</h3>` + (c.preferences.length ? c.preferences.map((p) => `<span class="pill">${escapeHtml(p.category)} · ${Math.round(p.score * 100)}%</span>`).join("") : '<p class="muted">No purchases yet.</p>')
      + `<h3>Recommended for this customer</h3>` + (recs.length ? miniTable(["Product", "Price", "Why"], recs.map((r) => [escapeHtml(r.name), money(r.price), escapeHtml(r.recommendation_type.replaceAll("_", " "))])) : '<p class="muted">No recommendations yet.</p>')
      + `<h3>Latest orders</h3>` + (c.orders.length ? miniTable(["Order", "Date", "Status", "Total"], c.orders.map((o) => [`#${o.id}`, escapeHtml(String(o.order_date).slice(5, 16)), `<span class="badge status-${o.order_status.toLowerCase()}">${o.order_status}</span>`, money(o.total_amount)])) : '<p class="muted">No orders yet.</p>'));
  } catch (error) { showNotice(error.message); }
}

async function openOrder(id) {
  try {
    const o = await getJson(`/api/orders/${id}`);
    openModal(`Order #${o.id}`, `${o.customer} · ${String(o.order_date).slice(5, 16)}`, kv([["Status", o.order_status], ["Items", o.items.length], ["Total", money(o.total_amount)]])
      + miniTable(["Product", "Qty", "Unit price", "Line total"], o.items.map((i) => [escapeHtml(i.product), i.quantity, money(i.unit_price), money(i.line_total)])));
  } catch (error) { showNotice(error.message); }
}

async function loadRevenue() {
  const rows = await getJson(`/api/analysis/revenue?group_by=${encodeURIComponent($("#group-by").value)}`);
  fillTable($("#revenue-rows"), rows, [["month"], ["revenue", money], ["orders"], ["units"], ["share_percent", (value) => `${value}%`]]);
  // Other groupings use a different label; replace the first cell when needed.
  const key = $("#group-by").value === "month" ? "month" : $("#group-by").value;
  for (const [index, row] of rows.entries()) $("#revenue-rows").rows[index].cells[0].textContent = row[key] ?? row.customer_id ?? "—";
  $("#revenue-empty").hidden = rows.length > 0;
}

async function loadAnalytics() {
  await loadRevenue();
  const products = await getJson("/api/analysis/products?sort_by=units&n=10");
  fillTable($("#ranked-products"), products, [["name"], ["units_sold"], ["revenue", money], ["average_rating"], ["popularity_score"]]);
  $("#products-empty").hidden = products.length > 0;
  const segments = await getJson("/api/analysis/segments");
  fillTable($("#segment-rows"), segments, [["segment"], ["customers"], ["share_percent", (value) => `${value}%`], ["orders"], ["revenue", money]]);
  $("#segments-empty").hidden = segments.length > 0;
  const categories = await getJson("/api/analysis/revenue?group_by=category");
  fillTable($("#category-rows"), categories, [["category"], ["revenue", money], ["orders"], ["units"], ["share_percent", (value) => `${value}%`]]);
  $("#category-empty").hidden = categories.length > 0;
  const repeatCustomers = await getJson("/api/analysis/customers?min_orders=2&sort_by=orders&n=10");
  const repeatRows = repeatCustomers.map((row) => ({ ...row, full_name: `${row.first_name} ${row.last_name}` }));
  fillTable($("#repeat-customer-rows"), repeatRows, [["full_name"], ["segment"], ["orders"], ["spending", money], ["days_since_last_order"]]);
  $("#repeat-empty").hidden = repeatRows.length > 0;
}

async function loadRecommendations() {
  const id = $("#customer-id").value;
  if (!id) { $("#recommendation-empty").hidden = false; return; }
  const rows = await getJson(`/api/recommendations/${encodeURIComponent(id)}`);
  fillTable($("#recommendation-rows"), rows, [["name"], ["category"], ["price", money], ["recommendation_type", (v) => ({ category_preference: "Favourite category", frequently_bought_together: "Bought together", popularity: "Popular" }[v] || v)], ["reason"]]);
  $("#recommendation-empty").hidden = rows.length > 0;
  $("#recommendation-empty").textContent = "No recommendations are available for this customer yet.";
}

async function loadRecommendationCustomers() {
  const { rows } = await getPage("/api/customers?per_page=500");
  for (const row of rows) {
    const option = document.createElement("option"); option.value = row.id;
    option.textContent = `${row.first_name} ${row.last_name} (#${row.id})`;
    $("#customer-id").append(option);
  }
}

function escapeHtml(value) {
  const node = document.createElement("span"); node.textContent = value ?? ""; return node.innerHTML;
}

async function start() {
  const title = titles[pageName];
  if (!title) return;
  $("#page-title").textContent = title;
  $("#page-description").textContent = descriptions[pageName];
  $(".heading-tools").hidden = pageName !== "dashboard";
  document.title = `${title} | Commerce Insights`;
  document.querySelectorAll("#navigation a").forEach((link) => link.classList.toggle("active", link.dataset.page === pageName));
  $("#overview").hidden = pageName !== "dashboard";
  $("#table-view").hidden = !["products", "customers", "orders"].includes(pageName);
  $("#analytics-view").hidden = pageName !== "analytics";
  $("#statistics-view").hidden = pageName !== "statistics";
  $("#recommendations-view").hidden = pageName !== "recommendations";
  const view = pageName === "dashboard" ? "overview" : `${pageName}-view`;
  const section = document.getElementById(view);
  if (section) section.hidden = false;
  try {
    if (["products", "customers", "orders"].includes(pageName)) {
      $("#table-view").hidden = false;
      if (pageName === "products") await loadCategories();
      $("#sort-filter").hidden = !["products", "customers"].includes(pageName);
      if (pageName === "customers") {
        $("#sort-filter").replaceChildren(new Option("Sort: name", "name"), new Option("Highest spending", "spending"), new Option("Most orders", "orders"));
        const filter = $("#category-filter");
        filter.replaceChildren(new Option("All segments", ""));
        for (const segment of ["VIP", "Regular", "New", "Occasional", "Inactive"]) filter.add(new Option(segment, segment));
      }
      if (pageName === "orders") {
        const filter = $("#category-filter");
        filter.replaceChildren(new Option("All statuses", ""));
        for (const status of ["Pending", "Paid", "Shipped", "Delivered", "Cancelled", "Returned"]) filter.add(new Option(status, status));
      }
      const loaders = { products: loadProducts, customers: loadCustomers, orders: loadOrders };
      const reload = () => { tablePage = 1; return loaders[pageName](); };
      await loaders[pageName]();
      $("#apply-filter").addEventListener("click", reload);
      $("#category-filter").addEventListener("change", reload);
      $("#sort-filter").addEventListener("change", reload);
      $("#search").addEventListener("keydown", (event) => { if (event.key === "Enter") reload(); });
      $("#page-prev").addEventListener("click", () => { tablePage -= 1; loaders[pageName](); });
      $("#page-next").addEventListener("click", () => { tablePage += 1; loaders[pageName](); });
      $("#export-csv").addEventListener("click", exportCsv);
    } else if (pageName === "dashboard") {
      await loadDashboard();
      $("#apply-dates").addEventListener("click", loadDashboard);
    }
    else if (pageName === "analytics") {
      $("#analytics-view").hidden = false;
      await loadAnalytics();
      $("#load-revenue").addEventListener("click", loadAnalytics);
    } else if (pageName === "statistics") {
      $("#print-report").addEventListener("click", () => window.print());
      await StatsPage.load();
    } else if (pageName === "recommendations") {
      $("#recommendations-view").hidden = false;
      await loadRecommendationCustomers();
      $("#load-recommendations").addEventListener("click", loadRecommendations);
      $("#customer-id").addEventListener("change", loadRecommendations);
      // Open with a real example so the page is never empty (customer #1 has a long history).
      $("#customer-id").value = $("#customer-id").querySelector('option[value="1"]') ? "1" : ($("#customer-id").options[1]?.value || "");
      await loadRecommendations();
    }
  } catch (error) {
    showNotice(`${error.message} Check that the database is configured and available.`);
    const note = document.querySelector(".sidebar-note");
    note.querySelector("b").textContent = "Database unavailable";
    note.querySelector(".dot").style.background = "#ff8a7a";
  }
}

$("#menu-toggle").addEventListener("click", () => document.body.classList.toggle("nav-open"));
$("#modal-close").addEventListener("click", closeModal);
$("#modal").addEventListener("click", (event) => { if (event.target.id === "modal") closeModal(); });
document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeModal(); });
document.querySelectorAll("#navigation a").forEach((link) => link.addEventListener("click", () => document.body.classList.remove("nav-open")));

start();
