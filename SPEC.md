# Value Investor — Product Requirements Document

**Version:** 0.2  
**Author:** Hugo Krier  
**Status:** In review  
**Last updated:** 2026-06-29

### Changelog
| Version | Changes |
|---------|---------|
| 0.2 | Multi-user/platform architecture; multiple data sources; dashboard redesigned around template's Graham P0 metrics; MarketWatch email cross-reference; exit criteria fully developed |
| 0.1 | Initial draft |

---

## 1. Problem Statement

Hugo holds positions across two brokerages (Fidelity, DeGiro) with no unified view of how each holding measures up against disciplined value-investing criteria. Evaluating new opportunities requires manually pulling data from multiple sources and an Excel template. There is no system for tracking conviction, cross-referencing analyst signals, or being alerted when valuations become attractive or exit conditions are triggered.

---

## 2. Vision

A locally-hosted investment intelligence dashboard — built to scale to multiple users and brokers — that:

- Unifies any number of brokerage accounts in one place
- Scores every holding and candidate stock against a Graham / Buffett framework derived from the user's own Excel template
- Surfaces P0 Graham metrics prominently: Graham Number, Graham Value Ratio, E/P, P/B, multi-year EPS average, ROIC, Dividend Yield
- Issues explicit action verdicts per holding: **Monitor / Hold / Do Nothing / Sell**
- Cross-references holdings against MarketWatch email alerts for external signal validation
- Supports the full research workflow: discover → analyse → compare → thesis → monitor → exit

---

## 3. Users & Multi-Platform Design

### 3.1 v1 (current)
Single user: Hugo Krier. No auth. Runs on localhost.

### 3.2 Architecture for scalability (built-in from day 1)
The data model, API, and brokerage integration layer are designed to support multiple users and platforms from the start — even though v1 only has one user. This avoids a painful rewrite later.

**Design decisions that enable this:**

**User model:** Every record in the DB has a `user_id` foreign key. In v1, `user_id = 1` everywhere. Adding a second user is a config change, not a schema change.

**Broker adapter pattern:** Each brokerage (Fidelity, DeGiro, IBKR, etc.) is a separate adapter class implementing a common `BrokerAdapter` interface with `connect()`, `get_positions()`, `get_history()` methods. Adding a new broker = writing one new adapter file, registering it in the config.

**Multi-account per broker:** A user can have multiple accounts at the same broker (e.g. two Fidelity accounts). Each account is a separate `Account` record; positions belong to an account.

**Auth-ready API:** FastAPI backend uses dependency injection for auth. In v1, the auth dependency always returns user 1. In v2, swap it for JWT / OAuth — zero other code changes.

**Configuration:** All per-user settings (credentials, thresholds, universes) are stored in the DB per user, not in a single `.env` file. The `.env` file holds only the app secret key and DB path.

### 3.3 Broker roadmap
| Broker | v1 | v2 | Notes |
|--------|----|----|-------|
| DeGiro | ✅ | ✅ | Unofficial API |
| Fidelity | ✅ | ✅ | Selenium + CSV fallback |
| Interactive Brokers | — | ✅ | Official API (ibkr_web_api) |
| Trading 212 | — | ✅ | Unofficial API |
| Revolut | — | ✅ | CSV export only |
| Schwab | — | ✅ | Official API |

---

## 4. Architecture

**Pattern:** Local web app (single command launch)

```
python app.py   →   http://localhost:8000 opens in browser
```

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Backend | Python 3.11 + FastAPI | REST API, data pipeline, scheduler |
| Frontend | React 18 + TypeScript | Single-page app |
| Database | SQLite (via SQLAlchemy) | All persistence |
| Scheduler | APScheduler | Sync jobs, screener, alert checks |
| Notifications | plyer (macOS) + email | Push alerts |
| Charting | Recharts (frontend) | Price and metric charts |

---

## 5. Data Sources

### 5.1 Broker Integrations

#### DeGiro
- **Method:** `degiro-connector` (unofficial Python library)
- **Data:** Positions, avg cost, current price, market value, P&L, ISIN
- **Sync:** Daily 08:00 + on-demand. Credentials per user in DB (encrypted at rest).
- **Error handling:** 2FA failure → UI retry button; partial sync → show what succeeded

#### Fidelity
- **Primary:** Selenium browser automation (Chrome)
- **Fallback:** CSV drag-and-drop upload (always visible in UI — Fidelity DOM changes frequently)
- **2FA:** Browser stays open; UI shows "Complete login in browser…" spinner
- **Data:** Same position schema as DeGiro

### 5.2 Market Data — Tiered Source Strategy

Yahoo Finance alone is fragile (unofficial, rate-limited, breaks occasionally). Data is fetched from a priority waterfall — fall through to the next source on failure.

| Priority | Source | What it covers | Cost |
|----------|--------|---------------|------|
| 1 | **Yahoo Finance** (yfinance) | Primary: all tickers, all metrics | Free |
| 2 | **Financial Modeling Prep** | Fallback fundamentals, historical EPS series, income statements | Free tier: 250 req/day |
| 3 | **Alpha Vantage** | Fallback pricing + EPS if FMP fails | Free tier: 25 req/day |
| 4 | **Damodaran (NYU)** | Industry averages (P/E, ROE, growth by sector) — updated annually | Free, static file |
| 5 | **Cached DB** | Last known values if all live sources fail | Local |

**Damodaran integration (P0):** Hugo's Excel template already uses Damodaran's industry average tables. The app downloads the annual data files from pages.stern.nyu.edu and stores them in SQLite. Every stock detail page shows how the stock's metrics compare to its industry average — not just absolute thresholds.

**Multi-year EPS (P0):** The template tracks EPS across individual years (2017, 2020, 2021, avg 2017–2023). The app fetches and stores up to 10 years of annual EPS per ticker, enabling:
- Average EPS over configurable year range
- EPS consistency check (positive every year?)
- Graham Number calculated using avg EPS, not just TTM EPS

**Cache policy:** Fundamentals cached 24h. Price cached 15min. Damodaran industry tables refreshed weekly.

### 5.3 MarketWatch Email Integration

Hugo receives MarketWatch alert emails to his Hotmail account. The app connects to read these and cross-references them against portfolio holdings and watchlist.

**Method:** Microsoft Graph API (OAuth 2.0) — the standard, sanctioned way to read Outlook/Hotmail email. No screen-scraping.

**Setup flow:**
1. User goes to Settings → Email Integration
2. Clicks "Connect Hotmail"
3. OAuth flow in browser → user grants read-only mail access
4. Token stored in DB (encrypted). Refresh token handles expiry automatically.

**What the app extracts from MarketWatch emails:**
- Stock ticker mentioned (regex + ticker lookup)
- Signal type: earnings alert, price target change, analyst upgrade/downgrade, news alert
- Sentiment: positive / negative / neutral (keyword classification)
- Publication date

**Cross-reference logic:**
- If a held stock or watchlist stock is mentioned in a MarketWatch email → flag it on the dashboard with an envelope badge
- Stock Detail page shows a "MarketWatch Signals" panel: last 5 emails mentioning this ticker, with date, subject line, and extracted sentiment
- Alert rule option: "Notify me when MarketWatch mentions a stock in my watchlist"

**Privacy:** Email is read-only. No emails are stored in full — only the extracted ticker, signal type, sentiment, and subject line.

**Open question:** MarketWatch email format varies. Needs a parsing pass against a sample of real emails to confirm extraction accuracy before relying on it.

---

## 6. Core Features

### 6.1 Portfolio Dashboard

Unified view of all positions across all connected accounts.

**Header summary bar:**
- Total portfolio value (converted to user's base currency)
- Day P&L ($ and %)
- Total unrealised gain ($ and %)
- Average Graham score across holdings
- Count of holdings by action verdict (Sell / Monitor / Hold / Do Nothing)
- Last sync time per broker (with stale warning > 24h)

**Holdings table — columns (informed by user's Excel template):**

| Column | Description |
|--------|-------------|
| Ticker / Name | With source badge (Fidelity / DeGiro) |
| Sector | From Damodaran classification |
| Shares | Quantity held |
| Avg Cost | Acquisition price per share |
| Current Price | Live (15-min cached) |
| Market Value | In local currency |
| P&L % | Total gain/loss since acquisition |
| Graham Number | √(22.5 × EPS_avg × BVPS) — P0 |
| Graham Value Ratio | Current Price / Graham Number |
| E/P Ratio | Earnings yield (inverse P/E) — P0 |
| P/B | Price-to-book — P0 |
| ROIC | Return on invested capital — P0 |
| Dividend Yield | — P0 |
| Avg EPS (5Y) | Average EPS over last 5 years — P0 |
| Graham Score | 0–100 composite |
| **Action Verdict** | **Monitor / Hold / Do Nothing / Sell** |
| MarketWatch | Envelope badge if recent signal exists |

**Table controls:** Sort by any column, filter by sector / verdict / broker / grade, search by ticker or name.

**Verdict colour coding:** Sell = red, Monitor = orange, Hold = green, Do Nothing = grey.

---

### 6.2 Stock Detail Page

Accessed by clicking any ticker from any screen.

#### A. Header
Ticker, name, exchange, price with 1-day change, 52-week range bar, market cap, sector / industry

#### B. Action Verdict (most prominent element on the page)
Large pill showing the current verdict: **SELL / MONITOR / HOLD / DO NOTHING**  
Below it: the 4 exit criteria that drove this verdict, each with a pass/fail indicator (see Section 7)

#### C. Graham P0 Metrics (grid, always visible above the fold)
| Metric | Value | vs Industry Avg | vs Graham Threshold |
|--------|-------|----------------|---------------------|
| Graham Number | $XX.XX | — | Price / GN = X.Xx |
| E/P Ratio | X.X% | Industry: X.X% | ≥ 2× AAA bond yield |
| P/B | X.Xx | Industry: X.Xx | ≤ 1.5 |
| ROIC | X.X% | Industry: X.X% | ≥ 12% |
| Dividend Yield | X.X% | Industry: X.X% | ≥ 2/3 AAA bond yield |
| Avg EPS (5Y) | $X.XX | — | Positive all years? ✓/✗ |
| Current Ratio | X.Xx | — | ≥ 2.0 |

#### D. Full Graham Score Breakdown
All 12 criteria as a table: criterion, threshold, actual value, points earned, pass/fail.

#### E. Multi-Year EPS History
Bar chart: annual EPS for last 7–10 years. Red bars for negative years. Shows the average line.

#### F. Graham vs Buffett Analysis
Two columns:
- **Graham:** Net-Net check, Defensive Investor checklist (7 items), Graham Number margin of safety
- **Buffett:** ROE consistency, margin trend, owner earnings, FCF trajectory

#### G. Intrinsic Value Estimate (DCF)
Simple DCF: avg FCF × (1 + growth_rate)^10, discounted at 10%. Shows intrinsic value, current price, margin of safety %.

#### H. Damodaran Industry Comparison
Table showing this stock vs its industry median for: P/E, P/B, ROE, net margin, D/E, revenue growth, EPS growth. Green if better than industry, red if worse.

#### I. MarketWatch Signals
Last 5 email mentions with date, subject, extracted sentiment. "No signals" if none.

#### J. Investment Thesis
Markdown text area. Persisted in SQLite. Shows last-edited date. One click to edit.

#### K. Price Chart
5Y price chart. Overlays: 52-week high/low, acquisition price line (if held), date added to watchlist.

#### L. Action buttons
Add to Watchlist / Set Alert / Compare / Edit Thesis

---

### 6.3 Exit Criteria & Action Verdicts

**This is the most important section of the spec.** Exit criteria determines when to sell, monitor, or hold. Derived from the user's Excel template which already has 4 buy/sell criteria and outputs: Monitor / Hold / Do Nothing / Sell.

#### 7 Exit Criteria

Each criterion is evaluated and contributes to the Action Verdict.

**Criterion 1 — Graham Value Ratio (price relative to Graham Number)**
- Graham Number = √(22.5 × Avg EPS × Book Value Per Share)
- Graham Value Ratio = Current Price / Graham Number
- Exit signal: Ratio > 1.5 (price is 50% above Graham's intrinsic value)
- Green zone: ≤ 1.0 (below Graham Number — strong buy)
- Yellow zone: 1.0–1.5 (fairly valued)
- Red zone: > 1.5 → contributes to Sell verdict

**Criterion 2 — Earnings Yield vs Bond Yield (E/P)**
- E/P = EPS (avg 5Y) / Current Price
- Compare to current AAA corporate bond yield
- Graham's rule: stock E/P should be ≥ 2× the bond yield to compensate for equity risk
- Exit signal: E/P < 1× bond yield (stocks no longer offer adequate yield premium)
- Data source: bond yield fetched from FRED API (free, official Federal Reserve data)

**Criterion 3 — Dividend Yield vs Bond Yield**
- Graham's rule: dividend yield should be ≥ 2/3 of AAA bond yield
- Exit signal: Dividend yield < 1/3 of AAA bond yield (dividends no longer meaningful relative to risk-free rate)
- Note: only applies to dividend-paying stocks; non-dividend stocks skip this criterion

**Criterion 4 — P/B Deterioration**
- Entry condition: P/B was ≤ 1.5 at time of purchase
- Exit signal: P/B now > 2.5 (asset backing has eroded or price has run ahead)
- This is a relative criterion — it compares current P/B to the P/B at time of acquisition (stored in DB at purchase)

**Criterion 5 — Earnings Deterioration**
- Check: Has EPS declined for 2 consecutive years relative to the 5Y average at time of purchase?
- Exit signal: Current-year EPS < (acquisition-time 5Y avg EPS × 0.75) — i.e. earnings have degraded meaningfully
- This catches "value traps" where the thesis was built on earnings that have since collapsed

**Criterion 6 — ROIC vs Cost of Capital**
- ROIC < WACC for 2 consecutive years = company is destroying value
- WACC estimated: 10% default (configurable in Settings)
- Exit signal: ROIC < WACC for 2 years

**Criterion 7 — User-defined price target**
- Optional: user can set a price target per holding at time of purchase
- Exit signal: Price ≥ target price (take-profit trigger)
- Also: Stop-loss option — Price ≤ stop-loss price

#### Action Verdict Logic

| Criteria met | Verdict |
|-------------|---------|
| 3+ exit criteria triggered | **SELL** |
| 2 exit criteria triggered | **MONITOR** (re-evaluate within 30 days) |
| 1 exit criteria triggered | **HOLD** (watch but no action needed yet) |
| 0 exit criteria triggered | **DO NOTHING** |

The verdict is always shown with the specific criteria that are triggering it, so the user understands *why* the system is flagging a stock — not just *that* it is.

**Verdict history:** Each time the verdict changes (e.g. from Hold to Monitor), the event is logged with a timestamp. The Stock Detail page shows a verdict timeline.

**Override:** User can manually override any verdict with a note (e.g. "Ignoring sell signal — thesis intact based on new product launch"). Override logged with date and reason.

---

### 6.4 Screener

Scans a broad universe for new value opportunities not in the portfolio.

**Universes:** S&P 500, Nasdaq 100, Eurostoxx 50, FTSE 100, AEX 25, ETFs (custom scoring model — see below), any ticker typed in.

**Filters:** Min Graham Score, Max Graham Value Ratio, Min ROIC, Min E/P, Sector, Min Market Cap, Dividend only toggle, Exclude owned.

**Industry-aware screening:** Uses Damodaran data to show whether a stock is cheap relative to its *industry peers* — not just in absolute terms. A P/E of 20 is cheap for software, expensive for utilities.

**Output columns:** Same as portfolio table (Graham Number, Ratio, E/P, P/B, ROIC, Score, Verdict). Verdict for unowned stocks uses *entry* criteria (not exit).

**ETF scoring model (separate from stocks):**
ETFs lack EPS, P/B, ROE. Separate scoring for ETFs:
- Expense ratio (lower = better, max 0.5%)
- Dividend yield vs benchmark
- Price / NAV (for closed-end funds)
- 5Y total return vs benchmark
- Sector concentration risk

**Run behaviour:** Async job with progress bar. Results cached 24h. Last-run timestamp shown.

**Industry Recommendations panel:**
- Damodaran industry averages show which sectors currently have the best aggregate value metrics
- "Sectors trading below historical median P/E": ranked list with avg P/E, avg ROE, avg Graham score
- Clicking a sector → filtered screener view

---

### 6.5 Watchlist

Curated list of stocks under consideration.

**Columns:** Same as portfolio table minus P&L. Adds: % off 52-week high, date added, thesis snippet, active alerts, MarketWatch badge.

**Watchlist entry criteria:** User-defined at time of adding (e.g. "Buy if Graham Value Ratio drops below 0.9"). Stored as a note. Future v2: make these machine-executable.

**Score trend:** Score tracked over time per watchlist ticker. Trend arrow vs 30 days ago.

---

### 6.6 Alerts

Rule-based notifications. Two categories:

**Price / Metric Alerts:**
- Price drops to $X
- Graham Value Ratio drops below X (stock becomes attractive)
- Graham Score rises above X
- % off 52-week high exceeds X%
- Dividend yield rises above X%

**Exit Alerts (driven by Section 6.3):**
- Any held stock's verdict changes (e.g. Hold → Monitor, Monitor → Sell)
- Specific exit criterion newly triggered on a holding
- EPS deterioration detected (year-over-year decline)

**MarketWatch Alerts:**
- Any MarketWatch email mentions a watchlist or portfolio ticker
- Analyst upgrade/downgrade on a held stock

**Delivery:** macOS notification (immediate) + optional daily email digest.

**Alert history:** Last 90 events, with type, stock, trigger value, timestamp.

---

### 6.7 Compare View

Side-by-side comparison of 2–4 stocks.

**Layout:** Metrics as rows, stocks as columns. Highlights best value per row in green, worst in red.

**Sections:** Graham P0 metrics, full scoring breakdown, exit criteria status, thesis excerpts.

---

### 6.8 Settings

**Accounts tab:** Add / remove broker connections. Per-account sync schedule.

**Data Sources tab:** API key fields for FMP and Alpha Vantage. Source priority order (drag to reorder waterfall). Manual "Refresh Damodaran tables" button.

**Email Integration tab:** Connect / disconnect Hotmail. Toggle for MarketWatch signal extraction. Test connection button.

**Scoring tab:** All 12 criteria thresholds configurable. "Graham defaults" / "Buffett defaults" presets. Bond yield source (auto-fetch from FRED or manual override).

**Exit Criteria tab:** All 7 exit criteria configurable. Per-criterion enable/disable toggle. WACC override. Verdict threshold (currently: 3 criteria = Sell — adjustable).

**Users tab (v2):** User management, invite, roles.

---

## 7. Graham Scoring Framework

### 7.1 P0 Metrics (from user's template — always shown)

These are the metrics Hugo's template already uses and that must be surfaced prominently everywhere. They are derived from Graham's *The Intelligent Investor* and *Security Analysis*.

| Metric | Formula | Graham Threshold | Notes |
|--------|---------|-----------------|-------|
| Graham Number | √(22.5 × Avg EPS × BVPS) | Price ≤ Graham Number | Uses 5Y avg EPS, not TTM |
| Graham Value Ratio | Price / Graham Number | ≤ 1.0 ideal, ≤ 1.5 acceptable | Core exit trigger |
| E/P Ratio | Avg EPS / Price | ≥ 2× AAA bond yield | Earnings yield |
| P/B | Price / Book Value | ≤ 1.5 | Asset backing |
| ROIC | NOPAT / Invested Capital | ≥ 12% | Capital efficiency |
| Dividend Yield | Annual Div / Price | ≥ 2/3 AAA bond yield | Income screen |
| Avg EPS (5Y) | Mean of last 5 annual EPS | Positive all years | Stability check |
| Current Ratio | Current Assets / Current Liabilities | ≥ 2.0 | Liquidity |

### 7.2 Full Scoring Criteria (100 points)

| # | Criterion | Points | Threshold |
|---|-----------|--------|-----------|
| 1 | Graham Value Ratio | 15 | ≤ 1.0 full points; ≤ 1.5 partial |
| 2 | E/P vs bond yield | 12 | ≥ 2× AAA yield |
| 3 | P/B ratio | 10 | ≤ 1.5 |
| 4 | P/E × P/B | 5 | ≤ 22.5 |
| 5 | Current ratio | 8 | ≥ 2.0 |
| 6 | Debt / Equity | 8 | ≤ 0.5 |
| 7 | ROIC | 12 | ≥ 12% |
| 8 | Net margin | 8 | ≥ 10% |
| 9 | FCF yield | 8 | ≥ 4% |
| 10 | EPS CAGR 5Y | 8 | ≥ 5%, positive all years |
| 11 | Dividend Yield | 4 | ≥ 2/3 AAA bond yield |
| 12 | Revenue growth | 2 | ≥ 3% |

*Note: P/E (TTM) removed as standalone criterion — E/P vs bond yield is more rigorous and already covers this.*

### 7.3 Grades

| Score | Grade | Verdict implication |
|-------|-------|-------------------|
| 85–100 | A+ | Strong buy candidate |
| 75–84 | A | Good value |
| 65–74 | B | Fair value |
| 50–64 | C | Stretched |
| 35–49 | D | Poor value |
| 0–34 | F | Avoid |

---

## 8. Data Model (key tables)

```
users               (id, name, email, base_currency, settings_json)
accounts            (id, user_id, broker, account_name, credentials_encrypted)
positions           (id, account_id, ticker, shares, avg_cost, currency, acquired_at)
position_snapshots  (id, position_id, date, price, market_value, pnl)
watchlist           (id, user_id, ticker, added_at, entry_criteria_note)
fundamentals_cache  (ticker, source, fetched_at, data_json)        -- 24h TTL
eps_history         (ticker, year, eps)                            -- multi-year EPS
scores              (id, ticker, user_id, scored_at, total, breakdown_json, verdict)
exit_signals        (id, position_id, criterion_id, triggered_at, value_at_trigger)
verdict_history     (id, position_id, verdict, changed_at, override_note)
alerts              (id, user_id, ticker, rule_json, last_triggered)
alert_events        (id, alert_id, triggered_at, value)
theses              (id, user_id, ticker, content_md, updated_at)
marketwatch_signals (id, user_id, ticker, received_at, subject, sentiment, signal_type)
damodaran_industry  (industry, year, metric, value)
```

---

## 9. Navigation & Screens

```
App
├── Dashboard              (unified portfolio — all brokers)
│   └── [ticker]           → Stock Detail
├── Screener               (new ideas, industry recommendations)
│   └── [ticker]           → Stock Detail
├── Watchlist
│   └── [ticker]           → Stock Detail
├── Compare                (side-by-side, 2–4 stocks)
├── Alerts                 (rules + event history)
└── Settings
    ├── Accounts
    ├── Data Sources
    ├── Email Integration
    ├── Scoring
    └── Exit Criteria
```

Global: search bar (any screen) → opens Stock Detail for any ticker

---

## 10. Non-Functional Requirements

- **Performance:** Dashboard loads < 3s from cache. Fresh sync for 30 holdings < 90s.
- **Reliability:** Any single data source failure degrades gracefully — shows last cached data with a staleness warning. Never crashes.
- **Privacy:** Credentials encrypted at rest in SQLite (Fernet symmetric encryption). Email OAuth tokens never logged. No data leaves the machine.
- **Offline:** Full read-only access from cached DB when offline. Stale data banner shown.
- **Portability:** macOS primary. Linux supported. Windows: not required v1.
- **Extensibility:** Broker adapter pattern and user model support multi-user and multi-broker without schema changes.

---

## 11. Out of Scope (v1)

- Trade execution (no buy/sell orders, ever)
- Options, bonds, crypto, FX
- Multi-user UI (data model supports it; UI does not)
- Mobile app
- Cloud hosting
- Portfolio backtesting
- AI narrative generation
- Real-time streaming prices (15-min cache is sufficient)

---

## 12. Open Questions

| # | Question | Owner | Status |
|---|----------|-------|--------|
| 1 | European ticker suffix mapping: DeGiro uses ISINs; Yahoo Finance uses exchange suffixes (.AS, .PA, .DE). Need ISIN→ticker lookup. Best source: OpenFIGI API (free). | Dev | Open |
| 2 | Fidelity 2FA session persistence: does a completed 2FA stay valid across days in the Chrome profile? Needs real-world test. | Hugo | Open |
| 3 | MarketWatch email format: need to see 10–20 real emails to build a reliable parser. Hugo to share samples. | Hugo | Open |
| 4 | FRED API for bond yields: free, no key required. Confirm AAA corporate bond yield series ID (BAMLC0A1CAAAEY). | Dev | Open |
| 5 | ETF scoring: expense ratio not in yfinance for all ETFs. May need ETFdb.com scrape or manual entry for now. | Dev | Open |
| 6 | Graham Number for ETFs: not applicable. Confirm ETFs use the separate scoring model exclusively. | Hugo | Open |
| 7 | Damodaran tables: published in January each year. App should auto-download on first run of the year and cache. Confirm acceptable. | Hugo | Open |

---

## 13. Milestones

| Milestone | Scope | Target |
|-----------|-------|--------|
| M0 — Spec locked | This document signed off | Now |
| M1 — Backend core | FastAPI + SQLite schema + user/account model + DeGiro + yfinance cascade + scoring engine | Week 1 |
| M2 — UI skeleton | React app, routing, Dashboard + Stock Detail with Graham P0 metrics | Week 2 |
| M3 — Exit criteria engine | All 7 exit criteria, verdict logic, verdict history, FRED bond yield integration | Week 3 |
| M4 — Screener + Watchlist | Screener job, Damodaran industry data, watchlist CRUD, compare view | Week 4 |
| M5 — Alerts + scheduling | Alert engine, macOS notifications, APScheduler sync | Week 5 |
| M6 — Email integration | Microsoft Graph OAuth, MarketWatch email parser, signals cross-reference | Week 6 |
| M7 — Fidelity + FMP/Alpha Vantage | Fidelity scraper hardened, fallback data sources, settings page, error states | Week 7 |
| v1 launch | All M1–M7 complete, tested on real data | Week 8 |
