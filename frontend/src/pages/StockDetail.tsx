import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { getScore } from "../api/client";
import type { Fundamentals, ScoreOut } from "../types";
import VerdictStamp from "../components/VerdictStamp";

function fmt(v: number | null | undefined, suffix = "", digits = 2) {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return `${v.toFixed(digits)}${suffix}`;
}

function grahamNumber(eps: number | null | undefined, bvps: number | null | undefined) {
  if (!eps || !bvps || eps <= 0 || bvps <= 0) return null;
  return Math.sqrt(22.5 * eps * bvps);
}

export default function StockDetail() {
  const { ticker = "" } = useParams();
  const [data, setData] = useState<ScoreOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(
    async (refresh = false) => {
      refresh ? setRefreshing(true) : setLoading(true);
      setError(null);
      try {
        const s = await getScore(ticker, refresh);
        setData(s);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [ticker]
  );

  useEffect(() => {
    load(false);
  }, [load]);

  if (loading) {
    return (
      <div className="page">
        <p className="muted">Pulling fundamentals for {ticker}…</p>
      </div>
    );
  }

  if (error || !data || data.error) {
    return (
      <div className="page">
        <div className="notice notice--fail">
          <strong>Couldn't score {ticker}.</strong>
          <p>{error ?? data?.error}</p>
        </div>
      </div>
    );
  }

  const f: Fundamentals = data.fundamentals ?? ({} as Fundamentals);
  const gn = grahamNumber(f.eps_ttm, f.book_value_ps);
  const gvr = gn && f.price ? f.price / gn : null;
  const rangeLow = f.fifty_two_low ?? null;
  const rangeHigh = f.fifty_two_high ?? null;
  const rangePos =
    rangeLow != null && rangeHigh != null && f.price != null && rangeHigh > rangeLow
      ? ((f.price - rangeLow) / (rangeHigh - rangeLow)) * 100
      : null;

  return (
    <div className="page">
      <div className="stock-header">
        <div>
          <div className="stock-header__eyebrow">
            {f.sector || "—"} {f.industry ? `· ${f.industry}` : ""}
          </div>
          <h1 className="stock-header__title">
            {f.name ?? data.name ?? ticker} <span className="mono">{ticker}</span>
          </h1>
          <div className="stock-header__price">
            {fmt(f.price)} <span className="muted">{f.currency}</span>
          </div>
          {rangePos != null && (
            <div className="range-bar" title={`52w range ${fmt(rangeLow)} – ${fmt(rangeHigh)}`}>
              <div className="range-bar__track">
                <div className="range-bar__marker" style={{ left: `${rangePos}%` }} />
              </div>
              <div className="range-bar__labels">
                <span>{fmt(rangeLow)}</span>
                <span>{fmt(rangeHigh)}</span>
              </div>
            </div>
          )}
        </div>
        <div className="stock-header__verdict">
          <VerdictStamp verdict={data.verdict} size="lg" />
          <div className="stock-header__score">
            {data.total != null ? `${data.total.toFixed(0)} / 100` : "—"}
            <span className="muted"> {data.grade}</span>
          </div>
          <button className="btn" onClick={() => load(true)} disabled={refreshing}>
            {refreshing ? "Refreshing…" : "Refresh data"}
          </button>
        </div>
      </div>

      {data.flags && data.flags.length > 0 && (
        <div className="notice notice--watch">
          <strong>Flags</strong>
          <ul>
            {data.flags.map((flag) => (
              <li key={flag}>{flag}</li>
            ))}
          </ul>
        </div>
      )}

      <section>
        <h2 className="section-title">Key metrics</h2>
        <div className="metric-grid">
          <Metric label="Graham Number (TTM approx.)" value={gn ? fmt(gn, "", 2) : "—"} note="√(22.5 × TTM EPS × BVPS) — spec calls for 5Y avg EPS" />
          <Metric label="Price / Graham Number" value={gvr ? fmt(gvr, "x") : "—"} note="≤ 1.0 ideal, ≤ 1.5 acceptable" />
          <Metric label="P/E (TTM)" value={fmt(f.pe_ttm, "x")} />
          <Metric label="P/B" value={fmt(f.pb, "x")} note="≤ 1.5 Graham threshold" />
          <Metric label="ROE" value={fmt(f.roe, "%")} note="≥ 15% Buffett quality" />
          <Metric label="Net margin" value={fmt(f.net_margin, "%")} />
          <Metric label="Dividend yield" value={fmt(f.dividend_yield, "%")} />
          <Metric label="FCF yield" value={fmt(f.fcf_yield, "%")} />
          <Metric label="Current ratio" value={fmt(f.current_ratio, "x")} note="≥ 2.0 Graham solvency" />
          <Metric label="Debt / equity" value={fmt(f.debt_to_equity, "x")} />
          <Metric label="EPS (TTM)" value={fmt(f.eps_ttm)} />
          <Metric label="Book value / share" value={fmt(f.book_value_ps)} />
        </div>
      </section>

      {data.breakdown && data.breakdown.length > 0 && (
        <section>
          <h2 className="section-title">Score breakdown</h2>
          <table className="ledger-table ledger-table--breakdown">
            <thead>
              <tr>
                <th>Criterion</th>
                <th>Detail</th>
                <th className="num">Earned</th>
              </tr>
            </thead>
            <tbody>
              {data.breakdown.map((row) => (
                <tr key={row.criterion}>
                  <td>{row.criterion}</td>
                  <td className="muted">{row.detail}</td>
                  <td className="num">
                    <div className="score-bar">
                      <div className="score-bar__track">
                        <div className="score-bar__fill" style={{ width: `${row.pct}%` }} />
                      </div>
                      <span className="mono">
                        {row.earned}/{row.max}
                      </span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      {f.eps_history && f.eps_history.length > 0 && (
        <section>
          <h2 className="section-title">EPS history</h2>
          <div className="chart-box">
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={[...f.eps_history].sort((a, b) => a.year - b.year)}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis dataKey="year" stroke="var(--text)" />
                <YAxis stroke="var(--text)" />
                <Tooltip
                  contentStyle={{ background: "var(--bg)", border: "1px solid var(--border)" }}
                  labelStyle={{ color: "var(--text-h)" }}
                />
                <Bar dataKey="eps" fill="var(--accent)" radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}
    </div>
  );
}

function Metric({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="metric-tile">
      <span className="metric-tile__label">{label}</span>
      <span className="metric-tile__value mono">{value}</span>
      {note && <span className="metric-tile__note">{note}</span>}
    </div>
  );
}
