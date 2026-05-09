"""
Dashboard FastAPI Server
========================
Serves the live market dashboard and provides the data API.

Run:
  uvicorn dashboard.server:app --reload --port 8080
  open http://localhost:8080
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE = Path(__file__).parent
DATA_DIR = BASE / "data"
DATA_DIR.mkdir(exist_ok=True)

app = FastAPI(title="OpenClaw Market Dashboard")

# Serve static files (JS, CSS)
static_dir = BASE / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/", response_class=HTMLResponse)
async def dashboard():
    return FileResponse(str(BASE / "index.html"))


@app.get("/api/symbols")
async def list_symbols():
    symbols = [f.stem for f in DATA_DIR.glob("*.json")]
    return {"symbols": sorted(symbols)}


@app.get("/api/data/{symbol}")
async def get_symbol_data(symbol: str):
    path = DATA_DIR / f"{symbol.upper()}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"No data for {symbol}. Run the agent first.")
    return json.loads(path.read_text())


@app.get("/api/report/{symbol}")
async def get_report(symbol: str):
    import datetime
    reports_dir = BASE.parent / "output" / "reports"
    today = datetime.date.today().strftime("%Y%m%d")
    path = reports_dir / f"{symbol.upper()}_{today}.md"
    if not path.exists():
        # Return most recent
        candidates = sorted(reports_dir.glob(f"{symbol.upper()}_*.md"), reverse=True)
        if not candidates:
            raise HTTPException(status_code=404, detail="No report found")
        path = candidates[0]
    return {"symbol": symbol.upper(), "content": path.read_text(), "file": path.name}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("dashboard.server:app", host="0.0.0.0", port=8080, reload=True)
