import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LineElement,
  LinearScale,
  PointElement,
  Title,
  Tooltip,
} from "chart.js";
import { Bar, Doughnut, Line } from "react-chartjs-2";
import "./FinSightAnalyst.css";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend
);

const TABS = [
  { id: "overview", label: "Executive Overview" },
  { id: "transactions", label: "Transaction Intelligence" },
  { id: "regions", label: "Regional Performance" },
  { id: "quality", label: "Data Quality" },
  { id: "etl", label: "ETL Monitoring" },
  { id: "fraud", label: "Fraud Analytics" },
  { id: "customers", label: "Customer Analytics" },
  { id: "forecast", label: "Financial Forecasting" },
  { id: "ai", label: "AI Analyst" },
  { id: "reports", label: "Reporting & Exports" },
];

const QUICK_PROMPTS = [
  "What is the total transaction volume and active accounts?",
  "Show regional exposure across provinces",
  "What is the monthly growth percentage change?",
  "Show synthetic fraud rate and risk monitoring",
  "Show data quality and pipeline ingestion errors",
];

function fmtCurrency(v) {
  const n = Number(v || 0);
  return `$${n.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })} CAD`;
}

function fmtNum(v) {
  return Number(v || 0).toLocaleString();
}

function DataTable({ rows, emptyText = "No warehouse records available." }) {
  if (!rows || rows.length === 0) {
    return <p className="fs-subtitle">{emptyText}</p>;
  }
  const cols = Object.keys(rows[0]);
  return (
    <div className="fs-table-wrap">
      <table className="fs-table">
        <thead>
          <tr>
            {cols.map((c) => (
              <th key={c}>{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {cols.map((c) => (
                <td key={c}>{r[c] === null || r[c] === undefined ? "—" : String(r[c])}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function FinSightAnalyst({ user = null }) {
  const isSessionMode = Boolean(user);
  const directBase = import.meta.env.VITE_ANALYTICS_API_URL || "/analytics";
  const proxyBase = "/api/analytics";

  const [tab, setTab] = useState("overview");
  const [apiKey, setApiKey] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [metrics, setMetrics] = useState({});
  const [mlSummary, setMlSummary] = useState(null);
  const [fraudAlerts, setFraudAlerts] = useState([]);
  const [reports, setReports] = useState([]);
  const [regionFilter, setRegionFilter] = useState("ALL");
  const [channelFilter, setChannelFilter] = useState("ALL");
  const [question, setQuestion] = useState("");
  const [aiResult, setAiResult] = useState(null);

  const apiFetch = useCallback(
    async (path, options = {}) => {
      const base = isSessionMode ? proxyBase : directBase;
      const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
      if (!isSessionMode && apiKey) {
        headers["X-Analytics-Key"] = apiKey;
      }
      const res = await fetch(base + path, {
        ...options,
        credentials: isSessionMode ? "include" : "same-origin",
        headers,
      });
      if (!res.ok) {
        let msg = `HTTP ${res.status}`;
        try {
          const payload = await res.json();
          if (payload?.detail || payload?.error) msg = `${msg}: ${payload.detail || payload.error}`;
        } catch {
          // ignore non-json error body
        }
        throw new Error(msg);
      }
      return res.json();
    },
    [isSessionMode, apiKey, directBase]
  );

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const names = [
        "summary",
        "monthly",
        "growth",
        "regions",
        "channels",
        "fraud",
        "cohorts",
        "quality",
        "freshness",
        "lineage",
        "profiles",
        "quarantine",
      ];
      const settled = await Promise.all(
        names.map(async (n) => {
          const data = await apiFetch(`/metrics/${n}`);
          return [n, data.rows || []];
        })
      );
      setMetrics(Object.fromEntries(settled));

      const [mlRes, repRes, alertRes] = await Promise.allSettled([
        apiFetch("/ml/summary"),
        apiFetch("/reports/list"),
        apiFetch("/fraud/alerts?limit=15"),
      ]);
      if (mlRes.status === "fulfilled") setMlSummary(mlRes.value.results || null);
      if (repRes.status === "fulfilled") setReports(repRes.value.reports || []);
      if (alertRes.status === "fulfilled") setFraudAlerts(alertRes.value.alerts || []);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    if (isSessionMode) {
      loadWorkspace();
    }
  }, [isSessionMode, loadWorkspace]);

  async function handleAsk(promptOverride) {
    const q = (promptOverride ?? question).trim();
    if (!q) return;
    setLoading(true);
    setError("");
    try {
      const res = await apiFetch("/ask", {
        method: "POST",
        body: JSON.stringify({ question: q }),
      });
      setAiResult(res);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleGenerateReports() {
    setLoading(true);
    setError("");
    try {
      await apiFetch("/reports/generate", { method: "POST", body: JSON.stringify({}) });
      const repRes = await apiFetch("/reports/list");
      setReports(repRes.reports || []);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleReviewAlert(transactionId, status) {
    setError("");
    try {
      await apiFetch(`/fraud/alerts/${transactionId}/review`, {
        method: "POST",
        body: JSON.stringify({ status, reviewer: user?.email || "analyst", notes: `Marked ${status}` }),
      });
      const alertRes = await apiFetch("/fraud/alerts?limit=15");
      setFraudAlerts(alertRes.alerts || []);
    } catch (e) {
      setError(e.message);
    }
  }

  async function handleDownloadReport(filename) {
    setError("");
    try {
      const base = isSessionMode ? proxyBase : directBase;
      const headers = !isSessionMode && apiKey ? { "X-Analytics-Key": apiKey } : {};
      const res = await fetch(`${base}/reports/download/${encodeURIComponent(filename)}`, {
        credentials: isSessionMode ? "include" : "same-origin",
        headers,
      });
      if (!res.ok) throw new Error(`Download failed: HTTP ${res.status}`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(e.message);
    }
  }

  const summary = metrics.summary?.[0] || null;
  const freshness = metrics.freshness?.[0] || null;

  const filteredRegions = useMemo(() => {
    const rows = metrics.regions || [];
    return regionFilter === "ALL" ? rows : rows.filter((r) => r.region === regionFilter);
  }, [metrics.regions, regionFilter]);

  const filteredFraud = useMemo(() => {
    const rows = metrics.fraud || [];
    return channelFilter === "ALL" ? rows : rows.filter((r) => r.channel === channelFilter);
  }, [metrics.fraud, channelFilter]);

  const monthlyChartData = useMemo(() => {
    const rows = metrics.monthly || [];
    return {
      labels: rows.map((r) => String(r.month).slice(0, 7)),
      datasets: [
        {
          label: "Monthly Value (CAD)",
          data: rows.map((r) => Number(r.transaction_value || 0)),
          borderColor: "#1d4ed8",
          backgroundColor: "rgba(29, 78, 216, 0.14)",
          tension: 0.25,
        },
      ],
    };
  }, [metrics.monthly]);

  const regionChartData = useMemo(() => {
    return {
      labels: filteredRegions.map((r) => r.region),
      datasets: [
        {
          label: "Exposure (CAD)",
          data: filteredRegions.map((r) => Number(r.value || 0)),
          backgroundColor: ["#1d4ed8", "#0f766e", "#7c3aed", "#d97706"],
        },
      ],
    };
  }, [filteredRegions]);

  const channelChartData = useMemo(() => {
    const rows = metrics.channels || [];
    return {
      labels: rows.map((r) => r.channel),
      datasets: [
        {
          label: "Channel Volume",
          data: rows.map((r) => Number(r.transactions || 0)),
          backgroundColor: ["#2563eb", "#10b981", "#f59e0b"],
        },
      ],
    };
  }, [metrics.channels]);

  return (
    <main className="fs-wrap">
      <header className="fs-header">
        <div>
          <h1>FinSight AI Analyst</h1>
          <p className="fs-subtitle">
            Synthetic Canadian Banking Warehouse &amp; BI Workspace · Isolated from Live Trading Accounts
          </p>
        </div>

        <div className="fs-auth-box">
          {isSessionMode ? (
            <>
              <span className="fs-auth-badge">Session Proxy Authenticated ({user.email || user.name})</span>
              <button type="button" className="fs-btn" onClick={loadWorkspace} disabled={loading}>
                {loading ? "Refreshing..." : "Refresh Data"}
              </button>
            </>
          ) : (
            <>
              <label>
                API key{" "}
                <input
                  className="fs-input"
                  type="password"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder="Enter analytics key"
                  autoComplete="off"
                />
              </label>
              <button type="button" className="fs-btn" onClick={loadWorkspace} disabled={loading}>
                {loading ? "Loading..." : "Load Warehouse"}
              </button>
            </>
          )}
        </div>
      </header>

      <nav className="fs-tabs" role="tablist" aria-label="FinSight analytics sections">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            className={`fs-tab ${tab === t.id ? "active" : ""}`}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </nav>

      {error && (
        <div className="fs-alert" role="alert">
          {error}
        </div>
      )}

      {tab === "overview" && (
        <section>
          <div className="fs-kpis">
            <div className="fs-kpi-card">
              <div className="fs-kpi-label">Total Transactions</div>
              <div className="fs-kpi-value">{summary ? fmtNum(summary.transactions) : "—"}</div>
            </div>
            <div className="fs-kpi-card">
              <div className="fs-kpi-label">Transaction Value</div>
              <div className="fs-kpi-value">{summary ? fmtCurrency(summary.value) : "—"}</div>
            </div>
            <div className="fs-kpi-card">
              <div className="fs-kpi-label">Average Ticket</div>
              <div className="fs-kpi-value">{summary ? fmtCurrency(summary.avg_ticket_cad) : "—"}</div>
            </div>
            <div className="fs-kpi-card">
              <div className="fs-kpi-label">Active Accounts</div>
              <div className="fs-kpi-value">{summary ? fmtNum(summary.active_accounts) : "—"}</div>
            </div>
            <div className="fs-kpi-card">
              <div className="fs-kpi-label">Synthetic Fraud Rate</div>
              <div className="fs-kpi-value">{summary ? `${summary.fraud_rate_pct}%` : "—"}</div>
            </div>
          </div>

          <div className="fs-grid-2">
            <div className="fs-card">
              <h2>Monthly Transaction Value (CAD)</h2>
              {metrics.monthly?.length ? (
                <Line data={monthlyChartData} options={{ responsive: true }} />
              ) : (
                <p className="fs-subtitle">Load warehouse data to render monthly trends.</p>
              )}
            </div>
            <div className="fs-card">
              <h2>Channel Volume Mix</h2>
              {metrics.channels?.length ? (
                <Doughnut data={channelChartData} options={{ responsive: true }} />
              ) : (
                <p className="fs-subtitle">Load warehouse data to render channel mix.</p>
              )}
            </div>
          </div>
        </section>
      )}

      {tab === "transactions" && (
        <section className="fs-card">
          <h2>Transaction Intelligence &amp; MoM Growth</h2>
          <DataTable rows={metrics.growth} />
        </section>
      )}

      {tab === "regions" && (
        <section>
          <div className="fs-card">
            <h2>Regional Performance</h2>
            <label>
              Filter Region:{" "}
              <select
                className="fs-select"
                value={regionFilter}
                onChange={(e) => setRegionFilter(e.target.value)}
              >
                <option value="ALL">All Provinces</option>
                <option value="ON">Ontario (ON)</option>
                <option value="BC">British Columbia (BC)</option>
                <option value="QC">Quebec (QC)</option>
                <option value="AB">Alberta (AB)</option>
              </select>
            </label>
            <div style={{ maxWidth: 680, marginTop: 16 }}>
              {filteredRegions.length > 0 && <Bar data={regionChartData} options={{ responsive: true }} />}
            </div>
          </div>
          <div className="fs-card">
            <h2>Province Breakdown</h2>
            <DataTable rows={filteredRegions} />
          </div>
        </section>
      )}

      {tab === "quality" && (
        <section>
          <div className="fs-card">
            <h2>Pipeline Runs &amp; Reconciliation</h2>
            <DataTable rows={metrics.quality} />
          </div>
          <div className="fs-card">
            <h2>Quarantined Invalid Records</h2>
            <DataTable rows={metrics.quarantine} emptyText="No quarantined records in recent runs." />
          </div>
        </section>
      )}

      {tab === "etl" && (
        <section>
          <div className="fs-kpis">
            <div className="fs-kpi-card">
              <div className="fs-kpi-label">Latest Transaction Day</div>
              <div className="fs-kpi-value">{freshness?.latest_transaction_day || "—"}</div>
            </div>
            <div className="fs-kpi-card">
              <div className="fs-kpi-label">Hours Since Last Run</div>
              <div className="fs-kpi-value">{freshness?.hours_since_last_run ?? "—"}</div>
            </div>
            <div className="fs-kpi-card">
              <div className="fs-kpi-label">Warehouse Rows</div>
              <div className="fs-kpi-value">{freshness ? fmtNum(freshness.warehouse_transactions) : "—"}</div>
            </div>
          </div>
          <div className="fs-card">
            <h2>Data Lineage</h2>
            <DataTable rows={metrics.lineage} />
          </div>
          <div className="fs-card">
            <h2>Data Profiling History</h2>
            <DataTable rows={metrics.profiles} />
          </div>
        </section>
      )}

      {tab === "fraud" && (
        <section>
          <div className="fs-card">
            <h2>Synthetic Fraud Monitoring</h2>
            <label>
              Channel Filter:{" "}
              <select
                className="fs-select"
                value={channelFilter}
                onChange={(e) => setChannelFilter(e.target.value)}
              >
                <option value="ALL">All Channels</option>
                <option value="WEB">WEB</option>
                <option value="MOBILE">MOBILE</option>
                <option value="BRANCH">BRANCH</option>
              </select>
            </label>
            <div style={{ marginTop: 14 }}>
              <DataTable rows={filteredFraud} />
            </div>
          </div>
          <div className="fs-card">
            <h2>Fraud Alert Investigation Queue (Experimental Synthetic Model)</h2>
            {fraudAlerts.length === 0 ? (
              <p className="fs-subtitle">Load warehouse data to inspect top flagged synthetic transactions.</p>
            ) : (
              <div className="fs-table-wrap">
                <table className="fs-table">
                  <thead>
                    <tr>
                      <th>Tx ID</th>
                      <th>Date</th>
                      <th>Region</th>
                      <th>Channel</th>
                      <th>Amount (CAD)</th>
                      <th>Status</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {fraudAlerts.map((a) => (
                      <tr key={a.transaction_id}>
                        <td>{a.transaction_id}</td>
                        <td>{String(a.day).slice(0, 10)}</td>
                        <td>{a.region}</td>
                        <td>{a.channel}</td>
                        <td>{fmtCurrency(a.amount_cad)}</td>
                        <td>{a.review_status}</td>
                        <td>
                          <button
                            type="button"
                            className="fs-btn fs-btn-secondary"
                            style={{ padding: "4px 8px", marginRight: 6 }}
                            onClick={() => handleReviewAlert(a.transaction_id, "REVIEWED")}
                          >
                            Mark Reviewed
                          </button>
                          <button
                            type="button"
                            className="fs-btn"
                            style={{ padding: "4px 8px" }}
                            onClick={() => handleReviewAlert(a.transaction_id, "ESCALATED")}
                          >
                            Escalate
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>
      )}

      {tab === "customers" && (
        <section>
          <div className="fs-card">
            <h2>RFM Customer Segmentation (ML Evaluation)</h2>
            {mlSummary?.segmentation ? (
              <>
                <p className="fs-subtitle">
                  Customers Scored: {mlSummary.segmentation.customers_scored} · Silhouette Score:{" "}
                  <strong>{mlSummary.segmentation.silhouette_score}</strong>
                </p>
                <DataTable rows={mlSummary.segmentation.cluster_profiles} />
              </>
            ) : (
              <p className="fs-subtitle">Load warehouse data to view segmentation evaluation.</p>
            )}
          </div>
          <div className="fs-card">
            <h2>Customer Cohort Retention</h2>
            <DataTable rows={metrics.cohorts} />
          </div>
        </section>
      )}

      {tab === "forecast" && (
        <section className="fs-card">
          <h2>Financial Forecasting &amp; Baseline Comparison</h2>
          {mlSummary?.forecast?.models ? (
            <>
              <p className="fs-subtitle">
                Holdout Window: {mlSummary.forecast.holdout_days} days · {mlSummary.forecast.limitations}
              </p>
              <DataTable
                rows={Object.entries(mlSummary.forecast.models).map(([model, m]) => ({
                  model,
                  ...m,
                }))}
              />
            </>
          ) : (
            <p className="fs-subtitle">Load warehouse data to view forecasting evaluation.</p>
          )}
        </section>
      )}

      {tab === "ai" && (
        <section className="fs-card">
          <h2>AI Financial Analyst (Read-Only Grounded Retrieval)</h2>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <label style={{ flex: 1, minWidth: 260 }}>
              Question{" "}
              <input
                className="fs-input"
                style={{ width: "100%", marginTop: 4 }}
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask about monthly growth, regional exposure, fraud, or data quality..."
              />
            </label>
            <button type="button" className="fs-btn" style={{ alignSelf: "flex-end" }} onClick={() => handleAsk()}>
              Ask
            </button>
          </div>
          <div className="fs-chips">
            {QUICK_PROMPTS.map((p) => (
              <button
                key={p}
                type="button"
                className="fs-chip"
                onClick={() => {
                  setQuestion(p);
                  handleAsk(p);
                }}
              >
                {p}
              </button>
            ))}
          </div>
          {aiResult && (
            <div>
              <div className="fs-answer-box">
                <strong>Answer:</strong> {aiResult.answer}
                {aiResult.source && (
                  <div className="fs-subtitle">
                    Source: <code>{aiResult.source}</code> · Synthetic: {String(aiResult.synthetic)}
                  </div>
                )}
              </div>
              {aiResult.rows && <DataTable rows={aiResult.rows} />}
            </div>
          )}
        </section>
      )}

      {tab === "reports" && (
        <section className="fs-card">
          <h2>Excel &amp; BI Reporting Exports</h2>
          <p className="fs-subtitle">
            Generate and download multi-sheet Excel workbooks with live formulas, reconciliation checks, and charts.
          </p>
          <button type="button" className="fs-btn" onClick={handleGenerateReports} disabled={loading}>
            Generate Fresh Workbooks
          </button>
          <ul style={{ marginTop: 16, paddingLeft: 20 }}>
            {reports.map((r) => (
              <li key={r} style={{ marginBottom: 8 }}>
                <code>{r}</code>{" "}
                <button
                  type="button"
                  className="fs-btn fs-btn-secondary"
                  style={{ marginLeft: 10, padding: "4px 10px" }}
                  onClick={() => handleDownloadReport(r)}
                >
                  Download
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}
