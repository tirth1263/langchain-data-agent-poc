const scenarios = [
  {
    id: "revenue-region",
    domain: "sales",
    question: "What is revenue by region?",
    summary:
      "The sales query returns four regions. North America leads this sample with $16,097.20 in revenue.",
    sql: `SELECT c.region,
       ROUND(SUM(o.quantity * o.unit_price * (1 - o.discount_pct)), 2) AS revenue
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
GROUP BY c.region
ORDER BY revenue DESC
LIMIT 25`,
    rows: [
      { region: "North America", revenue: 16097.2 },
      { region: "Asia Pacific", revenue: 12946.0 },
      { region: "Europe", revenue: 12574.0 },
      { region: "Latin America", revenue: 6197.8 }
    ]
  },
  {
    id: "product-revenue",
    domain: "sales",
    question: "Which products generated the most revenue?",
    summary:
      "Insight Dashboard is the top product in the sample, followed by Support Copilot and Executive KPI Wall.",
    sql: `SELECT p.product_name,
       ROUND(SUM(o.quantity * o.unit_price * (1 - o.discount_pct)), 2) AS revenue
FROM orders AS o
JOIN products AS p ON p.product_id = o.product_id
GROUP BY p.product_name
ORDER BY revenue DESC
LIMIT 10`,
    rows: [
      { product_name: "Insight Dashboard", revenue: 10946.0 },
      { product_name: "Support Copilot", revenue: 5715.7 },
      { product_name: "Executive KPI Wall", revenue: 5635.0 },
      { product_name: "Inventory Sentinel", revenue: 5632.9 },
      { product_name: "Revenue Forecast Pack", revenue: 5508.0 }
    ]
  },
  {
    id: "monthly-channel",
    domain: "sales",
    question: "Show monthly revenue by channel.",
    summary:
      "The monthly channel view shows Direct peaking in April and Online gaining strength in May and June.",
    sql: `SELECT strftime('%Y-%m', order_date) AS month,
       channel,
       ROUND(SUM(quantity * unit_price * (1 - discount_pct)), 2) AS revenue
FROM orders
GROUP BY month, channel
ORDER BY month, channel`,
    rows: [
      { month: "2026-01", channel: "Direct", revenue: 2926.6 },
      { month: "2026-02", channel: "Direct", revenue: 4060.6 },
      { month: "2026-03", channel: "Direct", revenue: 1842.4 },
      { month: "2026-04", channel: "Direct", revenue: 4574.0 },
      { month: "2026-05", channel: "Direct", revenue: 3363.6 },
      { month: "2026-06", channel: "Direct", revenue: 3024.4 }
    ]
  },
  {
    id: "reorder",
    domain: "sales",
    question: "Which products are below reorder level?",
    summary:
      "Four products are at or below reorder level, with Executive KPI Wall and Support Copilot needing the fastest attention.",
    sql: `SELECT product_name, category, stock_quantity, reorder_level
FROM products
WHERE stock_quantity <= reorder_level
ORDER BY stock_quantity ASC, product_name`,
    rows: [
      { product_name: "Executive KPI Wall", category: "Analytics", stock_quantity: 8, reorder_level: 10 },
      { product_name: "Support Copilot", category: "Service", stock_quantity: 9, reorder_level: 16 },
      { product_name: "Revenue Forecast Pack", category: "Analytics", stock_quantity: 12, reorder_level: 15 },
      { product_name: "Customer 360 Add-on", category: "Data", stock_quantity: 21, reorder_level: 22 }
    ]
  },
  {
    id: "open-priority",
    domain: "support",
    question: "How many open support tickets are there by priority?",
    summary:
      "Urgent tickets are the largest unresolved group in this support sample, followed by High priority tickets.",
    sql: `SELECT priority, COUNT(*) AS open_ticket_count
FROM support_tickets
WHERE status != 'Closed'
GROUP BY priority
ORDER BY open_ticket_count DESC`,
    rows: [
      { priority: "Urgent", open_ticket_count: 5 },
      { priority: "High", open_ticket_count: 4 },
      { priority: "Medium", open_ticket_count: 3 }
    ]
  },
  {
    id: "resolution-category",
    domain: "support",
    question: "What is the average resolution time by ticket category?",
    summary:
      "Performance and Billing take the longest to resolve in the closed-ticket sample.",
    sql: `SELECT category,
       ROUND(AVG(resolution_hours), 1) AS avg_resolution_hours
FROM support_tickets
WHERE resolution_hours IS NOT NULL
GROUP BY category
ORDER BY avg_resolution_hours DESC
LIMIT 25`,
    rows: [
      { category: "Performance", avg_resolution_hours: 18.8 },
      { category: "Billing", avg_resolution_hours: 16.2 },
      { category: "Data Quality", avg_resolution_hours: 10.0 },
      { category: "Login", avg_resolution_hours: 4.6 }
    ]
  },
  {
    id: "urgent-segments",
    domain: "support",
    question: "Which customer segments have the most urgent tickets?",
    summary:
      "Enterprise accounts dominate urgent ticket volume in this sample, making them the clearest escalation focus.",
    sql: `SELECT c.segment, COUNT(*) AS urgent_ticket_count
FROM support_tickets AS t
JOIN customers AS c ON c.customer_id = t.customer_id
WHERE t.priority = 'Urgent'
GROUP BY c.segment
ORDER BY urgent_ticket_count DESC
LIMIT 25`,
    rows: [
      { segment: "Enterprise", urgent_ticket_count: 6 },
      { segment: "SMB", urgent_ticket_count: 1 }
    ]
  },
  {
    id: "status",
    domain: "support",
    question: "Show support tickets by status.",
    summary:
      "Closed tickets are the largest status group, while twelve tickets remain either open or in progress.",
    sql: `SELECT status, COUNT(*) AS ticket_count
FROM support_tickets
GROUP BY status
ORDER BY ticket_count DESC`,
    rows: [
      { status: "Closed", ticket_count: 12 },
      { status: "Open", ticket_count: 7 },
      { status: "In Progress", ticket_count: 5 }
    ]
  }
];

let activeDomain = "sales";
let activeId = "revenue-region";

const els = {
  questionList: document.querySelector("#question-list"),
  domainButtons: document.querySelectorAll("[data-domain]"),
  activeDomain: document.querySelector("#active-domain"),
  activeQuestion: document.querySelector("#active-question"),
  topMetric: document.querySelector("#top-metric"),
  summary: document.querySelector("#summary-text"),
  sql: document.querySelector("#sql-block"),
  chart: document.querySelector("#chart"),
  head: document.querySelector("#result-head"),
  body: document.querySelector("#result-body")
};

els.domainButtons.forEach((button) => {
  button.addEventListener("click", () => {
    activeDomain = button.dataset.domain;
    activeId = scenarios.find((scenario) => scenario.domain === activeDomain).id;
    render();
  });
});

function render() {
  const scenario = scenarios.find((item) => item.id === activeId) || scenarios[0];
  const domainScenarios = scenarios.filter((item) => item.domain === activeDomain);
  const numericKey = getNumericKey(scenario.rows[0]);

  els.domainButtons.forEach((button) => {
    button.classList.toggle("selected", button.dataset.domain === activeDomain);
  });

  els.questionList.innerHTML = "";
  domainScenarios.forEach((item) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = item.id === activeId ? "question selected" : "question";
    button.innerHTML = `<span aria-hidden="true">SQL</span><strong>${item.question}</strong>`;
    button.addEventListener("click", () => {
      activeId = item.id;
      render();
    });
    els.questionList.append(button);
  });

  els.activeDomain.textContent = `${scenario.domain} domain`;
  els.activeQuestion.textContent = scenario.question;
  els.summary.textContent = scenario.summary;
  els.sql.textContent = scenario.sql;
  els.topMetric.textContent = numericKey ? formatNumber(scenario.rows[0][numericKey]) : "n/a";

  renderChart(scenario, numericKey);
  renderTable(scenario.rows);
}

function renderChart(scenario, numericKey) {
  const labelKey = Object.keys(scenario.rows[0] || {}).find((key) => key !== numericKey);
  const max = Math.max(...scenario.rows.map((row) => Number(row[numericKey] || 0)), 1);

  els.chart.innerHTML = "";
  const wrapper = document.createElement("div");
  wrapper.className = "bar-chart";
  scenario.rows.slice(0, 6).forEach((row) => {
    const value = Number(row[numericKey] || 0);
    const line = document.createElement("div");
    line.className = "bar-row";
    line.innerHTML = `
      <span>${row[labelKey]}</span>
      <div><i style="width:${Math.max((value / max) * 100, 8)}%"></i></div>
      <strong>${formatNumber(value)}</strong>
    `;
    wrapper.append(line);
  });
  els.chart.append(wrapper);
}

function renderTable(rows) {
  const columns = Object.keys(rows[0] || {});
  els.head.innerHTML = `<tr>${columns
    .map((column) => `<th>${column.replaceAll("_", " ")}</th>`)
    .join("")}</tr>`;
  els.body.innerHTML = rows
    .slice(0, 6)
    .map(
      (row) =>
        `<tr>${columns
          .map((column) => `<td>${formatValue(row[column])}</td>`)
          .join("")}</tr>`
    )
    .join("");
}

function getNumericKey(row) {
  return Object.keys(row || {}).find((key) => typeof row[key] === "number");
}

function formatValue(value) {
  return typeof value === "number" ? formatNumber(value) : value;
}

function formatNumber(value) {
  if (value >= 1000) {
    return `$${value.toLocaleString("en-US", {
      minimumFractionDigits: 0,
      maximumFractionDigits: 2
    })}`;
  }
  return value.toLocaleString("en-US", {
    minimumFractionDigits: Number.isInteger(value) ? 0 : 1,
    maximumFractionDigits: 2
  });
}

render();

