const $ = (selector) => document.querySelector(selector);
const pageName = location.pathname.split("/").filter(Boolean)[0] || "dashboard";
const titles = { dashboard: "Overview", products: "Products", customers: "Customers", orders: "Orders", analytics: "Analytics", recommendations: "Recommendations" };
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

function chartOptions(extra = {}) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { intersect: false, mode: "index" },
    plugins: { legend: { labels: { usePointStyle: true, boxWidth: 8, font: { family: "DM Sans", size: 11 } } }, tooltip: { backgroundColor: "#173d35", padding: 12, cornerRadius: 8 } },
    scales: { x: { grid: { display: false }, ticks: { color: "#87948c", font: { family: "DM Sans", size: 10 } } }, y: { beginAtZero: true, grid: { color: "#edf1ed" }, ticks: { color: "#87948c", font: { family: "DM Sans", size: 10 } } } },
    ...extra,
  };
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

async function loadDashboard() {
  const params = dateParams();
  const data = await getJson(`/api/dashboard?${params}`);
  const labels = [
    ["Total customers", data.customers, "bi-people", "#e7f4ed"],
    ["Total products", data.products, "bi-box-seam", "#edf1fa"],
    ["Total orders", data.orders, "bi-receipt", "#f5efe2"],
    ["Total revenue", money(data.revenue), "bi-currency-exchange", "#e6f3ef"],
  ];
  const cards = $("#summary-cards");
  cards.replaceChildren();
  for (const [label, value, icon, tint] of labels) {
    const card = document.createElement("article");
    card.className = "metric-card";
    card.innerHTML = `<div class="metric-top"><span class="metric-icon" style="--tint:${tint}"><i class="bi ${icon}"></i></span><span class="metric-caption">${label}</span></div>`;
    const number = document.createElement("strong"); number.className = "metric-value"; number.textContent = value;
    const note = document.createElement("span"); note.className = "metric-note"; note.textContent = label === "Total revenue" ? "Eligible orders · GHS" : "Current database total";
    card.append(number, note); cards.append(card);
  }
  $("#latest-date").textContent = data.latest_data_date ? `Latest order: ${new Date(data.latest_data_date).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" })}` : "No data loaded yet";
  fillTable($("#best-sellers"), data.best_sellers || [], [["name"], ["units_sold"]]);
  const chartData = await getJson(`/api/dashboard/charts?${params}`);
  renderChart("revenue-chart", "line", { labels: chartData.monthly.map((row) => row.month), datasets: [{ label: "Revenue (GHS)", data: chartData.monthly.map((row) => Number(row.revenue)), borderColor: "#16845b", backgroundColor: "rgba(22,132,91,.12)", pointBackgroundColor: "#16845b", pointRadius: 3, fill: true, tension: .35 }] }, chartOptions({ plugins: { legend: { display: false }, tooltip: { callbacks: { label: (ctx) => money(ctx.raw) } } } }), "chart-empty");
  renderChart("status-chart", "doughnut", { labels: chartData.statuses.map((row) => row.status), datasets: [{ data: chartData.statuses.map((row) => Number(row.orders)), backgroundColor: ["#16845b", "#5fac83", "#9cc8ad", "#d9a441", "#d47b72", "#839087"], borderWidth: 0, hoverOffset: 4 }] }, chartOptions({ cutout: "70%", scales: {}, plugins: { legend: { position: "bottom" } } }), "status-empty");
  renderChart("products-chart", "bar", { labels: chartData.top_products.map((row) => row.name), datasets: [{ label: "Units sold", data: chartData.top_products.map((row) => Number(row.units)), backgroundColor: "#16845b", borderRadius: 5, barThickness: 14 }] }, chartOptions({ indexAxis: "y", plugins: { legend: { display: false } } }), "products-chart-empty");
  renderChart("activity-chart", "line", { labels: chartData.monthly.map((row) => row.month), datasets: [{ label: "Customers", data: chartData.monthly.map((row) => Number(row.customers)), borderColor: "#4f78aa", backgroundColor: "rgba(79,120,170,.1)", pointRadius: 3, fill: true, tension: .35 }] }, chartOptions({ plugins: { legend: { display: false } } }), "activity-empty");
}

function renderChart(id, type, data, options, emptyId) {
  const canvas = $(`#${id}`);
  const hasData = data.datasets[0].data.some((value) => Number(value) > 0);
  $("#" + emptyId).hidden = hasData;
  canvas.hidden = true;
  canvas.parentElement.querySelector(`.chart-svg[data-chart="${id}"]`)?.remove();
  if (!hasData) return;
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.classList.add("chart-svg"); svg.dataset.chart = id; svg.setAttribute("viewBox", "0 0 760 250"); svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", canvas.getAttribute("aria-label") || "Data chart");
  const make = (tag, attrs = {}) => { const el = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value); return el; };
  const text = (x, y, value, attrs = {}) => { const el = make("text", { x, y, ...attrs }); el.textContent = value; return el; };
  const colors = ["#16845b", "#5fac83", "#9cc8ad", "#d9a441", "#d47b72", "#839087"];
  const values = data.datasets[0].data.map(Number); const labels = data.labels;
  if (type === "doughnut") {
    const total = values.reduce((sum, value) => sum + value, 0); const cx = 255, cy = 115, radius = 72, circumference = 2 * Math.PI * radius;
    let offset = 0;
    values.forEach((value, index) => { const length = circumference * value / total; svg.append(make("circle", { cx, cy, r: radius, fill: "none", stroke: colors[index % colors.length], "stroke-width": 22, "stroke-dasharray": `${length} ${circumference - length}`, "stroke-dashoffset": -offset, transform: `rotate(-90 ${cx} ${cy})` })); offset += length; });
    svg.append(text(cx, cy - 2, String(total), { "text-anchor": "middle", class: "chart-center-value" }), text(cx, cy + 17, "orders", { "text-anchor": "middle", class: "chart-center-label" }));
    labels.forEach((label, index) => { const y = 62 + index * 27; svg.append(make("circle", { cx: 430, cy: y - 3, r: 5, fill: colors[index % colors.length] }), text(444, y, `${label} · ${values[index]}`, { class: "chart-legend-label" })); });
  } else if (type === "bar" && options.indexAxis === "y") {
    const left = 145, right = 40, top = 18, rowHeight = Math.min(38, 205 / Math.max(1, values.length)); const max = Math.max(...values, 1);
    labels.forEach((label, index) => { const y = top + index * rowHeight; const width = (values[index] / max) * (760 - left - right); svg.append(text(left - 12, y + 18, label.length > 18 ? `${label.slice(0, 17)}…` : label, { "text-anchor": "end", class: "chart-axis-label" }), make("rect", { x: left, y: y + 4, width, height: 17, rx: 5, fill: colors[0], opacity: .9 }), text(left + width + 8, y + 18, String(values[index]), { class: "chart-axis-label" })); });
  } else {
    const left = 50, right = 18, top = 20, bottom = 35, plotW = 760 - left - right, plotH = 250 - top - bottom, max = Math.max(...values, 1);
    for (let step = 0; step <= 4; step++) { const y = top + plotH * step / 4; const val = max * (4 - step) / 4; svg.append(make("line", { x1: left, x2: 760 - right, y1: y, y2: y, stroke: "#e9efea", "stroke-width": 1 }), text(left - 9, y + 4, Math.round(val).toString(), { "text-anchor": "end", class: "chart-axis-label" })); }
    const points = values.map((value, index) => [left + (values.length < 2 ? plotW / 2 : plotW * index / (values.length - 1)), top + plotH - plotH * value / max]);
    const fillPath = `M ${points[0][0]} ${top + plotH} ` + points.map(([x, y]) => `L ${x} ${y}`).join(" ") + ` L ${points[points.length - 1][0]} ${top + plotH} Z`;
    svg.append(make("path", { d: fillPath, fill: "#16845b", opacity: .09 }));
    svg.append(make("polyline", { points: points.map(([x, y]) => `${x},${y}`).join(" "), fill: "none", stroke: type === "line" && id === "activity-chart" ? "#4f78aa" : "#16845b", "stroke-width": 3, "stroke-linecap": "round", "stroke-linejoin": "round" }));
    points.forEach(([x, y], index) => { svg.append(make("circle", { cx: x, cy: y, r: 4, fill: "#fff", stroke: type === "line" && id === "activity-chart" ? "#4f78aa" : "#16845b", "stroke-width": 2 }), text(x, 238, labels[index], { "text-anchor": "middle", class: "chart-axis-label" })); });
  }
  canvas.parentElement.append(svg);
}

async function loadProducts() {
  const params = new URLSearchParams();
  if ($("#category-filter").value) params.set("category_id", $("#category-filter").value);
  if ($("#search").value.trim()) params.set("search", $("#search").value.trim());
  params.set("sort_by", $("#sort-filter").value || "name");
  const rows = await getJson(`/api/products?${params}`);
  const head = $("#table-head");
  head.innerHTML = "<tr><th>Product</th><th>Category</th><th>Price (GHS)</th><th>Stock status</th><th>Rating</th></tr>";
  const body = $("#table-body"); body.replaceChildren();
  for (const row of rows) {
    const tr = document.createElement("tr");
    const productCell = document.createElement("td"); productCell.innerHTML = `<span class="product-thumb"><i class="bi bi-box-seam"></i></span><b>${escapeHtml(row.name)}</b>`;
    tr.append(productCell, cell(row.category), cell(money(row.price)));
    const stock = document.createElement("td"); stock.innerHTML = `<span class="badge stock-${row.stock_status}">${row.stock_status.replaceAll("_", " ")}</span>`;
    tr.append(stock, cell(row.average_rating ? `${row.average_rating} / 5` : "No reviews")); body.append(tr);
  }
  $("#table-empty").hidden = rows.length > 0;
}

async function loadCustomers() {
  const params = new URLSearchParams();
  if ($("#search").value.trim()) params.set("search", $("#search").value.trim());
  if ($("#category-filter").value) params.set("segment", $("#category-filter").value);
  const rows = await getJson(`/api/customers?${params}`);
  $("#table-head").innerHTML = "<tr><th>Name</th><th>Email</th><th>Location</th><th>Segment</th><th>Orders</th><th>Spending (GHS)</th></tr>";
  const customerRows = rows.map((row) => ({ ...row, full_name: `${row.first_name} ${row.last_name}` }));
  fillTable($("#table-body"), customerRows, [["full_name"], ["email"], ["location"], ["segment"], ["order_count"], ["spending", money]]);
  $("#table-empty").hidden = rows.length > 0;
}

async function loadOrders() {
  const params = new URLSearchParams();
  if ($("#category-filter").value) params.set("status", $("#category-filter").value);
  if ($("#search").value.trim()) params.set("search", $("#search").value.trim());
  const rows = await getJson(`/api/orders?${params}`);
  $("#table-head").innerHTML = "<tr><th>Order</th><th>Date</th><th>Customer</th><th>Status</th><th>Total (GHS)</th><th>Items</th></tr>";
  const body = $("#table-body"); body.replaceChildren();
  for (const row of rows) {
    const tr = document.createElement("tr");
    tr.append(cell(`#${row.id}`), cell(row.order_date), cell(row.customer));
    const status = document.createElement("td"); status.innerHTML = `<span class="badge status-${row.order_status.toLowerCase()}">${row.order_status}</span>`;
    tr.append(status, cell(money(row.total_amount)), cell(row.item_count)); body.append(tr);
  }
  $("#table-empty").hidden = rows.length > 0;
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
  fillTable($("#recommendation-rows"), rows, [["name"], ["category"], ["price", money], ["recommendation_type"], ["reason"]]);
  $("#recommendation-empty").hidden = rows.length > 0;
  $("#recommendation-empty").textContent = "No recommendations are available for this customer yet.";
}

async function loadRecommendationCustomers() {
  const rows = await getJson("/api/customers");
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
  $("#page-description").textContent = pageName === "dashboard" ? "Monitor your store performance and customer insights." : `Explore your store's ${title.toLowerCase()} data.`;
  $(".heading-tools").hidden = pageName !== "dashboard";
  document.title = `${title} | Commerce Insights`;
  document.querySelectorAll("#navigation a").forEach((link) => link.classList.toggle("active", link.dataset.page === pageName));
  $("#overview").hidden = pageName !== "dashboard";
  $("#table-view").hidden = !["products", "customers", "orders"].includes(pageName);
  $("#analytics-view").hidden = pageName !== "analytics";
  $("#recommendations-view").hidden = pageName !== "recommendations";
  const view = pageName === "dashboard" ? "overview" : `${pageName}-view`;
  const section = document.getElementById(view);
  if (section) section.hidden = false;
  try {
    if (["products", "customers", "orders"].includes(pageName)) {
      $("#table-view").hidden = false;
      if (pageName === "products") await loadCategories();
      $("#sort-filter").hidden = pageName !== "products";
      if (pageName === "customers") {
        const filter = $("#category-filter");
        filter.replaceChildren(new Option("All segments", ""));
        for (const segment of ["VIP", "Regular", "New", "Occasional", "Inactive"]) filter.add(new Option(segment, segment));
      }
      if (pageName === "orders") {
        const filter = $("#category-filter");
        filter.replaceChildren(new Option("All statuses", ""));
        for (const status of ["Pending", "Paid", "Shipped", "Delivered", "Cancelled", "Returned"]) filter.add(new Option(status, status));
      }
      await ({ products: loadProducts, customers: loadCustomers, orders: loadOrders })[pageName]();
      const reload = { products: loadProducts, customers: loadCustomers, orders: loadOrders }[pageName];
      $("#apply-filter").addEventListener("click", reload);
      $("#category-filter").addEventListener("change", reload);
      $("#sort-filter").addEventListener("change", loadProducts);
      $("#search").addEventListener("keydown", (event) => { if (event.key === "Enter") reload(); });
    } else if (pageName === "dashboard") {
      await loadDashboard();
      $("#apply-dates").addEventListener("click", loadDashboard);
    }
    else if (pageName === "analytics") {
      $("#analytics-view").hidden = false;
      await loadAnalytics();
      $("#load-revenue").addEventListener("click", loadAnalytics);
    } else if (pageName === "recommendations") {
      $("#recommendations-view").hidden = false;
      await loadRecommendationCustomers();
      $("#recommendation-empty").hidden = false;
      $("#load-recommendations").addEventListener("click", loadRecommendations);
    }
  } catch (error) {
    showNotice(`${error.message} Check that the database is configured and available.`);
  }
}

$("#menu-toggle").addEventListener("click", () => document.body.classList.toggle("sidebar-collapsed"));
$("#notification-button").addEventListener("click", () => showNotice("No database alerts are available."));

start();
