import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getPortfolio, scorePortfolio } from "../api/client";
import type { PortfolioSummary, ScoreOut } from "../types";
import VerdictStamp from "../components/VerdictStamp";

function fmtMoney(v: number | null | undefined, currency = "EUR") {
  if (v === null || v === undefined) return "—";
  return v.toLocaleString(undefined, { style: "currency", currency, maximumFractionDigits: 2 });
}

function fmtPct(v: number | null | undefined) {
  if (v === null || v === undefined) return "—";
  return `${v >= 0 ? "+" : ""}${v.toFixed(1)}%`;
}

export default function Dashboard() {
  const [portfolio, setPortfolio] = useState<PortfolioSummary | null>(null);
  const [scores, setScores] = useState<Record<string, ScoreOut>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const p = await getPortfolio();
        if (cancelled) return;
        setPortfolio(p);
        if (p.positions.length > 0) {
          const s = await scorePortfolio();
          if (cancelled) return;
          const byTicker: Record<string, ScoreOut> = {};
          for (const row of s) byTicker[row.ticker] = row;
          setScores(byTicker);
        }
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e));
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  const rows = useMemo(() => {
    if (!portfolio) return [];
    return [...portfolio.positions].sort((a, b) => a.ticker.localeCompare(b.ticker));
  }, [portfolio]);

  if (loading) {
    return (
      <div className="page">
        <p className="muted">Reconciling holdings…</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="page">
        <div className="notice notice--fail">
          <strong>Couldn't load the portfolio.</strong>
          <p>{error}</p>
        </div>
      </div>
    );
  }

  if (!portfolio || portfolio.positions.length === 0) {
    return (
      <div className="page">
        <div className="notice">
          <strong>No holdings on record yet.</strong>
          <p>
            Connect a brokerage account via <code>POST /api/accounts</code> and sync it, or look up
            any ticker above to preview the scoring engine on a single stock.
          </p>
        </div>
      </div>
    );
  }

  const avgScore =
    Object.values(scores).filter((s) => s.total != null).reduce((sum, s) => sum + (s.total ?? 0), 0) /
    (Object.values(scores).filter((s) => s.total != null).length || 1);

  return (
    <div className="page">
      <section className="stat-strip">
        <div className="stat-tile">
          <span className="stat-tile__label">Market value</span>
          <span className="stat-tile__value">{fmtMoney(portfolio.total_market_value)}</span>
        </div>
        <div className="stat-tile">
          <span className="stat-tile__label">Unrealised P&amp;L</span>
          <span className={`stat-tile__value ${portfolio.total_unrealised_pnl >= 0 ? "pos" : "neg"}`}>
            {fmtMoney(portfolio.total_unrealised_pnl)}
          </span>
        </div>
        <div className="stat-tile">
          <span className="stat-tile__label">Holdings</span>
          <span className="stat-tile__value">{portfolio.position_count}</span>
        </div>
        <div className="stat-tile">
          <span className="stat-tile__label">Avg. score</span>
          <span className="stat-tile__value">{avgScore ? avgScore.toFixed(0) : "—"}</span>
        </div>
      </section>

      <table className="ledger-table">
        <thead>
          <tr>
            <th>Ticker</th>
            <th>Broker</th>
            <th className="num">Shares</th>
            <th className="num">Avg cost</th>
            <th className="num">Price</th>
            <th className="num">Market value</th>
            <th className="num">P&amp;L</th>
            <th className="num">Score</th>
            <th>Verdict</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((p) => {
            const score = scores[p.ticker.toUpperCase()];
            const pnlPct = p.avg_cost ? ((p.unrealised_pnl ?? 0) / (p.avg_cost * p.shares)) * 100 : null;
            return (
              <tr key={p.id} onClick={() => navigate(`/stock/${p.ticker}`)} className="clickable">
                <td>
                  <div className="ticker-cell">
                    <span className="ticker-cell__symbol">{p.ticker}</span>
                    <span className="ticker-cell__name">{p.name ?? score?.name ?? ""}</span>
                  </div>
                </td>
                <td>{p.broker}</td>
                <td className="num mono">{p.shares}</td>
                <td className="num mono">{fmtMoney(p.avg_cost, p.currency)}</td>
                <td className="num mono">{fmtMoney(p.current_price, p.currency)}</td>
                <td className="num mono">{fmtMoney(p.market_value, p.currency)}</td>
                <td className={`num mono ${(p.unrealised_pnl ?? 0) >= 0 ? "pos" : "neg"}`}>
                  {fmtMoney(p.unrealised_pnl, p.currency)}
                  <span className="muted"> ({fmtPct(pnlPct)})</span>
                </td>
                <td className="num mono">{score?.total != null ? `${score.total.toFixed(0)} ${score.grade ?? ""}` : "—"}</td>
                <td>
                  <VerdictStamp verdict={score?.verdict} size="sm" />
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
