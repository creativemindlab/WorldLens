"""
Financials Agent — stage 2: deterministic calculator (v0.1)

The LLM stage (extractor) only collects raw line items with source + publication date.
Everything below is plain code: point-in-time validation, ratio derivation with FIXED
definitions, and the v2 scoring logic (sector bands, ROIC cross-check on ROE saturation,
CET1 for banks). No LLM judgment touches a number.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date

# ---- v2 scoring primitives (unchanged) ----
def clamp(x, lo=0.0, hi=100.0):
    return max(lo, min(hi, x))

def scale(value, low, high):
    if high == low:
        return 50.0
    return clamp((value - low) / (high - low) * 100)

SECTOR_BANDS = {  # validated v2 placeholders; used only as fallback for these 3 sectors
    "mega_cap_tech":    dict(growth=(-5, 20), margin=(5, 30),  roe=(10, 40)),
    "consumer_staples": dict(growth=(-2, 12), margin=(5, 25),  roe=(10, 35)),
    "bank":             dict(growth=(-5, 10), margin=(15, 35), roe=(8, 20)),
}
ROIC_BAND = (5, 55)
STALE_DAYS = 450          # period_end older than this at T0 -> flag "stale"
MIN_SUBSCORES = 3         # below this the pillar is null, not guessed
TAX_DEFAULT, TAX_MAX = 0.21, 0.35
OPENING_ITEMS = {"revenue_prior", "equity_begin", "debt_begin", "cash_begin"}


@dataclass
class Item:
    value: float
    published: date            # publication date of the source document
    source: str                # URL or filing id
    period_end: date | None = None


def ttm(fy: float, ytd_current: float, ytd_prior: float) -> float:
    """Trailing twelve months from last fiscal year + current YTD - prior-year YTD."""
    return fy + ytd_current - ytd_prior


# ---- peer-derived bands (proposed method, see spec) ----
def _percentile(sorted_vals, q):
    k = (len(sorted_vals) - 1) * q / 100
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)

def derive_bands(peers: list[dict], min_peers: int = 5):
    """peers: dicts with growth, margin, roe (as of T0). Returns p10/p90 bands or None."""
    if len(peers) < min_peers:
        return None
    out = {}
    for k in ("growth", "margin", "roe"):
        v = sorted(p[k] for p in peers)
        out[k] = (_percentile(v, 10), _percentile(v, 90))
    return out


# ---- stage 2a: point-in-time validation ----
def clean_items(raw: dict, t0: date):
    vals, flags = {}, []
    for k, it in raw.items():
        if it is None:
            continue
        if it.published > t0:
            flags.append(f"pit_violation:{k}")     # item dropped, never used
            continue
        # staleness only for end-of-window items: prior/begin items are 12 months older by design
        if it.period_end and k not in OPENING_ITEMS and (t0 - it.period_end).days > STALE_DAYS:
            flags.append(f"stale:{k}")
        vals[k] = it.value
    return vals, flags


# ---- stage 2b: ratios with fixed definitions ----
def derive_ratios(sector: str, v: dict, flags: list):
    r = {}
    if v.get("revenue_prior"):
        if "revenue" in v:
            r["growth"] = (v["revenue"] / v["revenue_prior"] - 1) * 100
    if v.get("revenue") and "net_income" in v:
        r["margin"] = v["net_income"] / v["revenue"] * 100
    if all(k in v for k in ("net_income", "equity_begin", "equity_end")):
        avg_eq = (v["equity_begin"] + v["equity_end"]) / 2
        if avg_eq > 0:
            r["roe"] = v["net_income"] / avg_eq * 100
        else:
            flags.append("negative_equity")        # ROE undefined, not forced
    if sector == "bank":
        if "cet1_ratio" in v:
            r["capital"] = v["cet1_ratio"]
        return r
    need = ("ebit", "debt_begin", "debt_end", "equity_begin", "equity_end", "cash_begin", "cash_end")
    if all(k in v for k in need):
        tax = min(max(v.get("tax_rate", TAX_DEFAULT), 0.0), TAX_MAX)
        ic = ((v["debt_begin"] + v["equity_begin"] - v["cash_begin"]) +
              (v["debt_end"] + v["equity_end"] - v["cash_end"])) / 2
        if ic > 0:
            r["roic"] = v["ebit"] * (1 - tax) / ic * 100
    if "ebit" in v and "interest_expense" in v:
        if v["interest_expense"] <= 0:
            r["coverage"] = 20.0                   # band ceiling
            flags.append("no_interest_expense")
        else:
            r["coverage"] = v["ebit"] / v["interest_expense"]
    if v.get("current_liabilities") and "current_assets" in v:
        r["current_ratio"] = v["current_assets"] / v["current_liabilities"]
    return r


# ---- stage 2c: scoring (v2 logic) ----
def score_ratios(sector: str, r: dict, bands: dict | None = None, flags: list | None = None):
    flags = flags if flags is not None else []
    b = bands or SECTOR_BANDS.get(sector)
    if b is None:
        flags.append("no_bands")
        return None, {}, 0.0
    sub = {}
    if "growth" in r:
        sub["revenue_growth"] = scale(r["growth"], *b["growth"])
    if "margin" in r:
        sub["net_margin"] = scale(r["margin"], *b["margin"])
    if "roe" in r:
        s = scale(min(r["roe"], b["roe"][1] * 1.5), *b["roe"])
        if s >= 95 and r.get("roic") is not None and sector != "bank":
            s = 0.5 * s + 0.5 * scale(r["roic"], *ROIC_BAND)
        elif s >= 95 and sector != "bank":
            flags.append("roe_saturated_no_roic")   # saturation without the ROIC cross-check
        sub["roe"] = s
    elif sector != "bank" and r.get("roic") is not None:
        sub["roe"] = scale(r["roic"], *ROIC_BAND)
        flags.append("roe_from_roic")
    if sector == "bank":
        if "capital" in r:
            sub["capital_adequacy"] = scale(r["capital"], 8, 16)
    else:
        if "coverage" in r:
            sub["debt_serviceability"] = scale(r["coverage"], 2, 20)
        if "current_ratio" in r:
            sub["liquidity"] = scale(r["current_ratio"], 0.4, 2.0)
    sub = {k: round(x, 1) for k, x in sub.items()}
    expected = 4 if sector == "bank" else 5
    cov = len(sub) / expected
    if len(sub) < MIN_SUBSCORES:
        flags.append("insufficient_data")
        return None, sub, cov
    return round(sum(sub.values()) / len(sub), 1), sub, cov


def run(sector: str, t0: date, raw: dict, bands: dict | None = None) -> dict:
    vals, flags = clean_items(raw, t0)
    ratios = derive_ratios(sector, vals, flags)
    score, sub, cov = score_ratios(sector, ratios, bands, flags)
    return dict(sector=sector, t0=t0.isoformat(), ratios={k: round(x, 2) for k, x in ratios.items()},
                subscores=sub, score=score, coverage=round(cov, 2), flags=flags)
