# BrainTrade AI — Project Technical Analysis

> **Document purpose:** This file is the technical handover and architecture reference for AI coding assistants and developers continuing the BrainTrade AI project.
>
> **Analysis basis:** This document is based on the repository-review notes supplied for this task. The reviewer inspected the publicly accessible README, configuration, schema, and selected backend/frontend source files. The repository was not executed and tests were not run. Treat implementation details described below as source-review findings, and verify them against the current working tree before making changes.
>
> **Last documented:** 2026-12-02  
> **Project:** BrainTrade AI  
> **Status:** Existing application with a proposed Equity Analysis extension

---

## 1. Project Overview

BrainTrade AI is an existing financial-market analysis application. Its current capabilities include stock information, predictions, market indices, Indian growth stocks, news, sentiment, and alerts. The proposed enhancement is a dedicated **Equity Analysis** section containing five analytical views:

1. Historical Performance
2. Risk & Return
3. Performance Comparison
4. Drawdown Analysis
5. Volatility Analysis

The enhancement should be integrated into the existing application. It is not a separate application and should not replace the current backend or existing AI, news, sentiment, prediction, and real-time market functionality.

### 1.1 Primary architectural decision

Extend the existing architecture:

- Frontend: React, Vite, TypeScript, Tailwind CSS
- Backend: Python and FastAPI
- Database: Supabase with PostgreSQL
- Data processing: Pandas, NumPy, and Scikit-learn
- Market data: yfinance
- Visualization: Lightweight Charts and Recharts

Do not introduce a second backend such as Java Spring Boot for the proposed analytics features unless a future, explicit requirement justifies it.

### 1.2 Project goals

- Preserve the existing BrainTrade AI application and its current workflows.
- Add financial analytics using historical market data.
- Reuse the existing API, database client, frontend design system, and charting libraries.
- Calculate financial metrics from real market data rather than synthetic or randomly generated values.
- Keep the new analytics implementation modular and separate from existing short-term stock-data functionality.

---

## 2. Technology Stack

The following stack was identified in the supplied repository review. Verify exact versions and current usage in the repository before upgrading or changing dependencies.

| Layer | Technology | Role |
|---|---|---|
| Frontend framework | React 19 | User interface |
| Frontend build tool | Vite | Development server and build |
| Frontend language | TypeScript | Typed frontend implementation |
| Styling | Tailwind CSS | UI styling |
| Backend framework | Python + FastAPI | REST API and backend services |
| Database | Supabase + PostgreSQL | Persistent application data |
| Data processing | Pandas | Historical time-series processing |
| Numerical computation | NumPy | Statistical calculations |
| Machine learning | Scikit-learn | Existing or planned ML functionality; exact usage must be verified |
| Market data | yfinance | Stock and historical market data retrieval |
| Charts | Lightweight Charts | Financial/candlestick charting |
| Charts | Recharts | React data visualizations |

### 2.1 Stack decisions for Equity Analysis

| Requirement | Recommended existing technology |
|---|---|
| Historical price retrieval | Existing yfinance integration, extended for longer date ranges |
| Historical data processing | Pandas |
| Statistical calculations | NumPy |
| REST endpoints | Existing FastAPI application |
| Persistence and caching | Existing Supabase/PostgreSQL integration |
| Frontend charts | Lightweight Charts and Recharts |
| Frontend API communication | Existing `api.ts` service |

Avoid adding duplicate libraries or frameworks where the current stack already provides the required capability.

---

## 3. Existing Application Structure and Modules

The supplied review identifies the following existing files and modules. Exact paths and additional files should be confirmed from the current repository.

| Existing file/module | Responsibility identified in review |
|---|---|
| `Dashboard.tsx` | Displays stock information, predictions, sentiment, and news |
| `Markets.tsx` | Displays market indices and Indian growth stocks |
| `TradingViewChart.tsx` | Displays candlestick and volume charts |
| `stock_data.py` | Retrieves stock information and historical OHLC data |
| `stock.py` | Exposes stock-related API endpoints |
| `api.ts` | Connects the React frontend to FastAPI |
| `backend/database/supabase_client.py` | Configures the Supabase client |
| `schema.sql` | Defines the reviewed database schema |
| `test_api.py` | Contains API-related test code; review found a hardcoded API-looking credential that requires verification |

### 3.1 Existing navigation

The existing navigation was reported to include:

- Dashboard
- Markets
- News Sentiments
- Alerts
- Settings

### 3.2 Proposed navigation addition

Add one new navigation item:

- **Equity Analysis**

This should be a section within BrainTrade AI, following the current navigation, layout, styling, and routing conventions.

---

## 4. System Architecture

### 4.1 Current high-level architecture

The reviewed architecture can be represented as:

```mermaid
flowchart TD
    U[User] --> FE[React 19 + Vite + TypeScript Frontend]
    FE --> API[Frontend API Service: api.ts]
    API --> BE[Python FastAPI Backend]
    BE --> SVC[Backend Routers and Services]
    SVC --> YF[yfinance Market Data]
    SVC --> DB[Supabase Client]
    DB --> PG[(PostgreSQL)]
    BE --> FE
    FE --> VIZ[Lightweight Charts / Recharts]
    VIZ --> U
```

This is a conceptual view based on the supplied review, not a verified deployment diagram. Confirm actual runtime connections and router registration before relying on it.

### 4.2 Proposed Equity Analysis architecture

```mermaid
flowchart TD
    USER[User] --> PAGE[EquityAnalysis.tsx]
    PAGE --> API[Existing frontend services/api.ts]
    API --> ROUTER[FastAPI analytics router]
    ROUTER --> SERVICE[equity_analytics.py]
    SERVICE --> DATA[Historical market-data retrieval]
    DATA --> YF[yfinance]
    SERVICE --> CALC[Pandas and NumPy calculations]
    CALC --> RESP[Analytics response schemas]
    RESP --> ROUTER
    ROUTER --> API
    API --> PAGE
    PAGE --> CHARTS[Historical, comparison, drawdown and volatility charts]
    SERVICE -. Future caching/persistence .-> DB[(Supabase / PostgreSQL)]
```

### 4.3 Architectural principles

- Extend existing `routers/`, `services/`, `schemas/`, `pages/`, and `components/` directories where they exist.
- Preserve current application entry points and conventions.
- Keep historical analytics calculations separate from existing short-timeframe stock retrieval.
- Reuse the configured Supabase client rather than creating another database connection layer.
- Keep calculations in backend services; use the frontend primarily for input, display, and visualization.
- Do not change unrelated dashboard, prediction, sentiment, news, or alert functionality.

---

## 5. Existing Frontend Analysis

### 5.1 Identified frontend pages and components

The supplied review identifies:

- `Dashboard.tsx`
- `Markets.tsx`
- `TradingViewChart.tsx`
- `api.ts`
- `App.tsx`
- `Sidebar.tsx`
- Existing `pages/`, `components/`, `services/`, and `layout/` directories

Confirm exact file locations, route library, state management approach, and component conventions in the current source before implementation.

### 5.2 Existing frontend responsibilities

- `Dashboard.tsx`: stock information, predictions, sentiment, and news.
- `Markets.tsx`: market indices and Indian growth stocks.
- `TradingViewChart.tsx`: candlestick and volume visualization.
- `api.ts`: frontend-to-FastAPI communication.
- `Sidebar.tsx`: navigation, where the new Equity Analysis item is proposed.
- `App.tsx`: application composition and route registration, subject to verification.

### 5.3 Proposed frontend additions

Proposed structure (adapt paths to the actual repository):

```text
frontend/src/
├── pages/
│   ├── Dashboard.tsx
│   ├── Markets.tsx
│   └── EquityAnalysis.tsx              # NEW
├── components/
│   └── equity-analysis/                # NEW
│       ├── HistoricalChart.tsx
│       ├── RiskMetrics.tsx
│       ├── PerformanceComparison.tsx
│       ├── DrawdownChart.tsx
│       └── VolatilityChart.tsx
├── services/
│   └── api.ts                           # EXTEND existing service
├── App.tsx                              # Add route using existing routing pattern
├── layout/
└── ...existing files
```

### 5.4 Proposed Equity Analysis page

The page should contain five tabs or equivalent views:

| View | Main purpose |
|---|---|
| Historical Performance | Historical prices, daily returns, cumulative returns |
| Risk & Return | CAGR, average return, standard deviation, Sharpe ratio, beta |
| Performance Comparison | Compare multiple stocks and benchmark performance |
| Drawdown Analysis | Peak-to-trough losses and recovery |
| Volatility Analysis | Historical and rolling volatility |

Common user inputs should include:

- Stock symbol
- Start date
- End date
- Benchmark symbol where applicable
- Rolling window length where applicable

The final UI must use the existing BrainTrade AI design system. Do not redesign unrelated pages.

---

## 6. Existing Backend Analysis

### 6.1 Backend technology

The existing backend is reported to use Python and FastAPI.

### 6.2 Identified backend modules

| Module | Responsibility identified |
|---|---|
| `routers/stock.py` | Stock-related API routes |
| `services/stock_data.py` | Stock data and historical OHLC retrieval |
| `services/ai_engine.py` | AI/analysis engine, exact responsibilities to verify |
| `database/supabase_client.py` | Supabase client configuration |
| `main.py` | FastAPI application entry point and router registration |

The review also mentions existing news and prediction routers, but their exact filenames and implementations must be checked in the repository.

### 6.3 Proposed backend additions

```text
backend/
├── routers/
│   ├── stock.py
│   ├── news.py
│   ├── predict.py
│   └── analytics.py                 # NEW
├── services/
│   ├── stock_data.py
│   ├── ai_engine.py
│   └── equity_analytics.py          # NEW
├── schemas/
│   └── analytics.py                 # NEW
├── database/
│   └── supabase_client.py
└── main.py                          # Register analytics router
```

This is a proposed extension, not a claim that every listed file currently exists at exactly this path.

### 6.4 Proposed module responsibilities

| File | Responsibility |
|---|---|
| `routers/analytics.py` | Validates incoming analytics requests and exposes REST endpoints |
| `services/equity_analytics.py` | Retrieves/prepares historical series and performs financial calculations |
| `schemas/analytics.py` | Defines validated request and response models |
| `main.py` | Registers the new analytics router using existing FastAPI conventions |
| Existing `services/stock_data.py` | Continues supporting current dashboard and short-term stock data functionality |

Do not overload `stock_data.py` with all historical analytics calculations. Reuse its data-provider functionality where appropriate, but keep analytics calculations in the dedicated service.

---

## 7. Equity Analysis Functional Requirements

### 7.1 Historical Performance

Purpose: show historical prices and returns over a user-selected date range.

Required calculations:

- Daily percentage return
- Cumulative compounded return
- Price series
- Optional adjusted-close-based total return

Daily return:

\[
R_t = \frac{P_t}{P_{t-1}} - 1
\]

Cumulative return:

\[
R_{cum,t} = \prod_{i=1}^{t}(1+R_i)-1
\]

Use adjusted closing prices for total-return calculations where the provider supplies reliable adjusted data.

### 7.2 Risk & Return

Recommended metrics:

- CAGR
- Mean daily return
- Daily standard deviation
- Annualized volatility
- Sharpe ratio
- Beta against a selected benchmark

CAGR:

\[
CAGR = \left(\frac{P_{end}}{P_{start}}\right)^{1/Years}-1
\]

Annualized volatility (daily observations, 252 trading days convention):

\[
\sigma_{annual} = \sigma_{daily}\sqrt{252}
\]

Sharpe ratio:

\[
Sharpe = \frac{(\bar R_d-R_{f,d})\sqrt{252}}{\sigma_d}
\]

Beta:

\[
\beta = \frac{Cov(R_s,R_m)}{Var(R_m)}
\]

Implementation considerations:

- Make the risk-free rate configurable.
- Use a risk-free rate appropriate to the market/currency and period being analyzed.
- Document the units and annualization convention.
- Align stock and benchmark returns by trading date before calculating beta.
- Handle missing values and zero benchmark variance safely.
- State the assumptions used for annualization.

### 7.3 Performance Comparison

Purpose: compare multiple stocks over the same selected period.

Recommended calculations:

- Normalize each series to a common starting value (for example, 100).
- Calculate cumulative returns.
- Calculate excess return relative to a selected benchmark.
- Align observations by trading date.

Normalized price index:

\[
Index_t = 100 \times \frac{P_t}{P_0}
\]

Do not compare raw share prices as if they represented equivalent performance. Use normalized values or returns.

### 7.4 Drawdown Analysis

Purpose: show the size and duration of losses from previous peaks.

Running peak:

\[
Peak_t = \max(P_1,\ldots,P_t)
\]

Drawdown:

\[
DD_t = \frac{P_t}{Peak_t}-1
\]

Potential outputs:

- Drawdown time series
- Maximum drawdown
- Peak date
- Trough date
- Recovery date, if recovered within the selected data window
- Duration below the previous peak

Do not label an unrecovered drawdown as recovered. Clearly indicate when recovery is outside the available date range.

### 7.5 Volatility Analysis

Purpose: measure historical and rolling variation in returns.

Recommended calculations:

- Daily return standard deviation
- Annualized historical volatility
- Rolling standard deviation
- Annualized rolling volatility

For a 20-trading-day rolling window:

\[
\sigma_{20,t}=STDEV(R_{t-19},\ldots,R_t)\sqrt{252}
\]

Allow the rolling window to be configurable, with a sensible default such as 20 trading days. Explain that annualization assumes approximately 252 trading days per year.

---

## 8. Historical Market Data Requirements

### 8.1 Current limitation identified

The supplied review reports that the current `stock_data.py` history functionality primarily handles shorter timeframes such as:

- 1D
- 5D
- 1M

The default history request was reported as one month. This is insufficient for longer-range analytics such as one-year or five-year performance, risk, drawdown, and volatility.

These findings should be verified against the current file before implementation.

### 8.2 Proposed data retrieval capability

Create a separate historical-data retrieval function/service that supports:

- User-selected start and end dates
- Daily historical intervals
- At least one-year and five-year historical analysis where provider data is available
- Multiple symbols for comparison
- Benchmark data
- Adjusted close where available
- Missing-data and provider-error handling

Keep the existing `stock_data.py` workflow intact for current dashboard and real-time/short-timeframe functionality.

### 8.3 Data quality rules

- Use real provider-sourced market data for analytics.
- Never use generated random or synthetic prices for financial calculations.
- Sort observations by trading date.
- Remove or handle duplicate dates.
- Handle market holidays and missing observations.
- Align stock and benchmark return series by date.
- Do not silently fill missing prices in a way that creates artificial returns.
- Make provider limitations and missing adjusted-close data visible to the caller.
- Record the source and retrieval time where practical.

### 8.4 Indian and US benchmark examples

Potential defaults, subject to user selection and data-provider support:

| Market | Example benchmark symbol |
|---|---|
| India | `^NSEI` (NIFTY 50) |
| United States | `^GSPC` (S&P 500) |

Do not assume every stock belongs to a particular market solely from its name. Benchmark selection should be configurable and appropriate to the security being analyzed.

---

## 9. Proposed Analytics API

The following endpoints are recommendations for implementation in `backend/routers/analytics.py`. They are not confirmed as existing endpoints.

| Method | Proposed endpoint | Purpose |
|---|---|---|
| GET | `/analytics/{symbol}/history` | Historical prices, daily returns, and cumulative returns |
| GET | `/analytics/{symbol}/risk` | Risk and return metrics |
| GET | `/analytics/compare` | Compare multiple stocks |
| GET | `/analytics/{symbol}/drawdown` | Drawdown series and recovery information |
| GET | `/analytics/{symbol}/volatility` | Historical and rolling volatility |

### 9.1 Suggested query parameters

Depending on endpoint:

- `start_date`
- `end_date`
- `symbols`
- `benchmark`
- `rolling_window`
- `risk_free_rate`

Example request:

```http
GET /analytics/RELIANCE.NS/history?start_date=2024-01-01&end_date=2025-12-31
```

### 9.2 API implementation requirements

- Follow existing FastAPI router and dependency patterns.
- Use Pydantic request/response schemas consistent with the installed FastAPI/Pydantic versions.
- Validate symbols, dates, date ordering, and rolling-window values.
- Return clear errors for invalid symbols, unavailable data, provider failures, and insufficient observations.
- Avoid returning NaN or Infinity in JSON responses; define a consistent null/error policy.
- Keep response shapes stable and document them.
- Do not expose provider credentials or internal exception details.
- Add tests for calculations, validation, and provider failure paths.

### 9.3 Example response shape (illustrative only)

```json
{
  "symbol": "RELIANCE.NS",
  "start_date": "2024-01-01",
  "end_date": "2025-12-31",
  "currency": "INR",
  "data_source": "yfinance",
  "observations": [
    {
      "date": "2024-01-01",
      "adjusted_close": 0.0,
      "daily_return": null,
      "cumulative_return": 0.0
    }
  ]
}
```

The numeric values above are placeholders, not market data. Final response models should reflect actual provider fields and the existing API conventions.

---

## 10. Database Analysis and Proposed Changes

### 10.1 Existing database

The supplied review reports that the repository has a `schema.sql` containing `stocks` and `prices` tables.

The reviewed `prices` table was reported to contain:

- `stock_id`
- `symbol`
- `timestamp`
- `open`
- `high`
- `low`
- `close`
- `volume`

The review reports that `adjusted_close` is not currently present. Verify the live schema and migration history before applying any migration.

### 10.2 Proposed migration

A suggested SQL migration is:

```sql
ALTER TABLE prices
ADD COLUMN adjusted_close NUMERIC(14, 4);
```

Important:
- Check whether the column already exists before applying the migration.
- Use the project's existing migration process.
- Do not edit production schema directly without following the project's deployment procedure.
- Existing historical rows will have `NULL` unless backfilled from a trustworthy source.
- Do not copy `close` into `adjusted_close` and represent it as genuine adjusted data.

### 10.3 Query performance

Ensure historical records can be retrieved efficiently by symbol and date. Review existing indexes first. If an appropriate index is absent, consider an index such as:

```sql
CREATE INDEX IF NOT EXISTS idx_prices_symbol_timestamp
ON prices (symbol, timestamp);
```

Confirm column types, query patterns, uniqueness requirements, and existing indexes before applying this suggestion.

### 10.4 Persistence and caching

The review confirms that a Supabase client is configured at:

`backend/database/supabase_client.py`

However, a complete historical-price persistence workflow was not verified in the inspected stock-data service.

Recommended first implementation:
1. Retrieve historical data from yfinance.
2. Validate and normalize the data.
3. Calculate analytics.
4. Return the result through FastAPI.

Recommended later enhancement:
- Persist/cache historical data in Supabase.
- Avoid repeated external requests for the same symbol/date range.
- Define cache freshness and update policies.
- Handle provider corrections and adjusted-price changes.
- Keep database writes idempotent.

Do not assume persistence is already implemented.

---

## 11. External APIs and Integrations

### 11.1 yfinance

Reported purpose: retrieving stock information and historical market data.

For the proposed analytics module, verify:
- Actual installed package and version
- Existing wrapper/service usage
- Supported symbol formats
- Historical period and interval handling
- Adjusted-close field availability and semantics
- Provider errors, rate limits, and data gaps

Do not treat yfinance as a guaranteed real-time exchange feed. Communicate data-source and freshness limitations accurately.

### 11.2 Supabase

Reported purpose: database integration with PostgreSQL.

Identified client configuration:

`backend/database/supabase_client.py`

Verify:
- How the client is initialized
- Which environment variables it uses
- Whether row-level security applies
- Which tables are accessed
- Whether historical prices are currently written or only read

### 11.3 Other integrations

The supplied review mentions existing AI prediction, news, and sentiment functionality, but does not provide enough verified endpoint/provider details to document those integrations accurately. Inspect their source files and environment configuration before changing them.

---

## 12. Security Review

The supplied review identified a potential credential-handling concern:

- `test_api.py` reportedly contains a hardcoded API-looking credential.

Required actions:
1. Inspect the value without printing or copying it into documentation.
2. Determine whether it is a real credential.
3. If it is real or may have been exposed, revoke/rotate it with the provider.
4. Move secrets to environment variables or the project's existing secret-management approach.
5. Ensure test logs and documentation do not reveal credentials.
6. Check repository history if a real secret was committed.

This is a finding requiring verification; the credential's validity was not established in the supplied review.

### 12.1 General security requirements

- Never commit API keys, passwords, OAuth secrets, or database credentials.
- Do not expose secrets in frontend bundles.
- Validate all analytics inputs.
- Apply existing authentication and authorization conventions to new endpoints.
- Avoid logging sensitive headers or tokens.
- Return safe error messages.
- Follow existing Supabase row-level security policies.
- Keep private configuration in environment variables.

---

## 13. Existing Limitations and Risks

The following issues were identified or raised in the supplied repository review. They must be rechecked against the current working tree.

| Finding | Impact | Recommended response |
|---|---|---|
| Current stock-history API has limited timeframes (reported 1D, 5D, 1M) | Not enough history for long-term analytics | Add a separate date-range historical retrieval service |
| Default history request reportedly uses one month | Analytics may use too little data | Require explicit date range or documented defaults |
| Markets page `generateSparkline()` reportedly generates random values | Sparkline is illustrative, not actual market history | Keep it clearly illustrative or replace with real data when appropriate; do not use it for analytics |
| `prices` table reportedly lacks `adjusted_close` | Total-return analysis may be inaccurate or unavailable | Verify schema and add a migration if needed |
| Historical-price persistence workflow not verified | Repeated provider requests may occur | Implement caching/persistence after initial calculations work |
| `test_api.py` reportedly contains a hardcoded API-looking credential | Potential secret exposure | Verify and rotate if genuine |
| Repository was not run and tests were not executed | Runtime behaviour remains unverified | Run setup, tests, and manual smoke checks before release |

---

## 14. Implementation Plan

Recommended implementation sequence:

1. Inspect and verify the current historical-data retrieval implementation.
2. Implement date-range historical retrieval and adjusted-close handling.
3. Add daily returns and cumulative returns.
4. Implement risk and return metrics.
5. Implement normalized performance comparison.
6. Implement drawdown and recovery calculations.
7. Implement historical and rolling volatility.
8. Add analytics response schemas and FastAPI endpoints.
9. Add unit and API tests.
10. Add database migration and caching/persistence where appropriate.
11. Add the Equity Analysis page and five analytical views.
12. Add the navigation item and route using existing conventions.
13. Integrate real API responses with existing chart libraries.
14. Run regression tests for existing Dashboard, Markets, News Sentiments, Alerts, and Settings functionality.

### 14.1 Suggested delivery milestones

| Milestone | Deliverable | Completion criteria |
|---|---|---|
| 1 | Historical data service | Valid date-range data, adjusted-close handling, clear error behaviour |
| 2 | Calculation service | Tested return, risk, beta, drawdown, and volatility calculations |
| 3 | API layer | Validated endpoints and documented response models |
| 4 | Persistence/caching | Migration reviewed and cache behaviour tested, if included |
| 5 | Frontend integration | Equity Analysis page with five views and real API data |
| 6 | Regression and release | Existing features remain functional and tests pass |

---

## 15. Testing and Quality Assurance

The supplied review did not establish the full testing framework, test coverage, or successful test execution.

Before release, inspect existing test configuration and add tests consistent with the project.

### 15.1 Calculation tests

Test at least:

- Daily return for known price sequences
- Cumulative return compounding
- CAGR over a known period
- Annualized volatility
- Sharpe ratio with a configured risk-free rate
- Beta with aligned stock and benchmark returns
- Normalized performance comparison
- Drawdown from a known peak/trough sequence
- Maximum drawdown and recovery detection
- Rolling volatility window behaviour

### 15.2 Edge cases

- Empty historical dataset
- One observation only
- Missing adjusted-close values
- Duplicate dates
- Missing trading days
- Non-overlapping stock and benchmark dates
- Zero benchmark variance
- Zero return standard deviation
- Invalid date range
- Invalid symbol
- Provider timeout or error
- Insufficient observations for requested rolling window

### 15.3 Regression tests

Verify that existing functionality still works:

- Dashboard stock information
- Existing predictions
- News and sentiment
- Markets and indices
- Alerts
- Settings
- Existing stock API endpoints
- Existing chart workflows

Do not claim tests pass unless they have actually been run.

---

## 16. Environment and Local Development

The exact environment variable names and run commands were not supplied in the repository-review notes. Do not invent them.

Inspect:
- Backend environment example files
- Frontend environment example files
- `package.json`
- Python dependency manifests such as `requirements.txt` or `pyproject.toml`
- FastAPI application startup configuration
- Vite configuration
- Supabase setup instructions

### 16.1 Secret-safe environment documentation

Document variable names and descriptions only. Use placeholders in examples:

```dotenv
# Example placeholders only — use the actual names required by the code.
SUPABASE_URL=<your-supabase-project-url>
SUPABASE_KEY=<your-supabase-key>
MARKET_DATA_API_KEY=<your-provider-key-if-required>
```

These names are illustrative, not verified project variable names. Replace them with the exact names found in source/configuration. Never place actual values in this document.

### 16.2 Run instructions

Add verified commands only after checking the repository's scripts and dependency files. Do not guess commands, ports, or runtime versions.

---

## 17. Deployment Architecture

The supplied review does not establish the current hosting provider, production deployment topology, CI/CD pipeline, or production environment configuration.

Mark these details as **NOT VERIFIED** until inspected.

Before deployment, document:
- Frontend hosting/build process
- Backend hosting/start command
- Production environment variables
- Supabase project and migration workflow
- CORS configuration
- HTTPS and domain configuration
- Logging and monitoring
- Health checks
- Background jobs, if any
- Provider rate limits and caching strategy

---

## 18. Important Files Reference

The following quick-reference list is based on the supplied review. Paths marked as proposed must be reconciled with the actual repository.

| File/path | Responsibility | Status |
|---|---|---|
| `Dashboard.tsx` | Main stock dashboard | Existing file reported |
| `Markets.tsx` | Market indices and Indian growth stocks | Existing file reported |
| `TradingViewChart.tsx` | Candlestick and volume chart | Existing file reported |
| `api.ts` | Frontend API client | Existing file reported |
| `Sidebar.tsx` | Navigation | Existing file reported |
| `App.tsx` | Application routing/composition | Existing file reported; exact role to verify |
| `stock_data.py` | Stock and historical OHLC retrieval | Existing file reported |
| `stock.py` | Stock API routes | Existing file reported |
| `backend/database/supabase_client.py` | Supabase client configuration | Existing path reported |
| `schema.sql` | Database schema | Existing file reported |
| `test_api.py` | API test code; inspect for hardcoded credential | Existing file reported |
| `backend/routers/analytics.py` | Proposed analytics endpoints | NEW / proposed |
| `backend/services/equity_analytics.py` | Proposed financial calculations | NEW / proposed |
| `backend/schemas/analytics.py` | Proposed request/response models | NEW / proposed |
| `frontend/src/pages/EquityAnalysis.tsx` | Proposed analytics page | NEW / proposed |
| `frontend/src/components/equity-analysis/` | Proposed analytics visual components | NEW / proposed |

---

## 19. Development Rules for AI Coding Assistants

This section is intended to guide any AI assistant that continues work on BrainTrade AI.

### 19.1 Preserve the existing project

- Extend BrainTrade AI; do not create a separate application for Equity Analysis.
- Keep Python FastAPI as the backend.
- Keep React, Vite, TypeScript, and Tailwind CSS on the frontend.
- Keep Supabase/PostgreSQL as the existing database.
- Reuse Pandas, NumPy, yfinance, Lightweight Charts, and Recharts where suitable.
- Do not introduce Java Spring Boot or another backend without an explicit requirement.
- Do not replace working modules simply to implement the new feature.

### 19.2 Protect existing functionality

- Preserve Dashboard, Markets, predictions, news, sentiment, alerts, and settings.
- Preserve existing API contracts unless a change is explicitly required.
- Preserve existing database behaviour and data.
- Preserve the current design system and layout.
- Do not use random/synthetic values for financial analytics.
- Do not modify unrelated files.

### 19.3 Before making changes

1. Read this `PROJECT_ANALYSIS.md`.
2. Inspect the current repository and confirm that the documented files still exist.
3. Read the exact source files relevant to the requested change.
4. Check imports, call sites, API contracts, schemas, and database dependencies.
5. Identify the smallest set of files that need modification.
6. Explain the implementation plan and potential side effects.
7. Confirm whether a database migration or environment change is necessary.

### 19.4 While making changes

- Follow existing naming conventions and code patterns.
- Reuse existing utilities and components.
- Keep business logic in the appropriate backend service.
- Use typed and validated API contracts.
- Handle missing data and errors explicitly.
- Keep secrets out of source code and documentation.
- Do not silently change unrelated behaviour.
- Do not claim that an endpoint, test, or feature exists without verifying it.

### 19.5 After making changes

1. Summarize each modified or added file.
2. Explain the implementation.
3. Report new dependencies and configuration requirements.
4. Run relevant tests and report the actual results.
5. Perform regression checks on affected existing functionality.
6. List remaining limitations or known issues.
7. Update `DEVELOPMENT_LOG.md` if the project uses one, or provide a concise change record for the maintainer.

---

## 20. Future Development Recommendations

These are recommendations, not statements of current implementation.

### Priority 1 — Correct historical data

- Add reliable date-range retrieval.
- Use adjusted closing prices for total-return calculations where available.
- Validate date alignment and missing observations.
- Document source and data freshness.

### Priority 2 — Financial calculation service

- Implement tested functions for returns, CAGR, volatility, Sharpe ratio, beta, drawdown, and comparison.
- Keep formulas and assumptions explicit.
- Make the risk-free rate and benchmark configurable.

### Priority 3 — API and frontend

- Add the analytics router and schemas.
- Add the Equity Analysis page and navigation item.
- Reuse existing charting libraries and visual design.
- Keep each analytical view focused and understandable.

### Priority 4 — Caching and persistence

- Add historical data caching after the first working implementation.
- Review the `prices` schema and indexes.
- Add adjusted-close storage only through a reviewed migration.
- Define refresh and cache invalidation behaviour.

### Priority 5 — Reliability and security

- Verify and remediate the credential concern in `test_api.py`.
- Add tests for financial calculations and API edge cases.
- Add provider failure handling and useful observability.
- Run regression tests before release.

---

## 21. Current Implementation Status

This table distinguishes existing functionality reported in the review from proposed work. The supplied notes do not provide enough evidence to certify every existing feature's runtime status.

| Module/feature | Reported status | Notes |
|---|---|---|
| Dashboard | EXISTING — runtime not verified | Displays stock information, predictions, sentiment, and news |
| Markets | EXISTING — runtime not verified | Displays indices and Indian growth stocks |
| Candlestick/volume chart | EXISTING — runtime not verified | `TradingViewChart.tsx` |
| Stock data retrieval | EXISTING — limited history reported | `stock_data.py`; verify supported periods |
| Stock API | EXISTING — runtime not verified | `stock.py` |
| Supabase client configuration | EXISTING — workflow incomplete/unverified | `supabase_client.py` |
| Historical date-range analytics service | NOT IMPLEMENTED / proposed | Add dedicated service |
| Adjusted-close database field | REPORTED MISSING | Verify current schema and migration history |
| Risk & return metrics | PROPOSED | CAGR, Sharpe, beta, volatility |
| Performance comparison | PROPOSED | Multiple symbols and benchmark |
| Drawdown analysis | PROPOSED | Drawdown and recovery |
| Volatility analysis | PROPOSED | Historical and rolling volatility |
| Analytics REST API | PROPOSED | New FastAPI router |
| Equity Analysis frontend page | PROPOSED | New page with five views |
| Historical data caching | NOT VERIFIED | Add after initial retrieval/calculation workflow |
| Automated test coverage | NOT VERIFIED | Inspect and run current tests |

---

## 22. Review Limitations and Verification Checklist

The supplied repository review was limited to publicly accessible README, configuration, schema, and selected backend/frontend source files. The repository was not run, and its tests were not executed. This is therefore a source-based architecture review, not a complete runtime, security, or deployment audit.

A future AI assistant must verify the following before implementation:

- [ ] Confirm the current repository root and folder structure.
- [ ] Confirm exact frontend and backend file paths.
- [ ] Confirm dependency versions and runtime versions.
- [ ] Confirm the FastAPI application entry point and router registration.
- [ ] Confirm existing API route prefixes and response conventions.
- [ ] Confirm actual yfinance usage and historical period support.
- [ ] Confirm whether adjusted close is already available or persisted.
- [ ] Confirm the current `stocks` and `prices` schema and indexes.
- [ ] Confirm Supabase environment variable names without exposing values.
- [ ] Inspect `test_api.py` and verify whether the API-looking credential is real.
- [ ] Confirm existing frontend routing and navigation implementation.
- [ ] Confirm whether `generateSparkline()` still uses random data.
- [ ] Identify and run the existing backend and frontend tests.
- [ ] Verify the current application locally before and after changes.

---

## 23. Final Architecture Recommendation

The recommended architecture is to add a modular Equity Analysis capability to the existing BrainTrade AI system.

| Area | Decision |
|---|---|
| Existing backend | Keep Python + FastAPI |
| Existing frontend | Keep React + TypeScript + Vite |
| Database | Keep Supabase + PostgreSQL |
| Financial calculations | Add a dedicated Pandas + NumPy service |
| Historical data | Extend retrieval capability using the existing yfinance integration |
| Visualization | Reuse Lightweight Charts + Recharts |
| New application section | Add Equity Analysis |
| Analytics modules | Add router, service, schemas, page, and chart components |
| Existing AI/news/sentiment/real-time features | Preserve |

The first implementation priority should be **historical data retrieval with correct adjusted closing prices**. Daily returns, CAGR, Sharpe ratio, beta, performance comparison, drawdown, and volatility all depend on reliable historical data.

The implementation must remain within the existing BrainTrade AI architecture and must not disrupt current application functionality.

---

## 24. Handover Prompt for the Next AI Assistant

When providing this file to another AI coding assistant, use the following instruction:

> Read `PROJECT_ANALYSIS.md` before making changes. Treat it as a source-based handover document, not as proof that the current repository still matches every detail. Inspect the actual code and verify relevant paths, dependencies, API contracts, and database schemas before implementation.
>
> Continue developing the existing BrainTrade AI project. Do not create a separate application, replace the FastAPI backend, redesign the frontend, or restructure working modules. Preserve existing functionality and modify only the files required by the requested task.
>
> Before coding, explain your understanding, identify the affected files, and describe the smallest safe implementation plan. After coding, report changed files, tests actually run, regression checks, and remaining limitations.