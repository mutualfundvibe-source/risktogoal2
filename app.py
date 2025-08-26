from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Literal

app = FastAPI(
    title="Risk → Goal API",
    description="Risk maps to expected return (not time). SIP & lumpsum calculators. Inflation default 7%.",
    version="1.0.0",
)

# CORS (open for now; restrict to your domain later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- Assumptions ----
INFLATION = 0.07  # 7% p.a.
RISK_RETURN = {
    "low": 0.105,       # 10.5%
    "moderate": 0.13,   # 13%
    "high": 0.155,      # 15.5%
}

# ---- Helpers ----
def inflate_goal(pv: float, years: int, inflation: float = INFLATION) -> float:
    return pv * ((1 + inflation) ** years)

def sip_required(goal_fv: float, annual_return: float, years: int) -> float:
    months = years * 12
    r = annual_return / 12
    if months <= 0 or r <= 0:
        return 0.0
    denom = (1 + r) ** months - 1
    return (goal_fv * r) / denom if denom else 0.0

def fv_of_sip(pmt: float, annual_return: float, years: int) -> float:
    months = years * 12
    r = annual_return / 12
    if months <= 0 or r <= 0:
        return 0.0
    return pmt * (((1 + r) ** months - 1) / r)

def lumpsum_required(goal_fv: float, annual_return: float, years: int) -> float:
    return goal_fv / ((1 + annual_return) ** years)

def fv_of_lumpsum(pv: float, annual_return: float, years: int) -> float:
    return pv * ((1 + annual_return) ** years)

# ---- Health ----
@app.get("/health")
def health():
    return {"status": "ok"}

# ---- Main endpoint (same snake_case style) ----
@app.get("/risk_to_goal")
def risk_to_goal(
    target_corpus: float = Query(..., gt=0, description="Goal in today's ₹"),
    risk_level: Literal["low","moderate","high"] = Query(...),
    years: int = Query(..., gt=0, description="Time horizon in years"),
    inflation: float = Query(INFLATION, ge=0.0, le=0.2, description="Default 7%"),
):
    annual_return = RISK_RETURN[risk_level]
    inflated_goal = inflate_goal(target_corpus, years, inflation)
    sip = sip_required(inflated_goal, annual_return, years)
    lump = lumpsum_required(inflated_goal, annual_return, years)
    return {
        "inputs": {
            "target_today": round(target_corpus, 2),
            "risk_level": risk_level,
            "years": years,
            "assumed_inflation": inflation,
            "assumed_return": annual_return,
        },
        "outputs": {
            "inflated_goal_fv": round(inflated_goal, 0),
            "required_sip": round(sip, 0),
            "required_lumpsum": round(lump, 0),
        },
        "disclaimer": "Educational only. Assumptions are not guarantees."
    }

# ---- Reverse calcs (same naming style) ----
@app.get("/projected_from_sip")
def projected_from_sip(
    monthly_sip: float = Query(..., gt=0),
    risk_level: Literal["low","moderate","high"] = Query(...),
    years: int = Query(..., gt=0),
):
    annual_return = RISK_RETURN[risk_level]
    fv = fv_of_sip(monthly_sip, annual_return, years)
    return {
        "inputs": {"monthly_sip": monthly_sip, "risk_level": risk_level, "years": years},
        "outputs": {"projected_corpus_fv": round(fv, 0)}
    }

@app.get("/projected_from_lumpsum")
def projected_from_lumpsum(
    lumpsum: float = Query(..., gt=0),
    risk_level: Literal["low","moderate","high"] = Query(...),
    years: int = Query(..., gt=0),
):
    annual_return = RISK_RETURN[risk_level]
    fv = fv_of_lumpsum(lumpsum, annual_return, years)
    return {
        "inputs": {"lumpsum": lumpsum, "risk_level": risk_level, "years": years},
        "outputs": {"projected_corpus_fv": round(fv, 0)}
    }
