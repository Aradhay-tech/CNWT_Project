/* ═══════════════════════════════════════════════════════════
   MANET Trust-AODV — Dashboard Application Logic
   Fetches simulation data and renders all interactive charts
   ═══════════════════════════════════════════════════════════ */

document.addEventListener("DOMContentLoaded", () => {
    fetch("/api/data")
        .then(r => r.json())
        .then(data => {
            hideLoader();
            populateKPIs(data);
            renderPDRTimeChart(data);
            renderPDRBarChart(data);
            renderTrustEvolution(data);
            renderThroughputChart(data);
            renderDropsChart(data);
            renderTopology(data);
            renderNodeTable(data);
            renderAlertLog(data);
            setupSearch(data);
            setNavTime();
        })
        .catch(err => {
            console.error("Failed to load data:", err);
            document.getElementById("loading-overlay").innerHTML =
                '<p style="color:#f87171;font-size:1.1rem;">Failed to load simulation data.</p>';
        });
});

/* ── Helpers ─────────────────────────────────────────────── */
function hideLoader() {
    setTimeout(() => {
        document.getElementById("loading-overlay").classList.add("hidden");
    }, 800);
}

function setNavTime() {
    const now = new Date();
    document.getElementById("nav-time").textContent =
        now.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" });
}

function animateValue(el, end, suffix = "", decimals = 1) {
    let start = 0;
    const duration = 1200;
    const stepTime = 16;
    const steps = duration / stepTime;
    const increment = end / steps;
    let current = 0;
    const timer = setInterval(() => {
        current += increment;
        if (current >= end) {
            current = end;
            clearInterval(timer);
        }
        el.textContent = current.toFixed(decimals) + suffix;
    }, stepTime);
}

/* Chart.js global defaults */
Chart.defaults.color = "#94a3b8";
Chart.defaults.font.family = "'Inter', sans-serif";
Chart.defaults.font.size = 12;
Chart.defaults.plugins.legend.display = false;
Chart.defaults.elements.point.radius = 0;
Chart.defaults.elements.point.hoverRadius = 5;
Chart.defaults.elements.line.tension = 0.35;
Chart.defaults.scale.grid = { color: "rgba(255,255,255,0.04)" };
Chart.defaults.scale.border = { color: "rgba(255,255,255,0.06)" };

/* ── KPI Cards ──────────────────────────────────────────── */
function populateKPIs(data) {
    const v = data.vanilla.overall;
    const t = data.trust.overall;
    const improvement = t.overall_pdr - v.overall_pdr;
    const threats = data.blackhole_ids.length + data.grayhole_ids.length;

    animateValue(document.getElementById("val-vanilla-pdr"), v.overall_pdr, "%");
    animateValue(document.getElementById("val-trust-pdr"), t.overall_pdr, "%");
    animateValue(document.getElementById("val-improvement"), improvement, "%");
    animateValue(document.getElementById("val-threats"), threats, "", 0);

    document.getElementById("det-vanilla-sent").textContent = `${v.total_packets_sent} sent`;
    document.getElementById("det-vanilla-drop").textContent = `${v.total_packets_dropped} dropped`;
    document.getElementById("det-trust-sent").textContent = `${t.total_packets_sent} sent`;
    document.getElementById("det-trust-drop").textContent = `${t.total_packets_dropped} dropped`;
    document.getElementById("det-blackholes").textContent = `${data.blackhole_ids.length} Black Holes`;
    document.getElementById("det-grayholes").textContent = `${data.grayhole_ids.length} Gray Holes`;

    const achieved = t.overall_pdr >= 85;
    document.getElementById("det-target-status").textContent =
        achieved ? "✅ Target PDR 85% ACHIEVED" : "⚠️ Below 85% target";
    document.getElementById("det-target-status").style.color =
        achieved ? "#34d399" : "#fbbf24";

    // Animate bars
    setTimeout(() => {
        document.getElementById("bar-vanilla").style.width = v.overall_pdr + "%";
        document.getElementById("bar-trust").style.width = t.overall_pdr + "%";
        document.getElementById("bar-improve").style.width = Math.min(improvement * 2, 100) + "%";
        document.getElementById("bar-threat").style.width = (threats / data.config.num_nodes * 100) + "%";
    }, 300);
}

/* ── PDR Over Time ──────────────────────────────────────── */
function renderPDRTimeChart(data) {
    const ctx = document.getElementById("chart-pdr-time").getContext("2d");

    // Compute rolling averages
    const window = 5;
    const vSmooth = rollingAvg(data.vanilla.pdr_series, window);
    const tSmooth = rollingAvg(data.trust.pdr_series, window);

    new Chart(ctx, {
        type: "line",
        data: {
            labels: data.vanilla.rounds,
            datasets: [
                {
                    label: "Vanilla AODV",
                    data: vSmooth,
                    borderColor: "#ef4444",
                    backgroundColor: "rgba(239, 68, 68, 0.08)",
                    borderWidth: 2.5,
                    fill: true,
                },
                {
                    label: "Trust-AODV",
                    data: tSmooth,
                    borderColor: "#10b981",
                    backgroundColor: "rgba(16, 185, 129, 0.08)",
                    borderWidth: 2.5,
                    fill: true,
                },
                {
                    label: "Target 85%",
                    data: data.vanilla.rounds.map(() => 85),
                    borderColor: "#f59e0b",
                    borderDash: [8, 4],
                    borderWidth: 1.5,
                    pointRadius: 0,
                    fill: false,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: "index", intersect: false },
            plugins: {
                tooltip: {
                    backgroundColor: "rgba(17, 24, 39, 0.95)",
                    borderColor: "rgba(99, 102, 241, 0.2)",
                    borderWidth: 1,
                    titleFont: { weight: "600" },
                    callbacks: {
                        label: ctx => `${ctx.dataset.label}: ${ctx.parsed.y.toFixed(1)}%`,
                    },
                },
            },
            scales: {
                x: { title: { display: true, text: "Simulation Round", color: "#64748b" } },
                y: { min: 0, max: 105, title: { display: true, text: "PDR (%)", color: "#64748b" } },
            },
        },
    });
}

function rollingAvg(arr, w) {
    const out = [];
    for (let i = 0; i < arr.length; i++) {
        const start = Math.max(0, i - w + 1);
        const slice = arr.slice(start, i + 1);
        out.push(slice.reduce((a, b) => a + b, 0) / slice.length);
    }
    return out;
}

/* ── PDR Comparison Bar ─────────────────────────────────── */
function renderPDRBarChart(data) {
    const ctx = document.getElementById("chart-pdr-bar").getContext("2d");
    new Chart(ctx, {
        type: "bar",
        data: {
            labels: ["Vanilla AODV", "Trust-AODV"],
            datasets: [{
                data: [data.vanilla.overall.overall_pdr, data.trust.overall.overall_pdr],
                backgroundColor: [
                    "rgba(239, 68, 68, 0.7)",
                    "rgba(16, 185, 129, 0.7)",
                ],
                borderColor: ["#ef4444", "#10b981"],
                borderWidth: 2,
                borderRadius: 8,
                barPercentage: 0.5,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                tooltip: {
                    backgroundColor: "rgba(17, 24, 39, 0.95)",
                    borderColor: "rgba(99, 102, 241, 0.2)",
                    borderWidth: 1,
                    callbacks: { label: ctx => `PDR: ${ctx.parsed.y.toFixed(1)}%` },
                },
            },
            scales: {
                x: { grid: { display: false } },
                y: {
                    min: 0, max: 110,
                    title: { display: true, text: "PDR (%)", color: "#64748b" },
                },
            },
        },
        plugins: [{
            afterDraw(chart) {
                const ctx2 = chart.ctx;
                // Draw target line
                const yScale = chart.scales.y;
                const y85 = yScale.getPixelForValue(85);
                ctx2.save();
                ctx2.setLineDash([6, 4]);
                ctx2.strokeStyle = "#f59e0b";
                ctx2.lineWidth = 1.5;
                ctx2.beginPath();
                ctx2.moveTo(chart.chartArea.left, y85);
                ctx2.lineTo(chart.chartArea.right, y85);
                ctx2.stroke();
                ctx2.restore();

                // Draw value labels
                chart.data.datasets[0].data.forEach((val, i) => {
                    const meta = chart.getDatasetMeta(0);
                    const bar = meta.data[i];
                    ctx2.save();
                    ctx2.textAlign = "center";
                    ctx2.font = "700 14px Inter, sans-serif";
                    ctx2.fillStyle = "#f1f5f9";
                    ctx2.fillText(val.toFixed(1) + "%", bar.x, bar.y - 10);
                    ctx2.restore();
                });
            },
        }],
    });
}

/* ── Trust Score Evolution ──────────────────────────────── */
function renderTrustEvolution(data) {
    const ctx = document.getElementById("chart-trust-evo").getContext("2d");
    const evo = data.trust_evolution;
    const datasets = [];

    const colorMap = {
        Normal: { border: "#10b981", bg: "rgba(16,185,129,0.06)" },
        BlackHole: { border: "#ef4444", bg: "rgba(239,68,68,0.06)" },
        GrayHole: { border: "#f59e0b", bg: "rgba(245,158,11,0.06)" },
    };

    for (const [label, history] of Object.entries(evo)) {
        const type = label.startsWith("Normal") ? "Normal"
            : label.startsWith("BlackHole") ? "BlackHole" : "GrayHole";
        datasets.push({
            label,
            data: history,
            borderColor: colorMap[type].border,
            backgroundColor: colorMap[type].bg,
            borderWidth: type === "Normal" ? 2 : 2.5,
            borderDash: type === "BlackHole" ? [8, 4] : type === "GrayHole" ? [4, 4] : [],
            fill: false,
        });
    }

    // Threshold line
    const maxLen = Math.max(...Object.values(evo).map(h => h.length));
    datasets.push({
        label: "Trust Threshold",
        data: Array(maxLen).fill(0.2),
        borderColor: "rgba(239, 68, 68, 0.4)",
        borderDash: [3, 3],
        borderWidth: 1,
        pointRadius: 0,
        fill: false,
    });

    new Chart(ctx, {
        type: "line",
        data: {
            labels: Array.from({ length: maxLen }, (_, i) => i),
            datasets,
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: "index", intersect: false },
            plugins: {
                legend: { display: true, position: "top", labels: { boxWidth: 14, padding: 14 } },
                tooltip: {
                    backgroundColor: "rgba(17, 24, 39, 0.95)",
                    borderColor: "rgba(99, 102, 241, 0.2)",
                    borderWidth: 1,
                },
            },
            scales: {
                x: { title: { display: true, text: "Simulation Round", color: "#64748b" } },
                y: { min: -0.05, max: 1.05, title: { display: true, text: "Trust Score", color: "#64748b" } },
            },
        },
    });
}

/* ── Throughput Chart ────────────────────────────────────── */
function renderThroughputChart(data) {
    const ctx = document.getElementById("chart-throughput").getContext("2d");
    const vTotal = data.vanilla.delivered_series.reduce((a, b) => a + b, 0);
    const tTotal = data.trust.delivered_series.reduce((a, b) => a + b, 0);

    new Chart(ctx, {
        type: "doughnut",
        data: {
            labels: ["Vanilla Delivered", "Vanilla Dropped", "Trust Delivered", "Trust Dropped"],
            datasets: [
                {
                    label: "Vanilla AODV",
                    data: [data.vanilla.overall.total_packets_delivered, data.vanilla.overall.total_packets_dropped],
                    backgroundColor: ["rgba(239, 68, 68, 0.6)", "rgba(239, 68, 68, 0.15)"],
                    borderColor: ["#ef4444", "rgba(239, 68, 68, 0.3)"],
                    borderWidth: 2,
                },
                {
                    label: "Trust-AODV",
                    data: [data.trust.overall.total_packets_delivered, data.trust.overall.total_packets_dropped],
                    backgroundColor: ["rgba(16, 185, 129, 0.6)", "rgba(16, 185, 129, 0.15)"],
                    borderColor: ["#10b981", "rgba(16, 185, 129, 0.3)"],
                    borderWidth: 2,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "55%",
            plugins: {
                legend: { display: true, position: "bottom", labels: { boxWidth: 12, padding: 10, font: { size: 11 } } },
                tooltip: {
                    backgroundColor: "rgba(17, 24, 39, 0.95)",
                    borderColor: "rgba(99, 102, 241, 0.2)",
                    borderWidth: 1,
                    callbacks: { label: ctx => `${ctx.label}: ${ctx.parsed} packets` },
                },
            },
        },
        plugins: [{
            afterDraw(chart) {
                const ctx2 = chart.ctx;
                const { width, height } = chart;
                ctx2.save();
                ctx2.textAlign = "center";
                ctx2.font = "800 22px Inter, sans-serif";
                ctx2.fillStyle = "#f1f5f9";
                ctx2.fillText(tTotal, width / 2, height / 2 - 4);
                ctx2.font = "500 11px Inter, sans-serif";
                ctx2.fillStyle = "#64748b";
                ctx2.fillText("Trust Delivered", width / 2, height / 2 + 14);
                ctx2.restore();
            },
        }],
    });
}

/* ── Packet Drops Comparison ─────────────────────────────── */
function renderDropsChart(data) {
    const ctx = document.getElementById("chart-drops").getContext("2d");
    new Chart(ctx, {
        type: "bar",
        data: {
            labels: data.vanilla.rounds,
            datasets: [
                {
                    label: "Vanilla AODV Drops",
                    data: data.vanilla.dropped_series,
                    backgroundColor: "rgba(239, 68, 68, 0.45)",
                    borderColor: "#ef4444",
                    borderWidth: 1,
                    borderRadius: 2,
                },
                {
                    label: "Trust-AODV Drops",
                    data: data.trust.dropped_series,
                    backgroundColor: "rgba(16, 185, 129, 0.45)",
                    borderColor: "#10b981",
                    borderWidth: 1,
                    borderRadius: 2,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: "index", intersect: false },
            plugins: {
                legend: { display: true, position: "top", labels: { boxWidth: 12, padding: 16 } },
                tooltip: {
                    backgroundColor: "rgba(17, 24, 39, 0.95)",
                    borderColor: "rgba(99, 102, 241, 0.2)",
                    borderWidth: 1,
                },
            },
            scales: {
                x: {
                    title: { display: true, text: "Simulation Round", color: "#64748b" },
                    ticks: { maxTicksLimit: 20 },
                    grid: { display: false },
                },
                y: {
                    title: { display: true, text: "Packets Dropped", color: "#64748b" },
                    beginAtZero: true,
                },
            },
        },
    });
}

/* ── Network Topology Canvas ─────────────────────────────── */
function renderTopology(data) {
    const canvas = document.getElementById("canvas-topology");
    const container = canvas.parentElement;
    canvas.width = container.clientWidth;
    canvas.height = container.clientHeight;
    const ctx = canvas.getContext("2d");

    const areaSize = data.config.area_size;
    const pad = 30;
    const w = canvas.width - pad * 2;
    const h = canvas.height - pad * 2;
    const scaleX = x => pad + (x / areaSize) * w;
    const scaleY = y => pad + (1 - y / areaSize) * h;

    // Background
    ctx.fillStyle = "#0d1117";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Grid lines
    ctx.strokeStyle = "rgba(255,255,255,0.03)";
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
        const gx = pad + (w / 4) * i;
        const gy = pad + (h / 4) * i;
        ctx.beginPath(); ctx.moveTo(gx, pad); ctx.lineTo(gx, pad + h); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(pad, gy); ctx.lineTo(pad + w, gy); ctx.stroke();
    }

    // Edges
    ctx.strokeStyle = "rgba(99, 102, 241, 0.08)";
    ctx.lineWidth = 0.8;
    for (const edge of data.topology.edges) {
        const s = data.topology.nodes[edge.source];
        const t = data.topology.nodes[edge.target];
        ctx.beginPath();
        ctx.moveTo(scaleX(s.x), scaleY(s.y));
        ctx.lineTo(scaleX(t.x), scaleY(t.y));
        ctx.stroke();
    }

    // Nodes
    const bh = new Set(data.blackhole_ids);
    const gh = new Set(data.grayhole_ids);

    for (const node of data.topology.nodes) {
        const x = scaleX(node.x);
        const y = scaleY(node.y);
        let color, size, glowColor;

        if (bh.has(node.id)) {
            color = "#ef4444"; size = 8; glowColor = "rgba(239,68,68,0.3)";
        } else if (gh.has(node.id)) {
            color = "#f59e0b"; size = 7; glowColor = "rgba(245,158,11,0.3)";
        } else {
            color = "#10b981"; size = 5; glowColor = "rgba(16,185,129,0.2)";
        }

        // Glow
        ctx.beginPath();
        ctx.arc(x, y, size + 6, 0, Math.PI * 2);
        ctx.fillStyle = glowColor;
        ctx.fill();

        // Node circle
        ctx.beginPath();
        ctx.arc(x, y, size, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();
        ctx.strokeStyle = "rgba(255,255,255,0.2)";
        ctx.lineWidth = 1;
        ctx.stroke();

        // Label
        ctx.fillStyle = "rgba(255,255,255,0.6)";
        ctx.font = "500 9px 'JetBrains Mono', monospace";
        ctx.textAlign = "center";
        ctx.fillText(node.id, x, y - size - 5);
    }

    // Transmission range indicator (legend)
    ctx.fillStyle = "rgba(255,255,255,0.3)";
    ctx.font = "400 10px 'Inter', sans-serif";
    ctx.textAlign = "left";
    ctx.fillText(`TX Range: ${data.config.tx_range}m`, pad + 4, canvas.height - 8);
}

/* ── Node Table ──────────────────────────────────────────── */
function renderNodeTable(data) {
    const tbody = document.getElementById("node-table-body");
    const bh = new Set(data.blackhole_ids);
    const gh = new Set(data.grayhole_ids);

    for (const node of data.node_table) {
        const tr = document.createElement("tr");
        tr.dataset.nodeId = node.id;

        // ID
        const tdId = document.createElement("td");
        tdId.textContent = `#${node.id}`;
        tdId.style.fontWeight = "600";
        tdId.style.color = "#f1f5f9";

        // Trust
        const tdTrust = document.createElement("td");
        const trustColor = node.trust >= 0.7 ? "#10b981"
            : node.trust >= 0.3 ? "#f59e0b" : "#ef4444";
        tdTrust.innerHTML = `
            <div class="trust-bar-cell">
                <span style="color:${trustColor};min-width:36px">${node.trust.toFixed(2)}</span>
                <div class="trust-mini-bar">
                    <div class="trust-mini-fill" style="width:${node.trust * 100}%;background:${trustColor}"></div>
                </div>
            </div>`;

        // Type
        const tdType = document.createElement("td");
        const typeClass = bh.has(node.id) ? "tag-blackhole"
            : gh.has(node.id) ? "tag-grayhole" : "tag-normal";
        const typeLabel = bh.has(node.id) ? "Black Hole"
            : gh.has(node.id) ? "Gray Hole" : "Normal";
        tdType.innerHTML = `<span class="type-tag ${typeClass}">${typeLabel}</span>`;

        // Status
        const tdStatus = document.createElement("td");
        const isMal = bh.has(node.id) || gh.has(node.id);
        const statusClass = isMal ? "status-mal" : "status-ok";
        const statusText = isMal ? "Malicious" : "Trusted";
        tdStatus.innerHTML = `
            <span class="status-indicator ${statusClass}">
                <span class="status-circle"></span>
                ${statusText}
            </span>`;

        tr.append(tdId, tdTrust, tdType, tdStatus);
        tbody.appendChild(tr);
    }
}

/* ── Alert Log ──────────────────────────────────────────── */
function renderAlertLog(data) {
    const log = document.getElementById("alert-log");
    const alerts = data.alerts;
    document.getElementById("alert-count").textContent = `${alerts.length} alerts`;

    alerts.forEach((alert, i) => {
        const div = document.createElement("div");
        div.className = "alert-item";
        div.style.animationDelay = `${i * 0.1}s`;

        const sevClass = alert.severity === "CRITICAL" ? "sev-critical" : "sev-high";
        const icon = alert.severity === "CRITICAL" ? "🔴" : "🟡";

        div.innerHTML = `
            <span class="alert-severity ${sevClass}">${alert.severity}</span>
            <div class="alert-content">
                <div class="alert-title">${icon} ${alert.type} Attack — Node #${alert.node}</div>
                <div class="alert-msg">${alert.message}</div>
            </div>
            <span class="alert-time">${alert.time}</span>
        `;
        log.appendChild(div);
    });
}

/* ── Search ──────────────────────────────────────────────── */
function setupSearch(data) {
    document.getElementById("node-search").addEventListener("input", function () {
        const query = this.value.toLowerCase();
        const rows = document.querySelectorAll("#node-table-body tr");
        rows.forEach(row => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(query) ? "" : "none";
        });
    });
}
