import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from routers import stock, news, social, sentiment, predict, search, db as db_router
from routers import analysis as analysis_router
from routers import insights as insights_router

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="BrainTrade AI API", description="Real-time AI Trading Intelligence")

# Optional rate-limiting middleware (slowapi)
try:
    from slowapi import _rate_limit_exceeded_handler
    from slowapi.errors import RateLimitExceeded
    from routers.db import _limiter
    if _limiter:
        app.state.limiter = _limiter
        app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
except Exception:
    pass  # slowapi not available or not configured — silent skip

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stock.router, prefix="/stock", tags=["Stock Data"])
app.include_router(news.router, prefix="/news", tags=["News Data"])
app.include_router(social.router, prefix="/social", tags=["Social Data"])
app.include_router(sentiment.router, prefix="/sentiment", tags=["Sentiment Aggregation"])
app.include_router(predict.router, prefix="/predict", tags=["AI Prediction"])
app.include_router(search.router, prefix="/search", tags=["Stock Search"])
app.include_router(db_router.router,       prefix="/db",       tags=["Supabase Database"])
app.include_router(analysis_router.router, prefix="/analysis", tags=["Quantitative Analysis"])
app.include_router(insights_router.router, prefix="/insights", tags=["AI Graph Insights"])

@app.get("/")
def root():
    return {"message": "Welcome to BrainTrade AI backend!"}
