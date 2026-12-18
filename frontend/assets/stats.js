/* Statistics page: loads /api/stats/* and draws charts + tables. */
const StatsPage = (() => {
  const $s = (selector) => document.querySelector(selector);
  const ghs = (v) => `GHS ${Number(v ?? 0).toLocaleString(undefined, { maximumFractionDigits: 0 })}`;
  const pval = (p) => (p === null || p === undefined ? "–" : p < 0.0001 ? "< 0.0001" : p.toFixed(4));
  const esc = (v) => String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  async function get(path) {
    const response = await fetch(`/api/stats/${path}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Could not load statistics.");
    return data;
  }

  function kpis(target, items) {
    target.innerHTML = items.map(([label, value, hint]) =>
      `<div class="readout-item"><span class="r-label">${esc(label)}</span><strong class="r-value">${esc(value)}</strong><span class="r-hint">${esc(hint || "")}</span></div>`).join("");
  }

  function histLabels(hist) { return hist.map((b) => `${Math.round(b.from)}–${Math.round(b.to)}`); }

  async function descriptive() {
    const d = await get("descriptive");
    const o = d.order_value;
    kpis($s("#stat-kpis"), [
      ["Mean order value", ghs(o.mean), `95% CI ${ghs(o.ci95_mean[0])} – ${ghs(o.ci95_mean[1])}`],
      ["Median order value", ghs(o.median), "The 'typical' order"],
      ["Standard deviation", ghs(o.std), `CV ${o.coefficient_of_variation}`],
      ["Skewness", o.skewness, o.skewness > 0.5 ? "Right-skewed: a few big baskets" : "Roughly symmetric"],
    ]);
    Charts.bars($s("#chart-order-hist"), { labels: histLabels(o.histogram), values: o.histogram.map((b) => b.count), yTitle: "Orders", xTitle: "Order value (GHS)", label: "Histogram of order values" });
    const sp = d.customer_spending;
    Charts.bars($s("#chart-spend-hist"), { labels: histLabels(sp.histogram), values: sp.histogram.map((b) => b.count), color: Charts.PALETTE[5], yTitle: "Customers", xTitle: "Total spending (GHS)", label: "Histogram of customer spending" });
    Charts.bars($s("#chart-rating-dist"), { labels: d.rating.distribution.map((r) => `${r.rating} star${r.rating === 1 ? "" : "s"}`), values: d.rating.distribution.map((r) => r.count), color: Charts.PALETTE[2], yTitle: "Reviews", label: "Rating distribution" });
    Charts.bars($s("#chart-items-hist"), { labels: d.items_per_order.histogram.map((b) => String(Math.round(b.from))), values: d.items_per_order.histogram.map((b) => b.count), color: Charts.PALETTE[4], yTitle: "Orders", xTitle: "Products in the order", label: "Items per order" });
    $s("#desc-table").innerHTML = [["Order value (GHS)", d.order_value], ["Customer spending (GHS)", d.customer_spending], ["Items per order", d.items_per_order], ["Product price (GHS)", d.product_price], ["Review rating", d.rating]]
      .map(([name, s]) => `<tr><td><b>${name}</b></td><td>${s.n}</td><td>${s.mean}</td><td>${s.median}</td><td>${s.std ?? "–"}</td><td>${s.min}</td><td>${s.q1}</td><td>${s.q3}</td><td>${s.max}</td><td>${s.skewness ?? "–"}</td></tr>`).join("");
    $s("#desc-note").textContent = d.note;
  }

  async function trend() {
    const d = await get("trend");
    const labels = d.months.map((m) => m.month).concat(d.forecast.map((f) => f.month));
    const pad = (arr) => arr.concat(d.forecast.map(() => null));
    const nulls = d.months.map(() => null);
    Charts.line($s("#chart-trend"), {
      labels, label: "Monthly revenue with trend line and forecast", yFormat: (v) => `${Math.round(v / 1000)}k`, yTitle: "GHS",
      series: [
        { name: "Revenue", values: pad(d.months.map((m) => m.revenue)), color: Charts.PALETTE[0] },
        { name: "3-month average", values: pad(d.months.map((m) => m.moving_avg_3)), color: Charts.PALETTE[2], dots: false },
        { name: "Linear trend", values: pad(d.months.map((m) => m.trend_line)).map((v, i) => (v === null && i >= d.months.length ? d.forecast[i - d.months.length].revenue : v)), color: Charts.PALETTE[1], dashed: true, dots: false },
      ],
      band: { low: nulls.concat(d.forecast.map((f) => f.low)), high: nulls.concat(d.forecast.map((f) => f.high)) },
    });
    const r = d.regression;
    kpis($s("#trend-kpis"), [
      ["Slope", ghs(r.slope_per_month), `per month, ± ${ghs(r.std_error_slope)} (std. error)`],
      ["R²", r.r_squared, "Share of variation explained by time"],
      ["p-value", pval(r.p_value), r.p_value < 0.05 ? "Significant at 5%" : "Not significant"],
      ["Next month forecast", ghs(d.forecast[0].revenue), `${ghs(d.forecast[0].low)} – ${ghs(d.forecast[0].high)}`],
    ]);
    $s("#trend-conclusion").textContent = d.conclusion;
    $s("#growth-rows").innerHTML = d.months.map((m) => `<tr><td>${m.month}</td><td>${ghs(m.revenue)}</td><td>${m.orders}</td><td class="${m.growth_percent < 0 ? "neg" : "pos"}">${m.growth_percent === null ? "–" : (m.growth_percent > 0 ? "+" : "") + m.growth_percent + "%"}</td></tr>`).join("");
  }

  let corr;
  function drawScatter(kind) {
    const map = {
      price: ["price", "units_sold", "Price (GHS)", "Units sold"],
      reviews: ["review_count", "units_sold", "Number of reviews", "Units sold"],
      rating: ["avg_rating", "units_sold", "Average rating", "Units sold"],
    };
    const [x, y, xt, yt] = map[kind];
    const pts = corr.scatter.filter((p) => p[x] !== null).map((p) => ({ x: p[x], y: p[y], label: p.name }));
    Charts.scatter($s("#chart-scatter"), { points: pts, xTitle: xt, yTitle: yt, label: `${yt} against ${xt}` });
  }

  async function correlation() {
    corr = await get("correlation");
    $s("#corr-cards").innerHTML = corr.correlations.map((c) => `
      <article class="panel corr-card"><h3>${esc(c.question)}</h3>
        <div class="corr-r ${c.pearson_p < 0.05 ? "sig" : ""}">r = ${c.pearson_r}</div>
        <p>${esc(c.conclusion)}</p>
        <small>Spearman ρ = ${c.spearman_rho} (p ${pval(c.spearman_p)}) · n = ${c.n} products · Pearson p ${pval(c.pearson_p)}</small></article>`).join("");
    drawScatter("price");
    $s("#scatter-choice").addEventListener("change", (e) => drawScatter(e.target.value));
    $s("#corr-note").textContent = corr.note;
  }

  async function hypothesis() {
    const d = await get("hypothesis");
    $s("#hyp-rows").innerHTML = d.tests.map((t) => `<tr>
      <td><b>${esc(t.name)}</b><br><small>${esc(t.test)}</small></td><td>${esc(t.h0)}</td>
      <td>${t.statistic}${t.dof ? ` (df ${t.dof})` : ""}</td><td>${pval(t.p_value)}</td>
      <td><span class="badge ${t.result.startsWith("Reject") ? "status-delivered" : "status-pending"}">${esc(t.result)}</span></td>
      <td>${esc(t.conclusion)}</td></tr>`).join("");
    $s("#hyp-note").textContent = d.note;
  }

  async function load() {
    const steps = [descriptive, trend, correlation, hypothesis];
    const results = await Promise.allSettled(steps.map((fn) => fn()));
    const failed = results.filter((r) => r.status === "rejected");
    if (failed.length) throw new Error(failed[0].reason.message);
  }

  return { load };
})();
