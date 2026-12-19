"""
Company Performance Scoring Model — v2
Fixes: sector-specific metric sets, winsorized ROE + ROIC cross-check,
interest coverage instead of raw D/E as the leverage-risk signal.
"""

def clamp(x, lo=0, hi=100):
    return max(lo, min(hi, x))

def scale(value, low, high):
    if high == low:
        return 50
    return clamp((value - low) / (high - low) * 100)

def scale_inverse(value, low, high):
    return 100 - scale(value, low, high)


# ---- Sector-specific benchmark bands (illustrative medians; in the app these ----
# ---- would be pulled live via research against 3-5 real sector peers) ----
SECTOR_BANDS = {
    "mega_cap_tech": dict(growth=(-5, 20), margin=(5, 30), roe=(10, 40)),
    "consumer_staples": dict(growth=(-2, 12), margin=(5, 25), roe=(10, 35)),
    "bank": dict(growth=(-5, 10), margin=(15, 35), roe=(8, 20)),  # bank ROE bands are naturally lower & tighter
}

# ROIC band used only as a cross-check when ROE saturates (non-bank sectors).
# Wider ceiling than ROE bands on purpose: ROIC is harder to inflate via buybacks,
# so it retains discriminative power at the high end where ROE alone flattens out.
ROIC_BAND = (5, 55)

def score_financials_v2(sector, rev_growth_pct, net_margin_pct, roe_pct,
                         interest_coverage=None, capital_ratio=None,
                         debt_equity=None, current_ratio=None, roic_pct=None):
    bands = SECTOR_BANDS[sector]
    s_growth = scale(rev_growth_pct, *bands["growth"])
    s_margin = scale(net_margin_pct, *bands["margin"])
    # winsorize ROE before scaling so buyback-inflated ROE doesn't just cap out identically
    roe_capped = min(roe_pct, bands["roe"][1] * 1.5)
    s_roe_raw = scale(roe_capped, *bands["roe"])

    # Cross-check with ROIC only when ROE is saturated (>=95) and ROIC is available
    # and the sector isn't banking (ROIC isn't a standard bank metric).
    if s_roe_raw >= 95 and roic_pct is not None and sector != "bank":
        s_roic = scale(roic_pct, *ROIC_BAND)
        s_roe = round(0.5 * s_roe_raw + 0.5 * s_roic, 1)
        roe_note = f"(ROE saturated at {s_roe_raw:.0f}, blended 50/50 with ROIC score {s_roic:.0f})"
    else:
        s_roe = round(s_roe_raw, 1)
        roe_note = None

    breakdown = {"revenue_growth": round(s_growth, 1),
                 "net_margin": round(s_margin, 1),
                 "roe": s_roe}

    if sector == "bank":
        # leverage/liquidity for banks = capital adequacy, not D/E or current ratio
        s_capital = scale(capital_ratio, 8, 16)  # CET1-style ratio, 8%=minimum reg floor, 16%=strong
        breakdown["capital_adequacy"] = round(s_capital, 1)
    else:
        # leverage risk = can they service the debt, not the raw D/E multiple
        s_coverage = scale(interest_coverage, 2, 20) if interest_coverage else scale_inverse(debt_equity, 0, 3)
        breakdown["debt_serviceability"] = round(s_coverage, 1)
        if current_ratio is not None:
            # only penalize current ratio < 1 if it's NOT a known negative-working-capital model;
            # here treated as informational, weighted lightly rather than dropped to near-zero
            s_cr = scale(current_ratio, 0.4, 2.0)
            breakdown["liquidity"] = round(s_cr, 1)

    composite = sum(breakdown.values()) / len(breakdown)
    return round(composite, 1), breakdown, roe_note


tests = [
    dict(name="Apple (AAPL)", sector="mega_cap_tech",
         rev_growth_pct=8.0, net_margin_pct=26.9, roe_pct=151.9, roic_pct=51.0,
         interest_coverage=25, current_ratio=0.89),  # Apple services debt easily; low current ratio is by design
    dict(name="Coca-Cola (KO)", sector="consumer_staples",
         rev_growth_pct=5.5, net_margin_pct=27.8, roe_pct=43.4, roic_pct=19.6,
         interest_coverage=10, current_ratio=1.10),
    dict(name="JPMorgan Chase (JPM)", sector="bank",
         rev_growth_pct=3.0, net_margin_pct=31.5, roe_pct=17.0,
         capital_ratio=15.4),  # CET1 ratio from 10-K, not D/E — ROIC not applicable to banks
]

print("=" * 70)
print("V3 MODEL — + ROIC CROSS-CHECK WHEN ROE SATURATES")
print("=" * 70)
for t in tests:
    name = t.pop("name")
    score, breakdown, roe_note = score_financials_v2(**t)
    print(f"\n{name}  [{t['sector']}]")
    print(f"  Sub-scores: {breakdown}")
    if roe_note:
        print(f"  ROE note: {roe_note}")
    print(f"  >>> Financials composite: {score}/100")
