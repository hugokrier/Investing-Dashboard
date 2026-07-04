// Mirrors backend/schemas.py

export interface AccountOut {
  id: number;
  broker: string;
  account_name: string;
  last_synced_at: string | null;
  sync_status: string;
  sync_error: string | null;
  broker_account_id: string | null;
}

export interface PositionOut {
  id: number;
  account_id: number;
  broker: string;
  ticker: string;
  name: string | null;
  isin: string | null;
  shares: number;
  avg_cost: number;
  current_price: number | null;
  market_value: number | null;
  unrealised_pnl: number | null;
  currency: string;
  acquired_at: string | null;
  last_synced_at: string | null;
}

export interface PortfolioSummary {
  total_market_value: number;
  total_unrealised_pnl: number;
  position_count: number;
  accounts: AccountOut[];
  positions: PositionOut[];
}

export interface ScoreBreakdownRow {
  criterion: string;
  max: number;
  earned: number;
  pct: number;
  detail: string;
}

export interface Fundamentals {
  ticker: string;
  name?: string;
  sector?: string;
  industry?: string;
  country?: string;
  description?: string;
  price?: number | null;
  market_cap?: number | null;
  currency?: string;
  pe_ttm?: number | null;
  pe_fwd?: number | null;
  pb?: number | null;
  ps?: number | null;
  peg?: number | null;
  ev_ebitda?: number | null;
  gross_margin?: number | null;
  operating_margin?: number | null;
  net_margin?: number | null;
  roe?: number | null;
  roa?: number | null;
  eps_ttm?: number | null;
  eps_fwd?: number | null;
  book_value_ps?: number | null;
  total_debt?: number | null;
  total_cash?: number | null;
  current_ratio?: number | null;
  debt_to_equity?: number | null;
  fcf?: number | null;
  fcf_yield?: number | null;
  earnings_growth?: number | null;
  revenue_growth?: number | null;
  eps_cagr_5y?: number | null;
  eps_history?: { year: number; eps: number }[];
  dividend_yield?: number | null;
  payout_ratio?: number | null;
  fifty_two_low?: number | null;
  fifty_two_high?: number | null;
  pct_off_high?: number | null;
  error?: string;
}

export interface ScoreOut {
  ticker: string;
  name?: string | null;
  total?: number | null;
  grade?: string | null;
  verdict?: string | null;
  breakdown?: ScoreBreakdownRow[] | null;
  flags?: string[] | null;
  fundamentals?: Fundamentals | null;
  error?: string | null;
}
