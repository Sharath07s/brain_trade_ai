#!/usr/bin/env python3
"""
patch_stock_metadata.py – Patch NULL company_name and sector for all 20 stocks.

Data sourced from public NSE/BSE records for these large-cap Indian stocks.
Run once from project root:
    python3 patch_stock_metadata.py
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from database.supabase_client import get_service_client

METADATA = {
    "ADANIENT.NS":    {"company_name": "Adani Enterprises Ltd",        "sector": "Diversified"},
    "ASIANPAINT.NS":  {"company_name": "Asian Paints Ltd",             "sector": "Consumer Durables"},
    "AXISBANK.NS":    {"company_name": "Axis Bank Ltd",                "sector": "Financial Services"},
    "BAJFINANCE.NS":  {"company_name": "Bajaj Finance Ltd",            "sector": "Financial Services"},
    "BHARTIARTL.NS":  {"company_name": "Bharti Airtel Ltd",            "sector": "Telecom"},
    "HDFCBANK.NS":    {"company_name": "HDFC Bank Ltd",                "sector": "Financial Services"},
    "HINDUNILVR.NS":  {"company_name": "Hindustan Unilever Ltd",       "sector": "FMCG"},
    "ICICIBANK.NS":   {"company_name": "ICICI Bank Ltd",               "sector": "Financial Services"},
    "INFY.NS":        {"company_name": "Infosys Ltd",                  "sector": "Information Technology"},
    "ITC.NS":         {"company_name": "ITC Ltd",                      "sector": "FMCG"},
    "KOTAKBANK.NS":   {"company_name": "Kotak Mahindra Bank Ltd",      "sector": "Financial Services"},
    "LT.NS":          {"company_name": "Larsen & Toubro Ltd",          "sector": "Capital Goods"},
    "MARUTI.NS":      {"company_name": "Maruti Suzuki India Ltd",      "sector": "Automobile"},
    "RELIANCE.NS":    {"company_name": "Reliance Industries Ltd",      "sector": "Energy"},
    "SBIN.NS":        {"company_name": "State Bank of India",          "sector": "Financial Services"},
    "SUNPHARMA.NS":   {"company_name": "Sun Pharmaceutical Industries","sector": "Healthcare"},
    "TCS.NS":         {"company_name": "Tata Consultancy Services Ltd","sector": "Information Technology"},
    "TITAN.NS":       {"company_name": "Titan Company Ltd",            "sector": "Consumer Durables"},
    "ULTRACEMCO.NS":  {"company_name": "UltraTech Cement Ltd",        "sector": "Materials"},
    "WIPRO.NS":       {"company_name": "Wipro Ltd",                    "sector": "Information Technology"},
}

client = get_service_client()
if not client:
    print("ERROR: Supabase client not available")
    sys.exit(1)

updated = 0
failed  = 0

for symbol, meta in METADATA.items():
    try:
        resp = (client.table("stock")
                .update({"company_name": meta["company_name"], "sector": meta["sector"]})
                .eq("symbol", symbol)
                .execute())
        if resp.data:
            print(f"  ✓ {symbol:25s}  → {meta['company_name']}")
            updated += 1
        else:
            print(f"  ⚠ {symbol:25s}  no rows matched (not in DB?)")
            failed += 1
    except Exception as e:
        print(f"  ✗ {symbol}: {e}")
        failed += 1

print(f"\nDone: {updated} updated, {failed} failed")
