from datetime import date
from financials_calculator import (Item, run, score_ratios, derive_bands, ttm)

T0 = date(2021, 1, 4)
OK = date(2020, 11, 1)   # published before T0
LATE = date(2021, 3, 1)  # published after T0

def I(v, pub=OK, pe=date(2020, 9, 30)):
    return Item(v, pub, "test", pe)

# 1) Acceptance: the calculator must reproduce the validated v2 scores from the same ratios
s, _, _ = score_ratios("mega_cap_tech", dict(growth=8.0, margin=26.9, roe=151.9, roic=51.0, coverage=25, current_ratio=0.89))
assert s == 73.2, s
s, _, _ = score_ratios("consumer_staples", dict(growth=5.5, margin=27.8, roe=43.4, roic=19.6, coverage=10, current_ratio=1.10))
assert s == 61.3, s
s, _, _ = score_ratios("bank", dict(growth=3.0, margin=31.5, roe=17.0, capital=15.4))
assert s == 75.8, s

# 2) Raw path: ratios derived from line items with fixed definitions
raw = dict(revenue=I(110), revenue_prior=I(100), net_income=I(22), ebit=I(30), interest_expense=I(3),
           tax_rate=I(0.2), equity_begin=I(80), equity_end=I(90), debt_begin=I(40), debt_end=I(40),
           cash_begin=I(10), cash_end=I(20), current_assets=I(60), current_liabilities=I(40))
out = run("consumer_staples", T0, raw)
assert out["ratios"]["growth"] == 10.0 and out["ratios"]["margin"] == 20.0
assert out["ratios"]["coverage"] == 10.0 and out["ratios"]["current_ratio"] == 1.5
assert out["score"] is not None and out["coverage"] == 1.0, out

# 3) Point-in-time: an item published after T0 is dropped and flagged, never used
raw_late = dict(raw, revenue=I(110, pub=LATE))
out = run("consumer_staples", T0, raw_late)
assert "pit_violation:revenue" in out["flags"] and "growth" not in out["ratios"]

# 4) Negative equity (buyback-heavy / distressed): ROE not forced; falls back to ROIC
raw_neg = dict(raw, equity_begin=I(-5), equity_end=I(-10))
out = run("consumer_staples", T0, raw_neg)
assert "negative_equity" in out["flags"] and "roe" not in out["ratios"]

# 5) Too little data -> null, not a guess
out = run("consumer_staples", T0, dict(revenue=I(110), revenue_prior=I(100)))
assert out["score"] is None and "insufficient_data" in out["flags"]

# 6) Stale data flagged
raw_stale = dict(raw, revenue=I(110, pe=date(2019, 6, 30)))
assert "stale:revenue" in run("consumer_staples", T0, raw_stale)["flags"]

# 7) No interest expense -> coverage at band ceiling, flagged
raw_nodebt = dict(raw, interest_expense=I(0))
out = run("consumer_staples", T0, raw_nodebt)
assert out["subscores"]["debt_serviceability"] == 100.0 and "no_interest_expense" in out["flags"]

# 8) Bands: unknown sector without peer bands -> null; peer-derived bands need >=5 peers
assert run("aerospace", T0, raw)["score"] is None
assert derive_bands([dict(growth=1, margin=1, roe=1)] * 4) is None
b = derive_bands([dict(growth=g, margin=g, roe=g) for g in (0, 2, 4, 6, 8, 10)])
assert run("aerospace", T0, raw, bands=b)["score"] is not None

# 9) TTM helper
assert ttm(100, 30, 25) == 105

# 10) ROE saturated and ROIC unavailable -> flagged, not silent
out = run("mega_cap_tech", T0, dict(raw, net_income=I(60), equity_begin=I(20), equity_end=I(20), cash_begin=None, cash_end=None))
assert "roe_saturated_no_roic" in out["flags"], out

# 11) Opening/prior items are older by design: never flagged stale
raw_open = dict(raw, equity_begin=I(80, pe=date(2019, 12, 28)))
assert "stale:equity_begin" not in run("consumer_staples", T0, raw_open)["flags"]

print("all tests passed")
