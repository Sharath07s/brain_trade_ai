# BrainTrade AI — Complete Technical Analysis & Project Documentation

> **Document Purpose:** Central technical knowledge base and developer/AI handover reference for **BrainTrade AI**, verified directly against the repository source files, configurations, and runtime checks.
> **Analysis Date:** 2026-12-03
> **Project Root:** `/Users/sharathhn/brain_trade_ai`

---

## 1. Project Overview

- **Project Name:** BrainTrade AI (`BrainTrade.AI`)
- **Project Purpose:** An AI-assisted financial market intelligence and stock analytics web platform combining live market quotes, historical OHLCV charting, financial news sentiment, Reddit social sentiment, global macro cues, and explainable directional predictions.
- **Problem Statement:** Retail traders and investors face fragmented market feeds, slow interpretation of breaking news/social sentiment, and opaque "black-box" price predictions. BrainTrade AI aggregates technicals, macro cues, news, and social feeds into a single dark-themed dashboard with human-readable factor breakdowns.
- **Main Objectives:**
  - Provide real-time and historical candlestick + volume charts for Indian (NSE/BSE) and global (US/international) equities and indices.
  - Resolve NSE stock symbols seamlessly without requiring users to type `.NS` suffixes.
  - Compute transparent, rule-weighted bullish/bearish market predictions (`UP`, `DOWN`, `SIDEWAYS`) with `STRONG BUY`/`BUY`/`HOLD`/`SELL`/`STRONG SELL` signals and SHAP-style feature attributions.
  - Surface aggregated news intelligence, live alerts across a curated Indian stock watchlist, and an expandable intraday index terminal.
- **Target Users:** Retail equity traders (especially Indian NSE/BSE and US market followers), financial researchers, and hackathon/portfolio reviewers exploring explainable market analytics.
- **Major Functionalities:**
  - Global + NSE equity search autocomplete (`/search`).
  - Stock/Index Dashboard with TradingView Lightweight Charts, company overview, mixed Intel Feed (Reddit + macro news), market mood badge, optional live WebSocket/simulated tick mode, and BrainTrade Engine predictions (`/dashboard/:symbol`).
  - Expandable Intraday Terminal for Indian benchmark indices with BrainTrade Engine deep-dive modal (`IntradayPanel` + `BrainTradeEngineModal` + `DisclaimerModal`).
  - Markets overview with live Indian indices, top Indian growth stocks, and a static sector heatmap (`/markets`).
  - Market Intelligence news aggregator with sentiment tabs, search, and high-impact toggle (`/news`).
  - AI Alerts Strategy page running concurrent predictions on an 8-stock NSE watchlist (`/alerts`).
  - Preferences/Settings UI (`/settings` — currently local component state only).
- **Current Development Status:** **Active prototype / beta (`v2.1.0-beta` in UI sidebar).** Core dashboard, search, markets, news, alerts, and prediction pipelines run locally in dev mode; however, authentication, database persistence, WebSocket backend streaming, Settings persistence, and production TypeScript build (`tsc -b`) are incomplete or disconnected.

---

## 2. Technology Stack

| Layer | Technology | Purpose | Where Used |
|---|---|---|---|
| **Frontend Framework** | React `^19.2.4` + TypeScript `~6.0.2` | SPA UI rendering and static typing | `frontend/src/**` |
| **Build / Dev Server** | Vite `^8.0.4` (`@vitejs/plugin-react` `^6.0.1`) | Fast HMR dev server & bundler | `frontend/package.json`, `frontend/vite.config.ts` |
| **Routing** | `react-router-dom` `^7.14.0` | Client-side navigation & URL params | `frontend/src/App.tsx`, `Sidebar.tsx`, `MobileNav.tsx`, `Topbar.tsx`, `Markets.tsx`, `Alerts.tsx` |
| **Styling** | Tailwind CSS `^3.4.19`, PostCSS `^8.5.8`, Autoprefixer `^10.4.27` | Utility-first dark glassmorphism UI | `frontend/tailwind.config.js`, `frontend/postcss.config.js`, `frontend/src/index.css` |
| **Animations** | Framer Motion `^12.38.0` | Transitions, modal animations, progress bars | `Dashboard.tsx`, `Markets.tsx`, `News.tsx`, `Alerts.tsx`, `BrainTradeEngineModal.tsx`, `DisclaimerModal.tsx`, `Sidebar.tsx` |
| **Charts** | `lightweight-charts` `^4.1.1` | Interactive candlestick + volume overlay charts | `frontend/src/components/TradingViewChart.tsx` |
| **Sparklines** | `recharts` `^3.8.1` | Area sparklines on index/growth cards | `frontend/src/pages/Markets.tsx` |
| **Icons** | `lucide-react` `^1.7.0` | Vector UI icons | All pages & layout components |
| **Linting** | ESLint `^9.39.4` + `typescript-eslint` `^8.58.0` | Static code quality checks | `frontend/eslint.config.js` |
| **Backend Framework** | FastAPI `0.136.3` + Uvicorn `0.49.0` (Python `3.13.7`) | REST API server & ASGI runtime | `backend/main.py`, `backend/routers/*.py` |
| **Data Validation** | Pydantic (installed with FastAPI) | Request/response schemas (used in `auth.py`) | `backend/routers/auth.py` |
| **Market Data** | `yfinance` `1.3.0` + `requests` | Real-time/historical quotes, indices, global macro, Yahoo autocomplete | `backend/services/stock_data.py`, `global_data.py`, `news_data.py`, `search_data.py` |
| **NLP / Sentiment** | `textblob` | Polarity scoring for news headlines & Reddit posts | `backend/services/news_data.py`, `social_data.py` |
| **LLM Integration** | `groq` (`llama3-8b-8192`) | Optional macro catalyst extraction (falls back to heuristics) | `backend/services/smart_sentiment.py` |
| **Social Scraping** | `praw` | Optional Reddit search (`r/stocks+wallstreetbets+investing`) | `backend/services/social_data.py` |
| **Database / Auth SDK** | `supabase` + PostgreSQL (`schema.sql`) | Client initialized if configured; **tables not queried yet** | `backend/database/supabase_client.py`, `backend/routers/auth.py`, `schema.sql` |
| **Auth Tokens** | `PyJWT` (`import jwt`) | HS256 JWT generation in unmounted `auth.py` | `backend/routers/auth.py` |
| **Config Loading** | `python-dotenv` | Loads `.env` variables in backend | `backend/database/supabase_client.py`, `backend/services/stock_data.py` |
| **Deployment** | `NOT IMPLEMENTED` (README mentions Render for backend) | No `Dockerfile`, `render.yaml`, `Procfile`, or CI/CD present | `README.md` only |

---

## 3. Complete Project Folder Structure

```text
brain_trade_ai/
├── .env                          # Local environment secrets (not committed; present locally)
├── .env.example                  # Template listing expected API/DB env variable names
├── .gitignore                    # Ignores .env, .env.*, .DS_Store, node_modules/, __pycache__/, venv/
├── PROJECT_ANALYSIS.md           # This technical documentation file
├── README.md                     # Project overview, setup instructions, architecture diagram
├── schema.sql                    # PostgreSQL/Supabase DDL for stocks, prices, news, social, predictions
├── test.py                       # Ad-hoc script calling fetch_stock_data("PAYTM.NS") (broken import)
├── test_api.py                   # Ad-hoc script testing external market APIs (contains hardcoded key)
├── backend/
│   ├── backend.log               # Historical Uvicorn access/reload log (~104 KB)
│   ├── main.py                   # FastAPI app entry point, CORS setup, router registration
│   ├── requirements.txt          # Python dependency list (includes several unused ML/DB packages)
│   ├── test_yf.py                # Quick script checking yfinance index/stock history
│   ├── data/
│   │   └── nse_stocks.json       # 2,132 NSE EQ-series stocks (symbol, name, exchange, isin, type)
│   ├── database/
│   │   └── supabase_client.py    # Supabase client factory with mock DB fallback
│   ├── routers/
│   │   ├── auth.py               # /register & /login endpoints (UNMOUNTED in main.py)
│   │   ├── news.py               # GET /news/general and GET /news/{symbol}
│   │   ├── predict.py            # GET /predict/alerts and GET /predict/{symbol}
│   │   ├── search.py             # GET /search/?q=...
│   │   ├── sentiment.py          # GET /sentiment/{symbol}
│   │   ├── social.py             # GET /social/social-feed/{symbol} and GET /social/{symbol}
│   │   └── stock.py              # GET /stock/indian-growth, /movers, /indices, /{symbol}
│   ├── scripts/
│   │   └── generate_nse_data.py  # Offline CSV-to-JSON generator for backend/data/nse_stocks.json
│   └── services/
│       ├── ai_engine.py          # BrainTrade AI Engine v3 deterministic weighted scoring + technicals
│       ├── global_data.py        # Live global macro fetcher (NASDAQ, S&P500, DOW, Nikkei, USD/INR, Crude, Gold, US10Y, VIX)
│       ├── macro_news.py         # NewsAPI -> GNews -> deterministic mock fallback news fetcher
│       ├── news_data.py          # yfinance news + TextBlob sentiment + general market news aggregator
│       ├── search_data.py        # Yahoo Finance autocomplete API wrapper prioritizing .NS/.BO
│       ├── smart_sentiment.py    # Groq LLM macro factor analyzer with deterministic fallback
│       ├── social_data.py        # Reddit (PRAW) + TextBlob sentiment with mock post fallback
│       ├── stock_data.py         # yfinance quotes/OHLCV/indices/growth stocks + Alpha Vantage movers + TTL cache
│       ├── symbol_resolver.py    # O(1) NSE symbol resolver appending .NS when appropriate
│       └── websocket_manager.py  # WebSocket ConnectionManager (UNUSED; no WS route mounted)
└── frontend/
    ├── .env                      # Local frontend env (contains VITE_TWELVE_DATA_API_KEY)
    ├── Project_Analysis.md       # Separate document describing a proposed Equity Analysis extension
    ├── README.md                 # Default Vite + React + TS template README
    ├── eslint.config.js          # ESLint flat config (TS, react-hooks, react-refresh)
    ├── index.html                # HTML shell (<title>frontend</title>)
    ├── package.json              # NPM scripts (dev, build, lint, preview) and dependencies
    ├── package-lock.json         # Lockfile
    ├── postcss.config.js         # Tailwind + Autoprefixer plugins
    ├── tailwind.config.js        # Custom dark theme colors, Inter font, class darkMode
    ├── tsconfig.json             # Project references root config
    ├── tsconfig.app.json         # Strict TS config for src/ (noUnusedLocals/Parameters enabled)
    ├── tsconfig.node.json        # TS config for vite.config.ts
    ├── vite.config.ts            # Vite config with @vitejs/plugin-react
    ├── public/                   # Static assets: logo.png, engine-logo.svg, engine-logo.png, favicon.svg, icons.svg
    └── src/
        ├── App.css               # Leftover Vite template CSS (unused)
        ├── App.tsx               # React Router routes wrapped in GlobalProvider
        ├── index.css             # Inter Google Font import, Tailwind layers, .glass utility, logo aura CSS
        ├── main.tsx              # React DOM root mount
        ├── assets/               # Template/visual assets: hero.png, react.svg, vite.svg
        ├── components/
        │   ├── BrainTradeEngineModal.tsx  # Full AI prediction modal with disclaimer gate & auto-refresh
        │   ├── DisclaimerModal.tsx        # Legal warning modal used by IntradayPanel
        │   ├── IntradayPanel.tsx          # Collapsible intraday index terminal + chart + BrainTrade Engine trigger
        │   ├── MobileNav.tsx              # Fixed bottom navigation bar for <md screens
        │   ├── Sidebar.tsx                # Fixed left navigation sidebar for >=md screens
        │   ├── Topbar.tsx                 # Sticky header with debounced global/NSE autocomplete search
        │   └── TradingViewChart.tsx       # Lightweight Charts candlestick + volume histogram wrapper
        ├── context/
        │   └── GlobalContext.tsx          # React Context storing { symbol, setSymbol, theme, setTheme }
        ├── layout/
        │   └── Layout.tsx                 # App shell (Sidebar + Topbar + Outlet + MobileNav)
        ├── pages/
        │   ├── Alerts.tsx                 # Live AI alerts across 8 NSE stocks with filters & expandable reasoning
        │   ├── Dashboard.tsx              # Main equity view: IntradayPanel, quote, chart, Intel Feed, overview, Engine card
        │   ├── Login.tsx                  # Auth form UI (UNROUTED and broken against GlobalContext)
        │   ├── Markets.tsx                # Indian benchmark indices, top growth stocks, static sector heatmap
        │   ├── News.tsx                   # Market Intelligence feed with search, sentiment tabs, impact toggle
        │   └── Settings.tsx               # Preferences UI (theme toggle, mock watchlist/API key inputs)
        └── services/
            └── api.ts                     # Fetch client targeting http://localhost:8000
```

---

## 4. System Architecture

### Overall Architecture
BrainTrade AI follows a **decoupled client-server architecture**:
- **Frontend SPA (Vite + React + TypeScript)** runs on `http://localhost:5173` and issues REST `fetch()` calls directly to `http://localhost:8000` (defined in `frontend/src/services/api.ts`). When Live Stream mode is toggled on during NSE market hours, `Dashboard.tsx` also attempts a direct browser-to-TwelveData WebSocket connection (`wss://ws.twelvedata.com/v1/quotes/price`) alongside a client-side fallback price-wiggle interval.
- **Backend REST API (FastAPI + Uvicorn)** runs on `http://127.0.0.1:8000` (accessible via `http://localhost:8000`) with CORS allowing `http://localhost:5173` and `http://127.0.0.1:5173`. It orchestrates live data retrieval from Yahoo Finance (`yfinance` + `query2.finance.yahoo.com`), optional external APIs (NewsAPI, GNews, Reddit PRAW, Groq, Alpha Vantage), in-memory TTL caches (`threading.Lock`), and the deterministic `ai_engine.py` v3 scoring pipeline.
- **Database Layer (Supabase / PostgreSQL):** Defined in `schema.sql` and initialized in `backend/database/supabase_client.py`, but **no operational endpoints currently read from or write to Supabase tables**.

```mermaid
flowchart LR
    Browser["React SPA (Vite :5173)"]
    API["FastAPI Backend (:8000)"]
    YF["Yahoo Finance (yfinance & query2 search)"]
    GlobalMacro["Yahoo Finance Macro (^IXIC, ^GSPC, USDINR=X, CL=F, ^TNX, ^VIX)"]
    NewsAPIs["NewsAPI / GNews (optional)"]
    Reddit["Reddit PRAW (optional)"]
    Groq["Groq LLM llama3-8b-8192 (optional)"]
    AV["Alpha Vantage TOP_GAINERS_LOSERS"]
    TD["Twelve Data WebSocket (wss://ws.twelvedata.com)"]
    Supa["Supabase PostgreSQL (schema defined, unused at runtime)"]

    Browser -- "HTTP REST (fetch)" --> API
    Browser -. "WSS (optional Live Mode)" .-> TD
    API --> YF
    API --> GlobalMacro
    API -.-> NewsAPIs
    API -.-> Reddit
    API -.-> Groq
    API -.-> AV
    API -. "Initialized only" .-> Supa
```

### Request-Response Lifecycle
1. User navigates to `/dashboard/:symbol` (default redirects `/` -> `/dashboard/TSLA`).
2. `Dashboard.tsx` maps index aliases (`NIFTY_50` -> `^NSEI`, etc.) and dispatches 5 concurrent `fetch()` requests to FastAPI (`getPrediction`, `getStock`, `getSentiment`, `getNews`, `getSocialFeed`).
3. FastAPI routes normalize symbols to uppercase, resolve NSE tickers via `symbol_resolver.py` (appending `.NS` if present in `backend/data/nse_stocks.json`), check thread-safe in-memory TTL caches, fetch missing data from `yfinance` / external APIs (or deterministic fallbacks), compute indicators and prediction scores, and return JSON.
4. React renders candlestick/volume charts via `TradingViewChart.tsx`, Intel Feed items, Company Overview fundamentals, and the BrainTrade Engine confidence ring + explanations.

---

## 5. Frontend Technical Analysis

- **Entry Point:** `frontend/index.html` -> `frontend/src/main.tsx` -> `frontend/src/App.tsx`.
- **Routing (`frontend/src/App.tsx`):**
  - `/` -> Redirects to `/dashboard/TSLA`
  - `/dashboard` -> Redirects to `/dashboard/TSLA`
  - `/dashboard/:symbol` -> `Dashboard`
  - `/markets` -> `Markets`
  - `/news` -> `News` (`NewsSentimentDashboard`)
  - `/alerts` -> `Alerts`
  - `/settings` -> `Settings`
  - **Unrouted page:** `frontend/src/pages/Login.tsx` exists on disk but has no `<Route>` in `App.tsx`.
- **Layout Structure (`frontend/src/layout/Layout.tsx`):**
  - Fixed desktop/tablet `Sidebar` (`w-20` on `md`, `lg:w-64` on `lg`, hidden on mobile `<md`).
  - Sticky `Topbar` (`h-20`, glassmorphic).
  - Scrollable `<main>` container (`max-w-7xl mx-auto`, `pb-24 md:pb-10` to clear `MobileNav`).
  - Fixed bottom `MobileNav` (`md:hidden`).
- **State Management:**
  - `GlobalContext` (`frontend/src/context/GlobalContext.tsx`) manages `{ symbol, setSymbol, theme, setTheme }` with defaults `symbol = 'TSLA'` and `theme = 'dark'`.
  - All API data, loading states, filters, and modal states are managed locally per page/component via `useState` and `useEffect`.
  - Persistence in browser: `localStorage.getItem('brainTradeDisclaimerAccepted')` in `BrainTradeEngineModal.tsx`.
- **API Integration (`frontend/src/services/api.ts`):**
  - Hardcoded `const API_BASE = "http://localhost:8000";`.
  - Exports 10 async helper functions (`getPrediction`, `getStock`, `getSentiment`, `getNews`, `getGeneralNews`, `getAlerts`, `searchStocks`, `getMarketIndices`, `getIndianGrowthStocks`, `getSocialFeed`).
  - `getMarketMovers` (`/stock/movers`) has **no** frontend client function.
- **Forms & Validation:**
  - `Topbar.tsx`: Debounced (`300ms`) autocomplete search input with keyboard navigation (`ArrowDown`, `ArrowUp`, `Enter`, `Escape`) and click-outside dismissal. Hidden on `<md` screens (`hidden md:block`).
  - `News.tsx` & `Alerts.tsx`: Client-side text filter inputs.
  - `Settings.tsx`: Controlled inputs for `apiKey` (password) and `preferredStocks` (no submit handler or persistence).
  - `Login.tsx` (unrouted): HTML5 `required` + `type="email"` / `type="password"` inputs posting to `http://localhost:8000/auth/login` or `/auth/register`.
- **Authentication-Related UI:** Non-functional / disconnected. `Topbar.tsx` renders a static `<User />` icon button with no click handler; `Login.tsx` is unrouted and calls `useGlobalContext().login`, which does not exist on `GlobalContextType`.
- **Styling & Responsive Design:**
  - Tailwind CSS v3 custom palette (`tailwind.config.js`): `background: #0a0a0f`, `panel: #13141f`, `accent: #00f0ff`, `bullish: #00ff88`, `bearish: #ff3366`, `neutral: #8892b0`.
  - Custom `.glass` utility and `.bt-engine-logo-wrap` pulse/conic-gradient animations in `frontend/src/index.css`.
  - Responsive breakpoints: `Sidebar` collapses to icon rail at `md` and expands at `lg`; `MobileNav` handles `<md`; `Dashboard`, `Markets`, `Settings` switch between 1-column mobile and 2–3-column `md`/`lg` grids. Note: `.hide-scrollbar` class is referenced in `IntradayPanel.tsx`, `Markets.tsx`, and `BrainTradeEngineModal.tsx`, though no `.hide-scrollbar` utility is defined in `index.css` or `tailwind.config.js`.

---

## 6. Backend Technical Analysis

- **Entry Point (`backend/main.py`):** Instantiates `FastAPI(title="BrainTrade AI API", description="Real-time AI Trading Intelligence")`, configures `CORSMiddleware` (`allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"]`, `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`), and mounts 6 routers: `stock`, `news`, `social`, `sentiment`, `predict`, `search`.
- **Authentication & Authorization:** **NOT IMPLEMENTED in active app.** `backend/routers/auth.py` is **not** imported or mounted in `main.py`, and none of the mounted routers enforce auth or JWT validation.
- **Caching & Concurrency:**
  - `stock_data.py`: Thread-safe `_stock_cache` (`CACHE_TTL = 5s` for quotes, `10s` for indices, `15s` for Indian growth stocks, `300s` for Alpha Vantage movers).
  - `news_data.py`: Thread-safe `_news_cache` (`CACHE_TTL = 300s`).
  - `global_data.py`: Thread-safe `_global_cache` (`GLOBAL_CACHE_TTL = 30s`).
  - `predict.py`: Uses `concurrent.futures.ThreadPoolExecutor(max_workers=4)` for `/predict/alerts`.
- **Background Jobs:** None active. `backend/services/websocket_manager.py` defines an `asyncio` polling `ConnectionManager` (5s interval), but no WebSocket route exists to invoke it.

### Complete API Endpoint Inventory

| HTTP Method | Endpoint | Purpose | Request Params / Body | Auth | Response Structure | Source File |
|---|---|---|---|---|---|---|
| `GET` | `/` | Health/welcome check | None | None | `{"message": "Welcome to BrainTrade AI backend!"}` | `backend/main.py` |
| `GET` | `/stock/indian-growth` | Top 8 Indian growth stocks from 20-stock NSE universe | None | None | `{"top_growth": [{sym, name, price, change, change_amount, change_percentage, vol, trend, tag}], "all_evaluated": int}` or `{"error": str}` | `backend/routers/stock.py` |
| `GET` | `/stock/movers` | US top gainers, losers, most active via Alpha Vantage | None | None | `{"top_gainers": [], "top_losers": [], "most_actively_traded": []}` or `{"error": str}` | `backend/routers/stock.py` |
| `GET` | `/stock/indices` | Live Indian indices (`^NSEI`, `^BSESN`, `^NSEBANK`, `^CNXIT`, `^CNXAUTO`, `^CNXFMCG`) + market open status | None | None | `{"market_status": "OPEN"\|"CLOSED"\|"UNKNOWN", "indices": [{id, symbol, name, price, change, change_percent}]}` | `backend/routers/stock.py` |
| `GET` | `/stock/{symbol:path}` | Real-time quote, fundamentals, and OHLCV chart history | Query: `timeframe` (`1D`, `5D`, `1M`, `1m`, `5m`, `15m`; default `1M`) | None | `{symbol, yahoo_symbol, name, current_price, open, high, low, volume, market_cap, pe_ratio, 52_week_high, 52_week_low, sector, industry, currency, exchange, history: [{time, open, high, low, close, volume}]}` or `{"error": str}` | `backend/routers/stock.py` |
| `GET` | `/news/general` | Aggregated, categorized, deduplicated news across 8 NSE stocks (max 20) | None | None | `{"news": [{title, source, url, sentiment_score, sentiment_label, created_at, related_symbol, impact, category, ai_insight}]}` | `backend/routers/news.py` |
| `GET` | `/news/{symbol:path}` | Up to 5 Yahoo Finance news items with TextBlob sentiment | Path: `symbol` | None | `{"symbol": str, "news": [{title, source, url, sentiment_score, sentiment_label, created_at}]}` | `backend/routers/news.py` |
| `GET` | `/social/social-feed/{symbol:path}` | Combined Reddit posts + macro news sorted descending by `published_at` | Path: `symbol` | None | `{"symbol": str, "feed": [{type, title, text, sentiment_label?, source?, url, published_at}]}` | `backend/routers/social.py` |
| `GET` | `/social/{symbol:path}` | Reddit sentiment posts (PRAW or mock fallback) | Path: `symbol` | None | `{"symbol": str, "social": [{platform, title, text, sentiment_score, sentiment_label, upvote_ratio, score, url, created_at}]}` | `backend/routers/social.py` |
| `GET` | `/sentiment/{symbol:path}` | Combined news + social sentiment average & Bullish/Bearish/Neutral label | Path: `symbol` | None | `{"symbol": str, "overall_sentiment_score": float, "overall_sentiment_label": str, "news_avg": float, "social_avg": float}` | `backend/routers/sentiment.py` |
| `GET` | `/predict/alerts` | Concurrent AI predictions formatted as alerts for 8 NSE watchlist stocks | None | None | `{"alerts": [{id, type, symbol, stock_name, header, time, confidence, reason, price, price_change_pct, trade_signal, prediction, news, tags}], "watchlist": [...]}` | `backend/routers/predict.py` |
| `GET` | `/predict/{symbol:path}` | Full AI Engine v3 prediction + technicals + SHAP-style features + macro catalysts | Path: `symbol` | None | `{symbol, asset_class, prediction, trade_signal, risk_profile, confidence, bull_confidence, bear_confidence, score_internal, shap_features, technical_indicators, weights_used, explanations, macro_factors}` | `backend/routers/predict.py` |
| `GET` | `/search/` | Stock/ETF/Index autocomplete via Yahoo Finance search API | Query: `q` (`min_length=1`) | None | `{"query": str, "results": [{symbol, name, exchange, type}]}` | `backend/routers/search.py` |
| `POST` *(UNMOUNTED)* | `/register` (called as `/auth/register` in `Login.tsx`) | User signup via Supabase Auth (or mock bypass) | JSON: `{email, password}` | None | `{access_token, token_type: "bearer", user: {id, email}}` | `backend/routers/auth.py` |
| `POST` *(UNMOUNTED)* | `/login` (called as `/auth/login` in `Login.tsx`) | User signin via Supabase Auth (or mock bypass) | JSON: `{email, password}` | None | `{access_token, token_type: "bearer", user: {id, email}}` | `backend/routers/auth.py` |

---

## 7. Database Analysis

- **Database Type:** PostgreSQL (via Supabase), defined in `schema.sql`.
- **Configuration (`backend/database/supabase_client.py`):**
  - Reads `SUPABASE_URL` (default `"https://mock.supabase.co"`) and `SUPABASE_KEY` (default `"mock_key"`).
  - Note: `.env.example` specifies `SUPABASE_ANON_KEY`, whereas `supabase_client.py` reads `SUPABASE_KEY`.
  - When real credentials are present in `.env`, `create_client(SUPABASE_URL, SUPABASE_KEY)` initializes `supabase`; otherwise `supabase` remains `None` (mock DB mode).
- **Runtime Database Operations:** **NONE.** No router or service executes `.table(...).select(...)` or `.insert(...)` against `stocks`, `prices`, `news`, `social`, or `predictions`. Only `backend/routers/auth.py` (unmounted) references `supabase.auth`.

### Schema Definition (`schema.sql`)

```mermaid
erDiagram
    STOCKS ||--o{ PRICES : "stock_id -> id (ON DELETE CASCADE)"
    STOCKS {
        UUID id PK
        VARCHAR_10 symbol UK "NOT NULL"
        VARCHAR_255 name "NOT NULL"
        TIMESTAMPTZ created_at
    }
    PRICES {
        UUID id PK
        UUID stock_id FK
        VARCHAR_10 symbol "NOT NULL"
        TIMESTAMPTZ timestamp "NOT NULL"
        DECIMAL_10_4 open
        DECIMAL_10_4 high
        DECIMAL_10_4 low
        DECIMAL_10_4 close
        BIGINT volume
    }
    NEWS {
        UUID id PK
        VARCHAR_10 stock "NOT NULL"
        TEXT title "NOT NULL"
        VARCHAR_255 source
        TEXT url
        DECIMAL_5_4 sentiment_score
        VARCHAR_50 sentiment_label
        TIMESTAMPTZ created_at
    }
    SOCIAL {
        UUID id PK
        VARCHAR_10 stock "NOT NULL"
        VARCHAR_50 platform "DEFAULT reddit"
        TEXT text "NOT NULL"
        DECIMAL_5_4 sentiment_score
        VARCHAR_50 sentiment_label
        TIMESTAMPTZ created_at
    }
    PREDICTIONS {
        UUID id PK
        VARCHAR_10 stock "NOT NULL"
        VARCHAR_50 prediction "NOT NULL"
        DECIMAL_5_4 confidence "NOT NULL"
        JSONB reasons "NOT NULL"
        TIMESTAMPTZ created_at
    }
```

- **Constraints & Indexes:**
  - `uuid-ossp` extension enabled; all 5 tables use `UUID PRIMARY KEY DEFAULT uuid_generate_v4()`.
  - `stocks.symbol` is `UNIQUE NOT NULL`.
  - `prices` has `UNIQUE(stock_id, timestamp)` and `ON DELETE CASCADE` on `stock_id`.
  - No secondary indexes beyond primary/unique constraints are defined.
  - Note: `VARCHAR(10)` on `symbol` / `stock` is too short for many NSE symbols with `.NS` (e.g., `BAJFINANCE.NS` is 13 chars, `TATAMOTORS.NS` is 13 chars) if rows are inserted later.

---

## 8. Authentication & Security

- **Login & Registration:** `NOT IMPLEMENTED` in active runtime. `backend/routers/auth.py` and `frontend/src/pages/Login.tsx` exist as incomplete artifacts:
  - `auth.py` is not included in `backend/main.py`.
  - `Login.tsx` posts to `http://localhost:8000/auth/login` and `/auth/register`, whereas `auth.py` has no `/auth` prefix unless mounted with `prefix="/auth"`.
  - `Login.tsx` calls `login()` from `useGlobalContext()`, which is undefined.
- **OAuth / RBAC / Session Management:** `NOT IMPLEMENTED`.
- **JWT Implementation:** `backend/routers/auth.py` contains `create_access_token()` using HS256 and `JWT_SECRET` (with hardcoded fallback `"super-secret-braintrade-key-321-change-me"`), 7-day expiry, and `datetime.utcnow()` (deprecated in Python 3.12+). No JWT verification dependency (`get_current_user`) exists anywhere.
- **CORS (`backend/main.py`):** Restricts origins to `http://localhost:5173` and `http://127.0.0.1:5173`, with `allow_credentials=True` and wildcard methods/headers.
- **Security Findings / Risks:**
  1. **Hardcoded API Key in `test_api.py`:** Line 5 of `/Users/sharathhn/brain_trade_ai/test_api.py` contains a hardcoded API key literal committed in the repository.
  2. **Frontend Bundle Key Exposure (`VITE_TWELVE_DATA_API_KEY`):** `Dashboard.tsx` reads `import.meta.env.VITE_TWELVE_DATA_API_KEY` directly in browser code to open `wss://ws.twelvedata.com/v1/quotes/price?apikey=...`. Any `VITE_*` variable is embedded into built frontend JavaScript bundles.
  3. **Unsafe `auth.py` Bypass Check:** `if "mock.supabase.co" in os.getenv("SUPABASE_URL", "")` evaluates to `False` when `SUPABASE_URL` is unset, which would call `None.auth` if `auth.py` were mounted without Supabase credentials.
  4. **XSS Risk via `dangerouslySetInnerHTML` / `innerHTML`:** `TradingViewChart.tsx` line 134 uses `tooltipRef.current.innerHTML = ...` with formatted numeric strings and dates (low risk currently since inputs are numeric/time, but `textContent`/DOM nodes are safer).
  5. **Unauthenticated Open Endpoints:** All REST endpoints including `/predict/alerts` (which spawns 4 worker threads fetching external data) and `/stock/movers` (which consumes paid/quota-limited Alpha Vantage calls) have no rate limiting or authentication.

---

## 9. External APIs & Integrations

| Service | Purpose | Integration Location | Endpoints / Methods Used | Auth Method & Env Vars | Data & Processing | Error Handling & Fallbacks | Status |
|---|---|---|---|---|---|---|---|
| **Yahoo Finance (`yfinance`)** | Quotes, OHLCV, fundamentals, Indian indices, Indian growth stocks, news, global macro | `backend/services/stock_data.py`, `news_data.py`, `global_data.py` | `yf.Ticker(...)`, `yf.Tickers(...)`, `.history()`, `.info`, `.fast_info`, `.news` | None (public scraping/API) | Extracts OHLCV, P/E, market cap, 52W range, sector, headlines, global macro `%` changes | Returns `{"error": ...}` or `[]`; `news_data.py` falls back to 1 mock item if `.news` empty | **Working** (note: `.news` schema mismatch risk in `yfinance 1.3.0`) |
| **Yahoo Finance Autocomplete** | Global & Indian equity/ETF/index search | `backend/services/search_data.py` | `GET https://query2.finance.yahoo.com/v1/finance/search` | `User-Agent` header; no key | Filters `EQUITY`, `ETF`, `INDEX`; sorts `.NS`/`.BO` first | Catches exceptions, logs, returns `[]` | **Working** |
| **Alpha Vantage** | US top gainers, losers, most active (`TOP_GAINERS_LOSERS`) | `backend/services/stock_data.py` (`get_market_movers`) | `GET https://www.alphavantage.co/query?function=TOP_GAINERS_LOSERS` | Query param `apikey`; `ALPHA_VANTAGE_API_KEY` | Cached 300s; returns top 20 gainers/losers/active | Checks `"rate limit"` in `Information` field; returns `{"error": ...}` | **Key verified & working** (25 req/day, 1 req/sec free limit; **not called by frontend**) |
| **Twelve Data** | Client-side real-time price WebSocket stream | `frontend/src/pages/Dashboard.tsx` | `wss://ws.twelvedata.com/v1/quotes/price?apikey=...` | Query param `apikey`; `VITE_TWELVE_DATA_API_KEY` | Subscribes to `stock.symbol`, updates price & `TradingViewChart` | Warns if key missing; runs local random-walk fallback in parallel when `isLiveMode && isMarketOpen` | **Key verified via REST** (`/price`, `/time_series` 1day & 1min); browser WS only activates during NSE market hours |
| **NewsAPI** | Macro news articles for symbol | `backend/services/macro_news.py` | `GET https://newsapi.org/v2/everything` | Query param `apiKey`; `NEWS_API_KEY` | Fetches up to 10 articles from last 3 days | Falls back to GNews, then deterministic mock headlines | **Optional / Unconfigured** (fallback active) |
| **GNews** | Secondary macro news fallback | `backend/services/macro_news.py` | `GET https://gnews.io/api/v4/search` | Query param `apikey`; `GNEWS_API_KEY` | Fetches up to 10 English articles | Falls back to deterministic mock headlines | **Optional / Unconfigured** (fallback active) |
| **Reddit (`praw`)** | Retail social posts & sentiment | `backend/services/social_data.py` | `subreddit("stocks+wallstreetbets+investing").search(...)` | OAuth client credentials; `REDDIT_CLIENT_ID`, `REDDIT_SECRET`, `REDDIT_USER_AGENT` | Scores title+snippet via `TextBlob` polarity | Falls back to 5 symbol-hashed mock Reddit posts | **Optional / Unconfigured** (fallback active) |
| **Groq** | LLM macro sentiment & 3 catalysts | `backend/services/smart_sentiment.py` | `client.chat.completions.create(model="llama3-8b-8192")` | Bearer API key; `GROQ_API_KEY` | Prompts LLM for strict JSON `{macro_sentiment_score, macro_catalysts}` | Falls back to `_mock_macro_analysis` | **Optional / Unconfigured** (fallback active; `predict.py` prefers `global_data.py` over `macro_insights`) |
| **Supabase** | Auth & PostgreSQL storage | `backend/database/supabase_client.py`, `backend/routers/auth.py` | `create_client(...)`, `supabase.auth.*` | `SUPABASE_URL`, `SUPABASE_KEY` (`.env.example` says `SUPABASE_ANON_KEY`) | Initializes client on startup | Mock DB mode if URL/key missing | **Configured in `.env`, unused by active endpoints** |

---

## 10. Complete Feature Documentation

### 10.1 Stock & Index Dashboard (`/dashboard/:symbol`)
- **Purpose:** Core single-asset view showing quote, market status, candlestick+volume chart, company overview, mixed news/social feed, and BrainTrade Engine AI prediction.
- **User Workflow:** Open app -> redirects to `/dashboard/TSLA` -> search or navigate to any symbol -> switch chart timeframes (`1D`, `5D`, `1M`) or toggle `Live Stream`.
- **Frontend:** `frontend/src/pages/Dashboard.tsx`, `TradingViewChart.tsx`, `GlobalContext.tsx`.
- **Backend:** `GET /predict/{symbol}`, `GET /stock/{symbol}`, `GET /sentiment/{symbol}`, `GET /news/{symbol}`, `GET /social/social-feed/{symbol}`.
- **Database Interaction:** None.
- **Status:** **FULLY IMPLEMENTED** (with caveat: Live Stream triggers a client-side random-walk simulation whenever `isLiveMode && isMarketOpen` regardless of whether TwelveData WS actually sends ticks, and `checkMarketOpen` always checks NSE hours even for US tickers like `TSLA`).

### 10.2 Global & NSE Stock Autocomplete Search
- **Purpose:** Instant ticker lookup across NSE/BSE and global equities/ETFs/indices.
- **User Workflow:** Type query in `Topbar` -> 300ms debounced search -> arrow-key/click selection -> navigates to `/dashboard/{symbol}`.
- **Frontend:** `frontend/src/components/Topbar.tsx`, `searchStocks()` in `api.ts`.
- **Backend:** `GET /search/?q=...` -> `search_data.py` (Yahoo Finance search API) + `symbol_resolver.py` (`nse_stocks.json` 2,132 symbols).
- **Database Interaction:** None (in-memory JSON set).
- **Status:** **FULLY IMPLEMENTED** (desktop/tablet only; search input has `hidden md:block` so unavailable on mobile viewports).

### 10.3 Intraday Terminal & Brain Trade Engine Modal
- **Purpose:** Expandable terminal focused on Indian indices (`NIFTY 50`, `SENSEX`, `BANK NIFTY`, `NIFTY IT`, `NIFTY AUTO`, `NIFTY FMCG`) with `1m`/`5m`/`15m` intraday charts and an on-demand AI modal gated by a legal disclaimer.
- **User Workflow:** Click `Enter Intraday Terminal` -> pick index & timeframe -> click `Brain Trade Engine` -> accept `DisclaimerModal` -> accept internal modal disclaimer -> view vector gauge, bull/bear bars, execution signal, risk profile, SHAP factors, global macro catalysts, and explanations.
- **Frontend:** `IntradayPanel.tsx`, `DisclaimerModal.tsx`, `BrainTradeEngineModal.tsx`, `TradingViewChart.tsx`.
- **Backend:** `GET /stock/indices`, `GET /stock/{symbol}?timeframe=1m|5m|15m`, `GET /predict/{symbol}`.
- **Database Interaction:** None.
- **Status:** **FULLY IMPLEMENTED** (note: duplicates disclaimer prompt—first `DisclaimerModal` in `IntradayPanel`, then a second `localStorage`-backed disclaimer inside `BrainTradeEngineModal`; intraday live ticks are client-side random-walk wiggles when market is open).

### 10.4 Explainable AI Prediction Engine v3
- **Purpose:** Produce asset-class-weighted directional prediction (`UP`, `DOWN`, `SIDEWAYS`), trade signal (`STRONG BUY` to `STRONG SELL`), ATR risk profile, and human-readable explanations.
- **Frontend:** `Dashboard.tsx` (right-hand Engine card) & `BrainTradeEngineModal.tsx`.
- **Backend:** `backend/routers/predict.py`, `backend/services/ai_engine.py`, `backend/services/global_data.py`.
- **Database Interaction:** None (`predictions` table in `schema.sql` unused).
- **Status:** **FULLY IMPLEMENTED** (note: rule-based deterministic math rather than trained ML/XGBoost/SHAP models despite `xgboost`/`shap`/`scikit-learn` in `requirements.txt`).

### 10.5 Markets Overview (`/markets`)
- **Purpose:** Overview of Indian benchmark indices, top 8 Indian growth stocks (ranked from a 20-stock NSE list), and sector performance heatmap.
- **Frontend:** `frontend/src/pages/Markets.tsx`.
- **Backend:** `GET /stock/indices`, `GET /stock/indian-growth`.
- **Database Interaction:** None.
- **Status:** **PARTIALLY IMPLEMENTED** (indices and top growth stocks are live from `yfinance`, while card sparklines are randomly generated on the client via `generateSparkline()` and the `SECTORS` heatmap is hardcoded static data).

### 10.6 Market Intelligence / News Sentiments (`/news`)
- **Purpose:** Aggregated market news feed across 8 major NSE companies with keyword search, sentiment tabs (`All`, `Positive`, `Negative`, `Neutral`), `High Impact Only` toggle, market mood summary, and auto-refresh (60s).
- **Frontend:** `frontend/src/pages/News.tsx`.
- **Backend:** `GET /news/general` -> `fetch_general_market_news()` in `backend/services/news_data.py`.
- **Database Interaction:** None.
- **Status:** **PARTIALLY IMPLEMENTED** (live `yfinance` news integration exists, but `news_data.py` reads top-level `title`/`publisher`/`link` keys from `ticker.news`, which may fall back to placeholder items under newer `yfinance` nested `content` payloads).

### 10.7 AI Alerts Strategy (`/alerts`)
- **Purpose:** Concurrent AI scan across `ALERT_WATCHLIST` (`TCS`, `RELIANCE`, `INFY`, `HDFCBANK`, `TATAMOTORS`, `BAJFINANCE`, `ITC`, `SBIN`) surfaced as filterable `BUY`/`SELL`/`PRICE`/`HIGH` alert cards with expandable reasoning and news catalysts.
- **Frontend:** `frontend/src/pages/Alerts.tsx`.
- **Backend:** `GET /predict/alerts`.
- **Database Interaction:** None.
- **Status:** **FULLY IMPLEMENTED** (with concurrency/determinism caveat: `_cached_global_data` global variable in `predict.py` is not locked across requests, and `hash()` IDs change across server restarts).

### 10.8 Alpha Vantage Market Movers (`/stock/movers`)
- **Purpose:** Fetch US top gainers, losers, and most actively traded tickers from Alpha Vantage.
- **Frontend:** Not connected (`api.ts` has no function calling `/stock/movers`).
- **Backend:** `GET /stock/movers` -> `get_market_movers()` in `stock_data.py`.
- **Status:** **PARTIALLY IMPLEMENTED** (backend endpoint works with updated `ALPHA_VANTAGE_API_KEY`, subject to 25 req/day & 1 req/sec limits; unused by frontend).

### 10.9 User Authentication & Login (`/auth/*`, `Login.tsx`)
- **Purpose:** Email/password registration and login with Supabase Auth and HS256 JWT issuance.
- **Frontend:** `frontend/src/pages/Login.tsx`.
- **Backend:** `backend/routers/auth.py`.
- **Status:** **BROKEN / NOT IMPLEMENTED** (`auth.py` is not mounted in `main.py`, `Login.tsx` is not routed in `App.tsx`, `GlobalContext` lacks `login()`, and `PyJWT` is missing from `requirements.txt`).

### 10.10 Settings & Preferences (`/settings`)
- **Purpose:** Theme toggling, browser alert notification toggle, custom API key input, preferred watchlist input.
- **Frontend:** `frontend/src/pages/Settings.tsx`.
- **Backend / Database:** None.
- **Status:** **PARTIALLY IMPLEMENTED** (UI renders, but preferences are stored in transient `useState(MOCK_DB)` with an unattached `Save Preferences` button, and `GlobalContext.theme` is never applied to `document.documentElement` or CSS).

### 10.11 Backend WebSocket Live Stream (`websocket_manager.py`)
- **Purpose:** Poll stock, news, social, and AI predictions every 5s and push updates over WebSockets per symbol.
- **Status:** **NOT IMPLEMENTED** (`ConnectionManager` exists in `backend/services/websocket_manager.py`, but no `@app.websocket` endpoint exists and the frontend uses REST polling + optional TwelveData WS).

---

## 11. Application Data Flow

### Main Prediction & Dashboard Workflow

```mermaid
flowchart TD
    U[User selects symbol or opens /dashboard/TSLA] --> MAP[Dashboard maps index aliases e.g. NIFTY_50 -> ^NSEI]
    MAP --> PAR[Parallel REST calls to FastAPI :8000]
    PAR --> S["/stock/{symbol}?timeframe=..."]
    PAR --> P["/predict/{symbol}"]
    PAR --> SE["/sentiment/{symbol}"]
    PAR --> N["/news/{symbol}"]
    PAR --> SO["/social/social-feed/{symbol}"]

    S --> RES[symbol_resolver.py checks 2,132 NSE symbols]
    RES --> YF[yfinance Ticker history + info + 5s TTL cache]
    P --> YF2[Price & OHLCV data]
    P --> NW[yfinance news + TextBlob]
    P --> MN[NewsAPI -> GNews -> Mock fallback]
    P --> RD[Reddit PRAW -> Mock fallback]
    P --> GM["global_data.py (9 global macro tickers, 30s cache)"]
    YF2 & NW & MN & RD & GM --> ENG["ai_engine.py v3 (Asset weights + RSI/MACD/ATR/VWAP + Bull/Bear)"]
    ENG --> UI[Render Candlestick Chart, Engine Gauge, SHAP Factors, Intel Feed]
```

### Error Handling Flow
- Backend `stock_data.py` returns `{"error": "..."}` when `yfinance` yields empty history or throws an exception (HTTP 200 with `error` key rather than HTTP 4xx/5xx).
- `Dashboard.tsx` inspects `stockData.error`, retries once automatically (`retries = 1`), and on failure renders a full-page `"Data Stream Interrupted"` state with a `"Reboot Connection Stream"` retry button.
- News, social, macro news, and Groq LLM services degrade silently to deterministic mock/neutral fallbacks rather than failing the prediction request.

---

## 12. Environment Configuration

### Environment File Locations (Verified)
- **Root `.env`** (`/Users/sharathhn/brain_trade_ai/.env`): Present; read by backend via `python-dotenv`'s upward directory search from `backend/`. Contains `VITE_TWELVE_DATA_API_KEY`, `ALPHA_VANTAGE_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_SECRET_KEY`.
- **Frontend `.env`** (`/Users/sharathhn/brain_trade_ai/frontend/.env`): Present; read by Vite. Contains `VITE_TWELVE_DATA_API_KEY`.
- **Template** (`/Users/sharathhn/brain_trade_ai/.env.example`): Lists `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `NEWS_API_KEY`, `GROQ_API_KEY`, `REDDIT_SECRET`, `ALPHA_VANTAGE_API_KEY`.

### Environment Variable Reference (Placeholders Only)

| Variable | Used By | Required? | Purpose |
|---|---|---|---|
| `ALPHA_VANTAGE_API_KEY` | `backend/services/stock_data.py` | Optional (`get_market_movers` only) | Alpha Vantage `TOP_GAINERS_LOSERS` |
| `VITE_TWELVE_DATA_API_KEY` | `frontend/src/pages/Dashboard.tsx` | Optional (Live Stream WS only) | Twelve Data browser WebSocket quotes |
| `SUPABASE_URL` | `backend/database/supabase_client.py`, `auth.py` | Optional (mock fallback exists) | Supabase project URL |
| `SUPABASE_KEY` | `backend/database/supabase_client.py` | Optional (note: `.env.example` says `SUPABASE_ANON_KEY`) | Supabase API key |
| `NEWS_API_KEY` | `backend/services/macro_news.py` | Optional (falls back to GNews/mock) | NewsAPI `/v2/everything` |
| `GNEWS_API_KEY` | `backend/services/macro_news.py` | Optional (not in `.env.example`) | GNews `/api/v4/search` fallback |
| `GROQ_API_KEY` | `backend/services/smart_sentiment.py` | Optional (falls back to heuristics) | Groq `llama3-8b-8192` macro analysis |
| `REDDIT_CLIENT_ID` | `backend/services/social_data.py` | Optional (not in `.env.example`) | Reddit PRAW OAuth client ID |
| `REDDIT_SECRET` | `backend/services/social_data.py` | Optional (falls back to mock posts) | Reddit PRAW OAuth secret |
| `REDDIT_USER_AGENT` | `backend/services/social_data.py` | Optional (defaults `BrainTradeAI/1.0`) | Reddit API User-Agent |
| `JWT_SECRET` | `backend/routers/auth.py` | Optional (unmounted; has hardcoded default) | HS256 JWT signing secret |

### Example `.env` Structure
```env
# Backend / Root (.env)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_anon_key
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key
NEWS_API_KEY=your_newsapi_key
GNEWS_API_KEY=your_gnews_key
GROQ_API_KEY=your_groq_key
REDDIT_CLIENT_ID=your_reddit_client_id
REDDIT_SECRET=your_reddit_secret
JWT_SECRET=replace_with_long_random_secret

# Frontend (frontend/.env)
VITE_TWELVE_DATA_API_KEY=your_twelve_data_key
```

### Verified Runtime Versions
- **Python:** `3.13.7` (`fastapi 0.136.3`, `uvicorn 0.49.0`, `yfinance 1.3.0`)
- **Node.js:** `v26.11.1` (`npm 11.20.0`)

---

## 13. Installation & Execution Guide

### 1. Backend Setup & Start
```bash
cd /Users/sharathhn/brain_trade_ai/backend
python3 -m venv venv          # optional if using global environment
source venv/bin/activate      # optional
pip install -r requirements.txt
uvicorn main:app --port 8000
```
*(Add `--reload` during active backend development; note that backend starts on `http://127.0.0.1:8000`.)*

### 2. Frontend Setup & Start
```bash
cd /Users/sharathhn/brain_trade_ai/frontend
npm install
npm run dev -- --port 5173
```
- Live UI URL: `http://localhost:5173/`
- Backend API & Swagger docs: `http://127.0.0.1:8000/` and `http://127.0.0.1:8000/docs`

### 3. Database Setup (Optional — Currently Unused at Runtime)
1. Create a Supabase project.
2. Execute `/Users/sharathhn/brain_trade_ai/schema.sql` in the Supabase SQL Editor.
3. Populate `SUPABASE_URL` and `SUPABASE_KEY` in root `.env`.

### 4. Production Build & Lint Commands (Verified)
- `cd frontend && npm run lint` — **Currently FAILS** with ESLint errors (`no-unused-vars`, `no-explicit-any`, `react-hooks/exhaustive-deps`).
- `cd frontend && npm run build` (`tsc -b && vite build`) — **Currently FAILS** during `tsc -b` due to 26+ `TS6133` unused variable/import errors and `TS2339` in `Login.tsx` (`login` missing on `GlobalContextType`).
- **Tests:** No automated test suite (`pytest` / `vitest` / `jest`) exists. Ad-hoc scripts `test.py`, `test_api.py`, and `backend/test_yf.py` exist at root/backend.

---

## 14. Current Implementation Status

| Module | Implemented Features | Incomplete Features | Status |
|---|---|---|---|
| **Dashboard (`Dashboard.tsx`)** | Multi-endpoint fetch, TradingView candlestick/volume chart, timeframes, company overview, mixed Intel feed, BrainTrade Engine gauge & SHAP reasons, NSE market-hours badge | Live Stream uses local random-walk alongside optional TwelveData WS; market-hours check is IST-only even for US equities | **Working (with caveats)** |
| **Intraday Terminal (`IntradayPanel.tsx`)** | Collapsible terminal, live Indian indices polling, intraday 1m/5m/15m charts, `DisclaimerModal` + `BrainTradeEngineModal` | Uses local random-walk ticks during market hours; `INDICES_CONFIG` unused; double disclaimer UX | **Working** |
| **AI Prediction Engine (`ai_engine.py`, `global_data.py`, `predict.py`)** | 6 asset weight profiles, RSI, approximated MACD, ATR, VWAP, volume ratio, live 9-ticker global macro scoring, SHAP-style strings, concurrent alerts | Real ML (`xgboost`, `shap`, `scikit-learn`) not implemented; MACD signal approximated (`0.8 * macd_line`); `_cached_global_data` race risk | **Working (Rule-based v3)** |
| **Search & Symbol Resolution (`search_data.py`, `symbol_resolver.py`)** | Yahoo Finance autocomplete + 2,132 NSE symbol `.NS` auto-resolution | Desktop/tablet only (`hidden md:block` in `Topbar.tsx`) | **Working** |
| **Markets (`Markets.tsx`)** | Live Indian benchmark indices & top 8 NSE growth stocks | Client sparklines are randomized (`generateSparkline`); `SECTORS` heatmap is static hardcoded data; `INDIAN_UNIVERSE` contains legacy tickers (`ZOMATO.NS`, `L&TFH.NS`, `TATAMOTORS.NS`) | **Partially Working** |
| **News Intelligence (`News.tsx`, `news_data.py`)** | Aggregated news across 8 NSE tickers, impact & category heuristics, search, sentiment tabs, 60s refresh | `yfinance` `ticker.news` top-level keys (`title`/`publisher`/`link`) may break/fallback on newer `yfinance` nested `content` format | **Partially Working** |
| **AI Alerts (`Alerts.tsx`, `predict.py`)** | Concurrent watchlist scan, filtering (`ALL`, `BUY`, `SELL`, `PRICE`, `HIGH`), expandable reasoning & catalysts | Uses non-deterministic `hash(symbol)` for IDs; global cache variable not thread-safe across overlapping calls | **Working** |
| **Market Movers (`/stock/movers`)** | Alpha Vantage `TOP_GAINERS_LOSERS` backend endpoint + 5m cache | Not wired to any frontend page or `api.ts` function | **Partially Working (Backend only)** |
| **Authentication (`auth.py`, `Login.tsx`)** | Standalone Supabase auth router & Login form UI | Router unmounted in `main.py`; page unrouted in `App.tsx`; `GlobalContext.login()` missing; `PyJWT` absent from `requirements.txt` | **Broken / Disconnected** |
| **Database (`schema.sql`, `supabase_client.py`)** | SQL schema & Supabase client factory with mock fallback | Zero queries/inserts in any active endpoint or service | **Not Integrated** |
| **WebSockets (`websocket_manager.py`)** | Async `ConnectionManager` class | No WebSocket route in `main.py`; frontend does not connect to backend WS | **Not Integrated** |
| **Settings (`Settings.tsx`)** | UI form for theme, notifications, API key, watchlist | `Save Preferences` has no handler; state not persisted; `theme` has no visual effect | **Placeholder** |

---

## 15. Bugs & Technical Debt

### Confirmed Issues (Observed in Source / Tool Output)
1. **TypeScript Build Failure (`npm run build`):** `tsconfig.app.json` enforces `noUnusedLocals: true` and `noUnusedParameters: true`. Running `npx tsc -p tsconfig.app.json --noEmit` fails with 26+ `TS6133` unused import/state errors (`App.tsx`, `Dashboard.tsx`, `IntradayPanel.tsx`, `BrainTradeEngineModal.tsx`, `DisclaimerModal.tsx`, `Alerts.tsx`, `News.tsx`, `Markets.tsx`, `Settings.tsx`, `MobileNav.tsx`, `Layout.tsx`) plus `TS2339` (`Property 'login' does not exist on type 'GlobalContextType'` in `Login.tsx`).
2. **ESLint Failure (`npm run lint`):** Fails with `@typescript-eslint/no-unused-vars`, `@typescript-eslint/no-explicit-any`, and `react-hooks/exhaustive-deps` warnings.
3. **Disconnected Auth Module:** `backend/routers/auth.py` is never included in `backend/main.py`, `Login.tsx` is never routed in `App.tsx`, `Login.tsx` fetches `/auth/login` (prefix mismatch), and `PyJWT` (`import jwt`) is missing from `backend/requirements.txt`.
4. **Hardcoded API Key in `test_api.py`:** Line 5 embeds a literal API key in source control.
5. **Broken Root Test Script (`test.py`):** Imports `fetch_stock_data` from `services.stock_data`, which does not exist (`stock_data.py` defines `get_real_time_stock`).
6. **`.env.example` vs Code Key Name Mismatch:** `.env.example` documents `SUPABASE_ANON_KEY`, while `supabase_client.py` reads `SUPABASE_KEY`. `.env.example` also omits `VITE_TWELVE_DATA_API_KEY`, `GNEWS_API_KEY`, `REDDIT_CLIENT_ID`, `REDDIT_USER_AGENT`, and `JWT_SECRET`.
7. **Duplicate Dependency in `requirements.txt`:** `praw` appears twice (lines 13 and 20).
8. **Coloring Bug in `BrainTradeEngineModal.tsx` (line 268):** `shap_features` formatting checks `String(value).includes('+')` else `includes('0.0')` else `'text-bearish'`, which can miscolor `"Normal (1.0x)"` or `"Medium (+0.8%)"`.
9. **Double `setLoading(false)` Stale Closure in `Dashboard.tsx` (line 123):** `if (retries === 0 || !error)` reads stale `error` state inside `finally` during retry recursion.

### Potential Risks (Inferred from Code Inspection)
1. **`yfinance` 1.3.0 `ticker.news` Structure Risk:** `news_data.py` reads top-level `item.get("title")`, `item.get("publisher")`, `item.get("link")`. Recent `yfinance` releases return nested `item["content"]["title"]` / `provider.displayName` / `canonicalUrl.url`, which would silently cause `news_data.py` to produce empty titles and trigger mock fallbacks.
2. **Thread-Safety & Non-Deterministic IDs in `predict.py`:** `_cached_global_data` is mutated globally around `get_alerts()` without a lock; concurrent `/predict/alerts` calls could race and clear `_cached_global_data` mid-flight. Also `hash(symbol)` varies across Python processes (`PYTHONHASHSEED`).
3. **Outdated NSE Tickers in `stock_data.py`:** `INDIAN_UNIVERSE` lists `ZOMATO.NS`, `L&TFH.NS`, and `TATAMOTORS.NS`, some of which have undergone symbol/corporate changes on NSE and may fail/skip silently.
4. **Sequential `yfinance` Bottlenecks:** `get_market_indices()` loops sequentially over 6 tickers and `fetch_general_market_news()` loops sequentially over 8 tickers (each calling `yf.Ticker().news`), causing slow cold-cache first loads.
5. **Simulated Live Ticks Masked as Live:** `Dashboard.tsx` and `IntradayPanel.tsx` run `setInterval` random-walk price mutations (`±0.01%`–`±0.02%`) during NSE market hours even without real WebSocket tick updates.

---

## 16. Dependencies & Package Analysis

### Frontend (`frontend/package.json`)
- **Runtime Dependencies:** `react` (`^19.2.4`), `react-dom` (`^19.2.4`), `react-router-dom` (`^7.14.0`), `framer-motion` (`^12.38.0`), `lightweight-charts` (`^4.1.1`), `recharts` (`^3.8.1`), `lucide-react` (`^1.7.0`), `tailwindcss` (`^3.4.19`), `postcss` (`^8.5.8`), `autoprefixer` (`^10.4.27`), `clsx` (`^2.1.1`), `tailwind-merge` (`^3.5.0`).
  - **Unused in `src/`:** `clsx` and `tailwind-merge`.
- **Dev Dependencies:** `vite` (`^8.0.4`), `@vitejs/plugin-react` (`^6.0.1`), `typescript` (`~6.0.2`), `eslint` (`^9.39.4`), `@eslint/js` (`^9.39.4`), `typescript-eslint` (`^8.58.0`), `eslint-plugin-react-hooks` (`^7.0.1`), `eslint-plugin-react-refresh` (`^0.5.2`), `globals` (`^17.4.0`), `@types/node` (`^24.12.2`), `@types/react` (`^19.2.14`), `@types/react-dom` (`^19.2.3`).
- **Compatibility Notes:** `npm install` emits peer dependency warnings around `@napi-rs/wasm-runtime@1.1.2` and `@rolldown/binding-wasm32-wasi@1.0.0-rc.13` (Vite 8 / Rolldown), though dev server boots cleanly (`VITE v8.0.7`).

### Backend (`backend/requirements.txt`)
- **Actively Imported:** `fastapi`, `uvicorn`, `pydantic`, `python-dotenv`, `supabase`, `yfinance`, `requests`, `praw`, `textblob`, `groq`.
- **Missing from `requirements.txt`:** `PyJWT` (imported as `jwt` in `backend/routers/auth.py`).
- **Listed but Unused in Python Code:** `sqlalchemy`, `xgboost`, `shap`, `transformers`, `torch`, `scikit-learn`, `pandas` *(used internally by yfinance)*, `numpy`, `vaderSentiment`.
- **Duplicate Entry:** `praw` listed twice.

---

## 17. Testing & Quality Assurance

- **Automated Test Framework:** `NOT IMPLEMENTED` (no `pytest`, `unittest`, `vitest`, `jest`, or `playwright` config/tests).
- **Existing Ad-Hoc Scripts:**
  - `test.py` (root): Calls non-existent `fetch_stock_data("PAYTM.NS")` -> broken.
  - `test_api.py` (root): Tests external TwelveData/Finnhub/AlphaVantage/FMP/Marketstack URLs with a hardcoded key.
  - `backend/test_yf.py`: Tests `yfinance` 1d history on 6 Indian indices + `RELIANCE.NS`.
- **Static Checks Executed (2026-12-02):**
  - `npx tsc -p tsconfig.app.json --noEmit --incremental false`: Failed (unused locals/imports + `Login.tsx` `TS2339`).
  - `npm run lint`: Failed (unused vars, `no-explicit-any`, `exhaustive-deps`).
  - Backend module import (`import main`): Passed (`2132 NSE symbols` loaded).
  - Alpha Vantage `TIME_SERIES_DAILY` & `get_market_movers()`: Passed (HTTP 200; 20 gainers returned when respecting 1 req/sec limit).
  - Twelve Data REST (`/price`, `/time_series` 1day & 1min): Passed (HTTP 200, valid payloads).
- **Missing Coverage:** 0% automated unit, integration, or E2E coverage.

---

## 18. Deployment Architecture

- **Current Hosting / Deployment Setup:** Local development only (`uvicorn main:app --port 8000` + `vite --port 5173`).
- **Production Configs:** `NOT IMPLEMENTED`. No `Dockerfile`, `docker-compose.yml`, `render.yaml`, `vercel.json`, or GitHub Actions workflows exist.
- **Deployment Blockers:**
  1. `frontend/src/services/api.ts` hardcodes `http://localhost:8000` (needs `import.meta.env.VITE_API_BASE_URL` for non-local deployment).
  2. `backend/main.py` hardcodes CORS origins to `localhost:5173` and `127.0.0.1:5173`.
  3. `npm run build` currently fails TypeScript checks (`tsc -b`) and must be fixed before static bundle deployment.
  4. `backend/requirements.txt` pulls heavy unused ML packages (`torch`, `transformers`, `xgboost`, `shap`), bloating container/build sizes unnecessarily.
  5. `VITE_TWELVE_DATA_API_KEY` would be exposed in client JS bundles if built as-is.

---

## 19. Important Files Reference

| File Path | Responsibility | Related Module |
|---|---|---|
| `backend/main.py` | FastAPI app init, CORS, router mounting | Backend Core |
| `backend/requirements.txt` | Python dependencies (needs cleanup + PyJWT) | Backend Core |
| `backend/database/supabase_client.py` | Supabase client initialization & mock fallback | Database |
| `backend/routers/stock.py` | `/stock/*` endpoints (quote, indices, growth, movers) | Market Data |
| `backend/routers/predict.py` | `/predict/alerts` & `/predict/{symbol}` orchestration | AI Engine |
| `backend/routers/news.py` | `/news/general` & `/news/{symbol}` endpoints | News Intel |
| `backend/routers/social.py` | `/social/social-feed/{symbol}` & `/social/{symbol}` | Social Intel |
| `backend/routers/sentiment.py` | `/sentiment/{symbol}` combined mood score | Sentiment |
| `backend/routers/search.py` | `/search/` stock autocomplete endpoint | Search |
| `backend/routers/auth.py` | Unmounted `/login` & `/register` JWT+Supabase auth | Auth (Inactive) |
| `backend/services/ai_engine.py` | AI Engine v3 weights, technical indicators, SHAP-style outputs | AI Engine |
| `backend/services/global_data.py` | Global macro cues (`^IXIC`, `USDINR=X`, `CL=F`, `^TNX`, `^VIX`) | AI Engine |
| `backend/services/stock_data.py` | `yfinance` data fetching, Alpha Vantage movers, TTL cache | Market Data |
| `backend/services/symbol_resolver.py` | NSE `.NS` auto-resolution using `nse_stocks.json` | Search / Market Data |
| `backend/services/news_data.py` | `yfinance` news + TextBlob + general news aggregator | News Intel |
| `backend/services/macro_news.py` | NewsAPI -> GNews -> mock fallback | News / AI Engine |
| `backend/services/social_data.py` | Reddit PRAW + TextBlob -> mock fallback | Social Intel |
| `backend/services/smart_sentiment.py` | Groq LLM macro extractor -> heuristic fallback | AI Engine |
| `backend/services/websocket_manager.py` | Unused WebSocket `ConnectionManager` | Realtime (Inactive) |
| `backend/data/nse_stocks.json` | 2,132 NSE equity symbols dataset | Symbol Resolver |
| `schema.sql` | PostgreSQL/Supabase table definitions | Database |
| `frontend/package.json` | Vite/React scripts and NPM dependencies | Frontend Core |
| `frontend/src/App.tsx` | React Router routes and `GlobalProvider` wrapper | Frontend Core |
| `frontend/src/services/api.ts` | REST fetch wrapper targeting `http://localhost:8000` | API Client |
| `frontend/src/context/GlobalContext.tsx` | Global `{ symbol, theme }` context | State |
| `frontend/src/layout/Layout.tsx` | Responsive shell (`Sidebar`, `Topbar`, `Outlet`, `MobileNav`) | UI Layout |
| `frontend/src/components/Topbar.tsx` | Debounced search autocomplete + header badges | Navigation / Search |
| `frontend/src/components/TradingViewChart.tsx` | `lightweight-charts` candlestick + volume wrapper | Charting |
| `frontend/src/components/IntradayPanel.tsx` | Expandable Indian indices intraday terminal | Intraday / Dashboard |
| `frontend/src/components/BrainTradeEngineModal.tsx` | Detailed AI Engine modal with bull/bear & SHAP cards | AI Engine UI |
| `frontend/src/components/DisclaimerModal.tsx` | Legal warning modal gating Brain Trade Engine | Compliance UI |
| `frontend/src/pages/Dashboard.tsx` | Main equity/index analytics page | Dashboard |
| `frontend/src/pages/Markets.tsx` | Indian indices, top growth stocks, sector heatmap | Markets |
| `frontend/src/pages/News.tsx` | Market Intelligence news & sentiment filter page | News |
| `frontend/src/pages/Alerts.tsx` | Live watchlist AI alerts page | Alerts |
| `frontend/src/pages/Settings.tsx` | Preferences UI (local mock state only) | Settings |
| `frontend/src/pages/Login.tsx` | Unrouted auth page referencing missing `login()` | Auth (Inactive) |

---

## 20. Future Development & Recommendations

### Existing Incomplete Requirements (In Repo Artifacts)
- Wire or remove `Login.tsx` and `backend/routers/auth.py` (add `login`/`logout`/`user` to `GlobalContext`, mount `auth.router` under `/auth`, add `PyJWT` to `requirements.txt`).
- Connect `schema.sql` Supabase tables (`stocks`, `prices`, `news`, `social`, `predictions`) if historical persistence/caching is desired (and widen `VARCHAR(10)` to `VARCHAR(25)`).
- Wire `Settings.tsx` preferences (`localStorage` or backend user preferences) and implement real theme switching or remove the light-mode toggle.
- Connect `websocket_manager.py` via a FastAPI WebSocket route if real backend push streaming is desired, replacing client-side simulated price ticks.
- Replace hardcoded `SECTORS` and random `generateSparkline()` in `Markets.tsx` with real `yfinance` sector/index historical data.

### Engineering & Security Recommendations
1. **Immediate Cleanup:** Remove the hardcoded API key from `test_api.py` and rotate that key if it is still active.
2. **Fix TypeScript & Lint Errors:** Clean up unused imports/variables across `frontend/src/` and fix `Login.tsx` so `npm run build` (`tsc -b && vite build`) and `npm run lint` pass cleanly.
3. **Proxy Twelve Data / Alpha Vantage via Backend:** Move Twelve Data key usage behind a backend WebSocket/REST proxy instead of `VITE_TWELVE_DATA_API_KEY` in browser bundles.
4. **Fix `yfinance` `ticker.news` Parsing:** Support both legacy flat dict keys and newer nested `item["content"]` structure in `news_data.py`.
5. **Externalize URLs:** Replace `http://localhost:8000` in `api.ts` with `import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"`, and configure CORS origins via env vars in `backend/main.py`.
6. **Add Automated Tests:** Add `pytest` + FastAPI `TestClient` tests (mocking `yfinance`/external HTTP) and `vitest` component/API tests.

---

## 21. AI Developer Handover Instructions

### Project Understanding
BrainTrade AI is a dark-themed React 19 + Vite + TypeScript financial analytics SPA paired with a Python FastAPI backend. The active application fetches live/historical market data primarily through `yfinance` (with automatic `.NS` resolution for 2,132 NSE stocks via `backend/data/nse_stocks.json`), scores news (`TextBlob`) and Reddit/mock social feeds, aggregates live 9-instrument global macro cues (`global_data.py`), and produces explainable directional predictions via a deterministic weighted scoring engine (`backend/services/ai_engine.py` v3). Supabase (`schema.sql`), user auth (`auth.py` / `Login.tsx`), backend WebSockets (`websocket_manager.py`), and `Settings.tsx` persistence are partially scaffolded but inactive.

### Development Rules
- **Always inspect existing code before modifying it.**
- **Preserve the current architecture unless a change is explicitly requested.**
- **Preserve existing UI and styling unless explicitly requested** (dark theme `#0a0a0f` / `#13141f`, `.glass`, `accent: #00f0ff`, `bullish: #00ff88`, `bearish: #ff3366`).
- **Do not unnecessarily rewrite working modules.**
- **Avoid breaking existing frontend, backend, database, and API integrations** (keep existing response keys in `/stock/*`, `/predict/*`, `/news/*`, `/social/*`, `/sentiment/*`, `/search/` backward compatible).
- **Follow existing naming conventions and coding patterns** (React functional components + Tailwind + Framer Motion; FastAPI `routers/` + `services/`).
- **Reuse existing components, functions, and utilities** (`TradingViewChart`, `api.ts`, `symbol_resolver.py`, `GlobalContext`).
- **Modify only files necessary for the requested task.**
- **Never invent API responses, database fields, or existing functionality.**
- **Never expose secrets** (do not print `.env` values or commit keys).

### Before Making Changes
The AI must:
1. Read this `PROJECT_ANALYSIS.md`.
2. Inspect the relevant source files directly (`frontend/src/...`, `backend/routers/...`, `backend/services/...`).
3. Understand dependencies and affected modules (e.g., `Dashboard.tsx`, `IntradayPanel.tsx`, and `BrainTradeEngineModal.tsx` share `/predict/{symbol}` and `TradingViewChart`).
4. Identify possible side effects (including `tsconfig.app.json`'s `noUnusedLocals` / `noUnusedParameters` strictness and backend `predict.py` alert formatting assumptions).
5. Explain which files need modification.
6. Implement only the requested changes.
7. Verify that existing functionality remains intact.

### After Making Changes
The AI must:
1. Summarize modified files.
2. Explain the changes.
3. Identify any new dependencies.
4. Report tests/checks performed (and exact scope/results).
5. Report any remaining issues.
