import type { PortfolioSummary, ScoreOut } from "../types";

const BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export function getPortfolio(): Promise<PortfolioSummary> {
  return request<PortfolioSummary>("/portfolio");
}

export function getScore(ticker: string, refresh = false): Promise<ScoreOut> {
  const qs = refresh ? "?refresh=true" : "";
  return request<ScoreOut>(`/scores/${encodeURIComponent(ticker)}${qs}`, { method: "GET" });
}

export function scorePortfolio(): Promise<ScoreOut[]> {
  return request<ScoreOut[]>("/scores/portfolio", { method: "POST" });
}
