# BrainTrade AI

### An AI-Assisted Stock Market Data Analytics and Intelligence Platform

BrainTrade AI is an existing stock-market analysis web application
extended with a data-analytics layer powered by historical Indian
stock-market data stored in Supabase PostgreSQL. It helps users explore
stock performance, compare securities, understand historical risk and
volatility, and interpret analytical charts through AI-assisted
explanations.

The project is developed with assistance from **IBM Bob**, which was
used to inspect the existing codebase, implement database and analytics
functionality, debug issues, and support testing.

> **Project positioning:** IBM Bob is the AI-assisted development tool
> used during implementation. This description does not imply that the
> application is an IBM-owned or IBM-sponsored product.

------------------------------------------------------------------------

## Key Features

### Supabase-powered historical data

-   Connects the backend to the existing Supabase PostgreSQL database.
-   Uses the existing `stock` and `stock_price_daily` tables.
-   Retrieves stock metadata and historical OHLCV data.
-   Supports pagination and date-range filtering for larger datasets.
-   Keeps database credentials and service-level secrets on the backend.

### Quantitative stock analysis

The dashboard includes five reported analysis modules:

1.  **Historical Performance** --- explores historical prices, returns,
    and trading-volume trends.
2.  **Risk and Return** --- presents risk and return measures, including
    annualised return, volatility, and risk-adjusted metrics.
3.  **Stock Comparison** --- compares multiple stocks over a selected
    period.
4.  **Drawdown Analysis** --- examines declines from historical peaks
    and recovery behaviour.
5.  **Volatility Analysis** --- studies historical and rolling price
    volatility.

### Gemini graph insights

-   Uses Google Gemini through the `google-genai` SDK for graph-specific
    explanations.
-   Sends analysis context to the backend insights endpoint.
-   Returns structured insight content such as summaries, observations,
    trend interpretation, and risk notes.
-   Keeps the Gemini API key on the backend.

### Existing BrainTrade AI experience

The analytics functionality extends the existing BrainTrade AI dashboard
rather than replacing the application. Existing application features and
visual design are intended to remain intact.

------------------------------------------------------------------------

## Technology Stack

  -----------------------------------------------------------------------
  Layer                               Technologies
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

  AI insights                         Google Gemini, `google-genai`

  AI-assisted development             IBM Bob

  Deployment targets                  Vercel (frontend), Render
                                      (backend), Supabase (database)
  -----------------------------------------------------------------------

Exact package versions and available scripts should be checked in the
project manifests.

------------------------------------------------------------------------

## Architecture

``` text
                 ┌──────────────────────────┐
                 │       User / Browser     │
                 └────────────┬─────────────┘
                              │
                              ▼
                 ┌──────────────────────────┐
                 │ React + TypeScript       │
                 │ Vite + Tailwind CSS      │
                 │ Dashboard & Charts      │
                 └────────────┬─────────────┘
                              │ HTTP API
                              ▼
                 ┌──────────────────────────┐
                 │ Python + FastAPI         │
                 │ Database & Analysis     │
                 │ Services                 │
                 └───────────┬──────────────┘
                             │
                  ┌──────────┴───────────┐
                  ▼                      ▼
       ┌────────────────────┐  ┌────────────────────┐
       │ Supabase           │  │ Google Gemini      │
       │ PostgreSQL         │  │ Graph Insights     │
       │ Historical Data    │  │                    │
       └────────────────────┘  └────────────────────┘
```

------------------------------------------------------------------------

## Database Overview

The application uses the existing database schema; the integration is
not intended to recreate or overwrite the tables.

### `stock`

  Column           Description
  ---------------- ---------------------
  `stock_id`       Primary key
  `symbol`         Unique stock symbol
  `company_name`   Company name
  `exchange`       Exchange
  `sector`         Sector
  `is_active`      Active-stock flag

### `stock_price_daily`

  Column                           Description
  -------------------------------- -------------------------------------------------
  `stock_id`                       Foreign key to `stock`
  `date`                           Trading date; part of the composite primary key
  `open`, `high`, `low`, `close`   Daily OHLC prices
  `volume`                         Trading volume
  `dividends`                      Dividend information
  `stock_splits`                   Stock-split information
  `is_holiday_marker`              Holiday marker
  `outlier_flag`                   Outlier marker
  `daily_return_pct`               Daily percentage return

The project plan records a dataset size of approximately **120,156
historical records across 20 Indian stocks**. Treat this as a previously
reported figure; verify the live database for the current count.

------------------------------------------------------------------------

## Reported API Endpoints

The following FastAPI routes were reported as implemented:

  ---------------------------------------------------------------------------------------------
  Method                  Endpoint                                      Purpose
  ----------------------- --------------------------------------------- -----------------------
  GET                     `/analysis/{symbol}/historical?period=1Y`     Historical performance
                                                                        data

  GET                     `/analysis/{symbol}/risk-return?period=1Y`    Risk and return metrics

  GET                     `/analysis/{symbol}/drawdown?period=3Y`       Drawdown analysis

  GET                     `/analysis/{symbol}/volatility?period=1Y`     Volatility analysis

  GET                     `/analysis/compare?symbols=A,B,C&period=1Y`   Multi-stock comparison

  POST                    `/insights/graph`                             Gemini graph-specific
                                                                        insights
  ---------------------------------------------------------------------------------------------

Check the current backend route definitions before relying on these
paths in another environment.

------------------------------------------------------------------------

## Local Development

### Prerequisites

-   Node.js and npm
-   Python 3
-   Access to the project's Supabase instance
-   Required backend and frontend environment variables

### 1. Clone the repository

``` bash
git clone <YOUR_REPOSITORY_URL>
cd brain_trade_ai
```

Replace `<YOUR_REPOSITORY_URL>` with the actual Git repository URL.

### 2. Configure environment variables

Create the required local environment files based on the project's
`.env.example` files and the variable names read by the source code.

Backend variables reported in the project include:

``` env
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key
SUPABASE_SECRET_KEY=your_supabase_secret_key

Gemini_APIKey=your_google_gemini_api_key
# Supported fallback names reported by the implementation:
# Gemini_API_Key=your_google_gemini_api_key
# GEMINI_API_KEY=your_google_gemini_api_key
```

Other market-data variables may be used by existing application modules.
Inspect the code and example environment file for their exact names
before adding them.

**Security rules** - Never commit `.env` files or API keys. - Never
expose Supabase service-role/secret credentials or the Gemini key in
frontend variables. - Keep private provider keys in the backend
environment. - Configure production secrets independently in Render; a
local `.env` file is not automatically deployed.

### 3. Start the backend

Install dependencies using the backend requirements file:

``` bash
cd backend
python -m pip install -r requirements.txt
```

Start the FastAPI application using the module and app entry point
defined by the repository. The previously used local development address
was:

``` text
http://localhost:8000
```

For example, if `main.py` exposes `app` and is the backend entry point:

``` bash
uvicorn main:app --reload
```

Run this command from the `backend` directory only if it matches the
current project structure.

### 4. Start the frontend

In a separate terminal:

``` bash
cd frontend
npm install
npm run dev
```

The previously used Vite development address was:

``` text
http://localhost:5173
```

Use the scripts in `frontend/package.json` if they differ from these
commands.

------------------------------------------------------------------------

## Testing and Verification

The project plan records the following reported development checks:

-   Supabase connectivity and historical-data retrieval checks.
-   Pagination and date-range filtering checks.
-   Analysis testing for symbols including `TCS.NS`, `RELIANCE.NS`,
    `INFY.NS`, and `HDFCBANK.NS`.
-   Python compilation checks for the Gemini insights implementation.
-   Local Gemini SDK and selected graph-insight endpoint tests.
-   Frontend production build and TypeScript checks following a Vite
    8/Rolldown type-import fix.

These are historical implementation reports, not a guarantee that the
current branch or deployed application has passed every test. Re-run the
checks after pulling the latest code.

### Important known verification items

-   Verify all five analysis modules in the browser, not only through a
    successful build.
-   Verify Gemini graph insights against the currently deployed backend.
-   Verify all Brain Trade Engine data factors use genuine, timestamped
    provider data or transparent calculations. Do not display hardcoded
    or simulated values as live data.
-   Verify the stock selector can be reopened after selecting a stock;
    this issue was previously reported as unresolved.
-   Verify the deployed Vercel frontend communicates with the Render
    backend correctly.

------------------------------------------------------------------------

## Deployment Targets

  Component   Target
  ----------- ---------------------
  Frontend    Vercel
  Backend     Render
  Database    Supabase PostgreSQL

Before deployment: 1. Configure the frontend API base URL to use the
deployed backend URL, not `localhost`. 2. Configure backend CORS to
allow the deployed frontend origin. 3. Add backend secrets to the Render
service environment. 4. Confirm dependencies are installed from
`backend/requirements.txt`. 5. Test backend health, database access,
analytics endpoints, and Gemini insights from the deployed application.
6. Review logs for errors without exposing credentials.

The project plan identifies these deployment targets; end-to-end
production verification was not confirmed there.

------------------------------------------------------------------------

## Development with IBM Bob

IBM Bob was used to assist with: - Understanding and auditing the
existing project architecture. - Integrating the existing Supabase
database. - Building reusable backend database services. - Implementing
quantitative-analysis APIs and frontend panels. - Integrating
Gemini-powered graph explanations. - Debugging the Vite 8/Rolldown
missing-export build failure. - Running implementation and integration
checks.

The main development principle is to **extend the existing BrainTrade AI
project without unnecessarily restructuring it or breaking existing
functionality**.

------------------------------------------------------------------------

## Project Documentation

-   [`PLAN.md`](PLAN.md) --- detailed project plan, implementation
    context, reported status, testing criteria, and next steps.

------------------------------------------------------------------------

## Project Status

BrainTrade AI has an existing implementation of the Supabase integration
and five quantitative-analysis modules reported in the project plan.
Gemini graph insights and the Vite build fix also have local
implementation/test results reported. Some browser workflows and
production deployment checks remain subject to verification.

For the most accurate current status, inspect the latest source code,
run the application, and execute the relevant tests.

------------------------------------------------------------------------

## License

No license information was provided in the project source material. Add
a `LICENSE` file and update this section if the project is to be
distributed publicly.
