# BrainTrade AI --- Project Plan

> **Project title:** IBM BrainTrade AI: An AI-Assisted Stock Market Data
> Analytics and Intelligence Platform\
> **Development approach:** Extend the existing BrainTrade AI
> application with IBM Bob assistance.\
> **Primary focus:** Stock-market dataset integration, data processing,
> quantitative analytics, interactive visualisation, and AI-assisted
> interpretation.

------------------------------------------------------------------------

## 1. Project Overview

BrainTrade AI is an existing stock-market analysis web application being
extended with a stronger data-analytics capability. The work connects
historical Indian stock-market data stored in Supabase PostgreSQL to the
existing application, processes that data through backend services, and
presents analytical results through interactive frontend dashboards.

The platform is intended to help users explore stock performance,
compare securities, understand historical risk and volatility, and
interpret analytical charts. Google Gemini is used for graph-specific AI
explanations where configured.

IBM Bob is used as an AI-assisted development tool to help inspect the
existing codebase, implement features, debug issues, and test changes.
This wording describes the development workflow; it does not imply IBM
ownership or sponsorship of the application.

### Main objectives

-   Integrate the existing Supabase PostgreSQL stock dataset with
    BrainTrade AI.
-   Retrieve historical stock data efficiently and securely.
-   Process and analyse OHLCV data using Python-based data and
    statistical tools.
-   Provide five quantitative-analysis modules.
-   Display results through the existing interactive dashboard and
    charts.
-   Add graph-specific Gemini explanations where the service is
    configured.
-   Improve reliability through testing, debugging, and deployment
    preparation.
-   Preserve the existing application architecture, UI design,
    authentication, database structure, and unrelated working features.

------------------------------------------------------------------------

## 2. Existing Technology Stack

The following stack has been identified or reported for the existing
project. Exact package versions and environment-variable names should be
checked in the repository before changes are made.

  -----------------------------------------------------------------------
  Layer                               Technology
  ----------------------------------- -----------------------------------
  Frontend                            React 19, Vite 8/Rolldown,
                                      TypeScript, Tailwind CSS

  Charts                              Lightweight Charts and existing
                                      chart components

  Backend                             Python, FastAPI

  Database                            Supabase PostgreSQL

  Data processing                     Pandas, NumPy

  Machine learning                    Scikit-learn and existing
                                      prediction components

  AI insights                         Google Gemini through the
                                      `google-genai` SDK

  Development assistant               IBM Bob

  Planned deployment                  Vercel frontend, Render backend,
                                      Supabase database
  -----------------------------------------------------------------------

**Important:** Gemini is the intended provider for graph insights. Do
not replace it with Groq. Keep private API keys and Supabase service
credentials on the trusted backend.

------------------------------------------------------------------------

## 3. Supabase Database Integration

### 3.1 Existing database tables

The project uses existing Supabase tables. The integration must work
with the existing schema; it must not recreate, delete, rename, or
overwrite these tables.

#### `stock`

  Column           Purpose
  ---------------- -----------------------------
  `stock_id`       Primary key
  `symbol`         Unique stock symbol
  `company_name`   Company name
  `exchange`       Exchange
  `sector`         Sector
  `is_active`      Whether the stock is active

#### `stock_price_daily`

  Column                Purpose
  --------------------- ---------------------------------------------
  `stock_id`            Foreign key to `stock`
  `date`                Trading date; part of composite primary key
  `open`                Opening price
  `high`                Highest price
  `low`                 Lowest price
  `close`               Closing price
  `volume`              Trading volume
  `dividends`           Dividend information
  `stock_splits`        Stock-split information
  `is_holiday_marker`   Holiday marker
  `outlier_flag`        Outlier marker
  `daily_return_pct`    Daily percentage return

The reported dataset size is approximately **120,156 historical records
across 20 Indian stocks**. Recheck the live database before presenting
this as a current count.

### 3.2 Integration requirements

-   Initialise a reusable Supabase client in the backend.
-   Read credentials from environment variables; never hardcode them.
-   Keep service-role/secret credentials exclusively on the backend.
-   Fetch available stock symbols and stock metadata.
-   Fetch historical prices for a selected stock.
-   Support date-range queries and latest-price retrieval.
-   Retrieve OHLCV, dividends, and stock-split information.
-   Support multiple-stock retrieval for comparisons.
-   Use stock/date filters and pagination for large queries.
-   Handle empty results, network errors, API limits, and database
    errors.
-   Avoid unnecessary repeated queries and respect existing Row Level
    Security policies.

### 3.3 Reported backend database modules

-   `backend/database/supabase_client.py`
-   `backend/database/database_service.py`

Additional service names discussed as possible architectural
responsibilities include stock-data retrieval and technical-indicator
calculation modules. Verify actual filenames before documenting them as
implemented.

The reported database service uses a default page size of 500 rows and a
maximum page size of 1,000 rows to work within Supabase/PostgREST
response limits.

------------------------------------------------------------------------

## 4. Quantitative Data Analytics Modules

The Recent Intel Feed was removed from the dashboard and replaced with
five stock-performance and quantitative-analysis modules.

### 4.1 Historical Performance Analysis

Purpose: - Display historical price movement. - Analyse returns over a
selected period. - Present daily-return and volume information. - Help
users understand historical stock performance.

Reported endpoint:

`GET /analysis/{symbol}/historical?period=1Y`

### 4.2 Risk and Return Analysis

Purpose: - Evaluate historical return against risk. - Display annualised
return and annualised volatility. - Calculate risk-adjusted metrics such
as Sharpe and Sortino ratios. - Calculate beta where a valid benchmark
series is available.

Reported endpoint:

`GET /analysis/{symbol}/risk-return?period=1Y`

Reported calculation approaches: - Annualised return:
`(∏(1 + rᵢ))^(252/N) − 1` - Annualised volatility:
`σ(daily_returns) × √252` - Sharpe ratio:
`(Annualised Return − 6.5%) / Annualised Volatility` - Sortino ratio:
`(Annualised Return − 6.5%) / (Downside Deviation × √252)` - Beta: OLS
regression against the configured benchmark, if benchmark data is
available.

The 6.5% risk-free-rate assumption should be clearly documented and
configurable/validated before being treated as a permanent project
assumption.

### 4.3 Stock Comparison

Purpose: - Compare multiple selected stocks over a common period. -
Present comparable performance and risk metrics. - Help users explore
relative historical behaviour.

Reported endpoint:

`GET /analysis/compare?symbols=A,B,C&period=1Y`

### 4.4 Drawdown Analysis

Purpose: - Calculate the decline from a running historical peak. -
Display maximum drawdown and current drawdown. - Help users understand
historical downside periods and recovery.

Reported endpoint:

`GET /analysis/{symbol}/drawdown?period=3Y`

Reported calculation:

`Drawdown = (Price / Running Peak) − 1`

### 4.5 Volatility Analysis

Purpose: - Measure historical and rolling price variability. - Present
volatility over a selected period. - Help users understand changes in
stock-price risk.

Reported endpoint:

`GET /analysis/{symbol}/volatility?period=1Y`

Reported rolling-volatility approach:

`Rolling Volatility = Rolling Standard Deviation of Daily Returns × √252`

### 4.6 Reported frontend components

-   `frontend/src/components/QuantAnalysisSection.tsx`
-   `frontend/src/components/analysis/AnalysisShared.tsx`
-   `frontend/src/components/analysis/HistoricalPerformancePanel.tsx`
-   `frontend/src/components/analysis/RiskReturnPanel.tsx`
-   `frontend/src/components/analysis/StockComparisonPanel.tsx`
-   `frontend/src/components/analysis/DrawdownPanel.tsx`
-   `frontend/src/components/analysis/VolatilityPanel.tsx`

The dashboard was reported to render the quantitative-analysis section
for the selected stock. Verify the current repository and browser
behaviour before treating every component as fully validated.

------------------------------------------------------------------------

## 5. Gemini Graph Insights

### Objective

Provide AI-assisted explanations for individual quantitative-analysis
graphs, using the graph's actual analytical data as context.

### Reported implementation

-   Backend service: `backend/services/graph_insights.py`
-   Backend router: `backend/routers/insights.py`
-   API: `POST /insights/graph`
-   Frontend component:
    `frontend/src/components/analysis/InsightsPanel.tsx`
-   UI elements: `AIInsightsButton` and `InsightsDrawer`
-   Reported coverage: graph-insight buttons across 17 graphs in the
    five analysis modules.
-   SDK: `google-genai`
-   Reported model: `gemini-3.5-flash-lite`

The reported structured response fields include: - `summary` -
`key_observations` - `trend_interpretation` - `risk_note` - `highlights`

### Environment and security

The code was reported as updated to accept these backend
environment-variable names, in this priority order:

1.  `Gemini_APIKey`
2.  `Gemini_API_Key`
3.  `GEMINI_API_KEY`

`load_dotenv()` was added to backend startup before router imports, and
the Gemini client is initialised lazily. `google-genai` was added to
backend requirements.

Never commit `.env`, print secrets in logs, expose the key to the
browser, or place the Gemini key in Vercel frontend variables. Render
must have the correct key configured independently of the local `.env`.

### Reported local tests

A previous implementation report stated: - Python compilation checks
passed. - A direct Gemini SDK request returned `OK`. - Historical-price,
volatility, and drawdown graph-insight requests returned HTTP 200 using
FastAPI TestClient and the live Gemini API.

These are **reported local test results**, not independent verification
of the current repository or deployed application. Render and Vercel
deployment verification remained outstanding in the report.

------------------------------------------------------------------------

## 6. Brain Trade Engine --- Dynamic Data Requirements

The existing Brain Trade Engine modal includes: - Market Vector -
Bullish/bearish conviction - Execution Signal - Risk Profile - Data
Factors (Transparency) - Global Macro Catalysts

The Data Factors shown include: 1. News Sentiment 2. Social Sentiment 3.
Price Trend 4. Macro Environment 5. Volume Strength 6. Volatility (ATR)

### User requirement

All factors must use real, current or accurately timestamped data and
documented calculations. Do not show hardcoded, random, simulated,
fabricated, or misleadingly stale values as live results. Preserve the
existing modal layout and design.

### Planned/required work

-   Use the configured Alpha Vantage key from the backend for supported
    data endpoints.
-   Investigate Alpha Vantage `NEWS_SENTIMENT` for relevant stock news.
-   Calculate an aggregate news sentiment using actual article sentiment
    and relevance scores, for example a relevance-weighted average.
-   Map Indian symbols such as `.NS` to supported provider tickers or
    verified company-name matching; do not assume provider support.
-   Update stock-specific information when the selected symbol changes.
-   Calculate price change from actual price data.
-   Calculate volume strength from latest volume compared with a defined
    historical average (for example, 20 trading sessions).
-   Calculate ATR from actual OHLC data, preferably using a documented
    14-session period.
-   Retrieve macro indicators only from verified available sources and
    show observation dates.
-   Do not label delayed or end-of-day data as real-time.
-   Do not treat news sentiment as social sentiment.
-   If no genuine social-data provider is configured, show "Unavailable"
    or "Data source not configured."
-   If data is missing, stale, rate-limited, or unavailable, show an
    honest status instead of a fake value.
-   Make refresh behaviour rate-limit-aware and avoid duplicate API
    calls.
-   Make Market Vector, conviction, Execution Signal, and Risk Profile
    reflect actual available inputs; do not generate a confident
    BUY/SELL recommendation if essential data is missing.

**Status:** The user requested an IBM Bob task prompt for this work. The
complete live integration of every factor has not been confirmed. Treat
this as a priority verification/implementation task, not as completed.

------------------------------------------------------------------------

## 7. Debugging and Reliability Work

### 7.1 Vite 8 / Rolldown missing-export error

Reported root cause: - Vite 8 uses Rolldown. - `Period` was declared as
a TypeScript type but imported as a runtime value. - The build failed
with a `MISSING_EXPORT` error and the application showed a blank white
screen.

Reported fix: - Changed `import { Period }` to `import type { Period }`
in five analysis panel files. - Removed an unused `PERIODS` import from
`DrawdownPanel.tsx`.

Files reported as modified: - `HistoricalPerformancePanel.tsx` -
`RiskReturnPanel.tsx` - `StockComparisonPanel.tsx` -
`DrawdownPanel.tsx` - `VolatilityPanel.tsx`

Reported checks: - Vite build transformed 2,715 modules with zero
errors. - `tsc --noEmit` reported zero errors. - Dev server served the
app at `http://localhost:5173`.

These results were reported by the user/IBM Bob. Re-run checks against
the current branch before claiming current success.

### 7.2 Other reliability issues previously discussed

-   Blank/old dashboard versions were previously associated with stale
    or competing Vite processes. Historical process IDs are not current
    and must not be reused.
-   A `PanelErrorBoundary` was reported as added around analysis panels
    to prevent a panel failure from blanking the whole dashboard.
-   The stock selector dropdown was reported to have a
    reopen-after-selection issue. A proposed fix involved independent
    dropdown-open state, resetting the query on click, outside-click
    handling, and Escape handling. The user later said the issue still
    did not work; it remains unresolved unless subsequently verified.
-   Do not treat a successful build alone as proof that the browser
    workflow works. Test the actual UI, browser console, and network
    requests.

------------------------------------------------------------------------

## 8. IBM Bob Development Workflow

IBM Bob has been used to: - Inspect the existing codebase and
architecture. - Audit Supabase database integrity and data retrieval. -
Implement backend database service functions. - Add
quantitative-analysis API endpoints. - Build frontend analysis cards and
detail panels. - Integrate Gemini graph insights. - Identify and fix
build/runtime errors. - Run backend, frontend, and integration tests.

The user's presentation describes the work in three stages:

### Development

-   Supabase PostgreSQL integration.
-   Backend database services and API development.
-   Frontend quantitative-analysis components.
-   Five analysis modules and graph-specific AI insights.

### Debugging

-   Identification of Vite 8/Rolldown `MISSING_EXPORT`.
-   Correction of TypeScript type-only imports.
-   Successful build/type-check results as reported.

### Implementation

-   Integration of the database, backend APIs, and frontend dashboard.
-   Interactive stock-specific quantitative-analysis modules.
-   Historical performance, risk-return, stock comparison, drawdown, and
    volatility visualisations.

------------------------------------------------------------------------

## 9. Deployment Plan

Intended deployment architecture:

  Component   Target
  ----------- ---------------------
  Frontend    Vercel
  Backend     Render
  Database    Supabase PostgreSQL

### Deployment checklist

-   Verify frontend API base URL points to the deployed backend, not
    localhost.
-   Configure Render CORS to allow the deployed Vercel domain.
-   Add backend secrets to Render environment variables.
-   Keep Gemini and other private API keys on Render/backend only.
-   Ensure local `.env` is not committed or deployed.
-   Install backend dependencies from `backend/requirements.txt`.
-   Verify backend health and database connectivity after deployment.
-   Test frontend-to-backend requests from the deployed Vercel site.
-   Test graph-insight requests against the deployed Render backend.
-   Check logs without exposing secrets.

**Status:** The deployment target is known, but the prior report did not
verify the deployed Render backend and Vercel frontend end-to-end.

------------------------------------------------------------------------

## 10. Testing and Acceptance Criteria

### Database

-   Confirm Supabase connection.
-   Retrieve all active stock symbols.
-   Retrieve historical data for `RELIANCE.NS`.
-   Verify pagination and date filters.
-   Verify multiple-stock queries.
-   Confirm no duplicate or malformed records are introduced.
-   Confirm credentials are not exposed.

### Quantitative analytics

-   Test at least `TCS.NS`, `RELIANCE.NS`, `INFY.NS`, and `HDFCBANK.NS`.
-   Verify historical returns, risk metrics, comparison, drawdown, and
    volatility.
-   Validate calculations against independent sample calculations.
-   Check missing benchmark behaviour and missing-data handling.

### Gemini insights

-   Test `POST /insights/graph`.
-   Verify valid structured responses for each supported graph type.
-   Test missing key, invalid key, provider errors, and timeouts.
-   Verify that the key never appears in frontend bundles or browser
    responses.

### Brain Trade Engine

-   Verify every factor is backed by a real provider response or
    transparent calculation.
-   Check stock switching and refresh behaviour.
-   Test API limits, no-news cases, missing data, and stale data.
-   Ensure unavailable inputs do not become fabricated scores or
    recommendations.

### Frontend

-   Open the actual app in a browser.
-   Verify all five analysis modules render and respond to stock
    selection.
-   Verify graph-insight drawers open and display appropriate responses.
-   Check responsive layout, console errors, and network failures.
-   Confirm existing dashboard features remain intact.

### Deployment

-   Test the deployed frontend and backend together.
-   Verify CORS, environment variables, health checks, and API
    connectivity.
-   Distinguish local tests from deployed tests in the final report.

------------------------------------------------------------------------

## 11. Current Status Summary

  -----------------------------------------------------------------------
  Area                                Status based on previous reports
  ----------------------------------- -----------------------------------
  Existing BrainTrade AI application  Existing project; preserve it

  Supabase schema and dataset         Existing tables; about 20 stocks /
                                      120,156 rows reported

  Supabase backend service            Implementation reported; re-verify
                                      current code and tests

  Five quantitative modules           Implementation reported; re-verify
                                      in browser

  Analysis API endpoints              Implementation reported

  Gemini graph insights               Local implementation and tests
                                      reported; deployment not verified

  Vite/Rolldown import fix            Fix and successful local build
                                      reported

  Brain Trade Engine real-data        Requirements defined; full
  factors                             integration not confirmed

  Stock selector reopen bug           Previously reported unresolved

  Vercel + Render deployment          Planned; end-to-end deployment
                                      verification not confirmed
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 12. Prioritised Next Steps

### Priority 1 --- Verify the current baseline

-   Inspect the current Git branch and working tree.
-   Run frontend build and TypeScript checks.
-   Start backend and frontend.
-   Verify the five analysis modules in the browser.
-   Verify Supabase connectivity and actual data retrieval.

### Priority 2 --- Complete and verify real Brain Trade Engine data

-   Audit every displayed factor for hardcoded/mock values.
-   Integrate supported Alpha Vantage news and market-data endpoints.
-   Verify ticker mapping for Indian stocks.
-   Add real timestamps, source labels, rate-limit handling, and honest
    unavailable states.
-   Confirm macro and social data sources; do not fabricate unavailable
    data.

### Priority 3 --- Validate quantitative calculations

-   Check annualisation assumptions and risk-free rate.
-   Confirm benchmark availability for beta calculations.
-   Verify volume and volatility calculations.
-   Ensure missing values are handled transparently.

### Priority 4 --- End-to-end Gemini testing

-   Verify graph-specific prompts use the correct graph data.
-   Test all supported graph types.
-   Confirm backend-only key handling.
-   Verify deployed behaviour after Render configuration.

### Priority 5 --- Resolve remaining UI issues

-   Re-test the stock selector dropdown after selecting a stock.
-   Check stale Vite processes only if the issue recurs.
-   Verify error boundaries and browser interactions.

### Priority 6 --- Deploy and document

-   Deploy frontend to Vercel and backend to Render.
-   Configure environment variables and CORS.
-   Run deployed integration tests.
-   Record actual test evidence and final modified-file list.

------------------------------------------------------------------------

## 13. Project Preservation Rules

These rules apply to all future development tasks:

1.  Do not rebuild BrainTrade AI from scratch.
2.  Do not redesign the existing frontend or change its visual style
    unless explicitly requested.
3.  Do not remove or break existing features.
4.  Do not recreate, delete, rename, or overwrite the existing Supabase
    tables.
5.  Do not hardcode API keys or expose private credentials.
6.  Do not use mock, random, fabricated, or stale values as real market
    data.
7.  Do not claim a feature or deployment is working without testing it.
8.  Inspect the current implementation before editing.
9.  Make the smallest necessary changes and reuse existing
    services/components.
10. Report exact files changed, tests run, results, and remaining
    limitations.

------------------------------------------------------------------------

## 14. Project Outcome

The intended outcome is a unified BrainTrade AI platform that connects
historical stock-market data stored in Supabase with Python-based data
processing, quantitative analysis, interactive React visualisations, and
Gemini-assisted graph interpretation. It should help users understand
historical stock performance and risk using transparent calculations and
reliable data, while preserving the existing application.

> **Documentation note:** This plan consolidates project context and
> implementation reports shared in prior conversations. Items labelled
> "reported" have not necessarily been independently re-tested in the
> current workspace. Verify the live repository, database, API
> providers, and deployment before treating those items as currently
> complete.
