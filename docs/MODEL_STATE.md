# Company performance forecasting model — session state

**Last updated:** 2026-08-05
**Status:** Financials and Management pillars built and stress-tested. Risk & Opportunity and Geopolitical pillars not yet started.

## Overall architecture

Four pillars combine into a single composite performance score (0-100) per company, per forecast horizon:

```
Composite(T) = w_fin·P_fin + w_mgmt·P_mgmt + w_risk·P_risk + w_geo·P_geo
where w_fin + w_mgmt + w_risk + w_geo = 1   (user-adjustable in the eventual app)
T ∈ {3_month, 6_month, 1_year, 3_year, 5yr_plus}
```

- P_risk (Risk & Opportunity Balance) — **not yet designed**
- P_geo (Geopolitical Score) — **not yet designed**

Data source model (agreed direction, not yet implemented): the eventual app will use an AI research step (Claude + live web search) to populate every sub-metric for a company, always returning value/score + rationale + source, with every field remaining manually editable by the user afterward.

---

## Pillar 1 — Financials (VALIDATED)

### Formula
```
P_fin = mean(S_growth, S_margin, S_roe, S_leverage, S_liquidity*)

scale(x, lo, hi) = clamp((x-lo)/(hi-lo) * 100, 0, 100)

S_growth  = scale(rev_growth_pct, sector_band.growth)
S_margin  = scale(net_margin_pct, sector_band.margin)

S_roe_raw = scale(min(roe_pct, sector_band.roe_max * 1.5), sector_band.roe)
S_roe     = S_roe_raw                                        if S_roe_raw < 95
          = 0.5 * S_roe_raw + 0.5 * scale(roic_pct, 5, 55)    if S_roe_raw >= 95
            (ROIC cross-check only fires on saturation, non-bank sectors only)

S_leverage = scale(CET1_capital_ratio_pct, 8, 16)   if sector == "bank"
           = scale(interest_coverage, 2, 20)         otherwise (fallback: scale_inverse(debt_equity, 0, 3))

S_liquidity = scale(current_ratio, 0.4, 2.0)   -- omitted entirely for banks
```

### Sector bands (illustrative placeholders — should be sourced from live peer data in the real app)
```python
SECTOR_BANDS = {
    "mega_cap_tech":     dict(growth=(-5, 20), margin=(5, 30),  roe=(10, 40)),
    "consumer_staples":  dict(growth=(-2, 12), margin=(5, 25),  roe=(10, 35)),
    "bank":              dict(growth=(-5, 10), margin=(15, 35), roe=(8, 20)),
}
```

### Failure modes found and fixed (in order discovered)
1. **Fixed global thresholds break on real data.** Naive v1 penalized Apple (current ratio 0.89, D/E 1.52) despite these being a deliberate negative-working-capital strategy, not distress. Fixed with sector-specific bands.
2. **ROE saturates and erases real differences.** Apple (151.9% ROE) and Coca-Cola (43.4% ROE) both hit the scoring ceiling and scored identically. Fixed with an ROIC cross-check that activates only when the ROE sub-score saturates (>=95), blending 50/50 with a scale(ROIC, 5, 55) score.
3. **Metric definitions aren't standardized across data sources.** JPMorgan's D/E ratio was quoted as 1.38, 1.42, 2.60, and 3.20 across different providers depending on what counts as "debt" — a 2x+ swing from source choice alone. Mitigated by preferring interest coverage (ability to service debt) over raw D/E for non-banks, and by using regulatory capital ratios (CET1) for banks instead of D/E/current ratio, which don't apply meaningfully to bank balance sheets.

### Test results (real 2025 data)
| Company | Sector | Financials score |
|---|---|---|
| JPMorgan Chase | bank | 75.8 |
| Apple | mega_cap_tech | 73.2 |
| Coca-Cola | consumer_staples | 61.3 |

**Open item:** sector bands are currently hardcoded illustrative placeholders. Real implementation should pull 2-3 live sector peers per company at research time to set bands empirically.

---

## Pillar 2 — Management Expertise (VALIDATED)

### Rubric
5 sub-factors, each scored 1-5 (by AI research with rationale+source, manually overridable):
- **track_record** — proven execution/performance of current leadership
- **succession_quality** — orderliness, clarity, and stability of the succession process (deliberately separate from tenure — see failure mode #1 below)
- **capital_allocation** — discipline in buybacks/dividends/M&A/reinvestment
- **governance** — board independence, concentration of power, legal/regulatory red flags
- **insider_ownership** — alignment via personal stake

### Formula
```
P_mgmt(T) = [ sum(w_j(T) * r_j for j in factors) ] / 5 * 100
r_j in {1,2,3,4,5}
sum(w_j(T)) = 1, preset per horizon T
```

### Horizon-dependent weight presets
| Factor | 3mo | 6mo | 1yr | 3yr | 5yr+ |
|---|---|---|---|---|---|
| track_record | 0.30 | 0.28 | 0.25 | 0.20 | 0.15 |
| succession_quality | 0.15 | 0.20 | 0.20 | 0.25 | 0.25 |
| capital_allocation | 0.25 | 0.22 | 0.20 | 0.20 | 0.20 |
| governance | 0.20 | 0.20 | 0.20 | 0.20 | 0.25 |
| insider_ownership | 0.10 | 0.10 | 0.15 | 0.15 | 0.15 |

Rationale: near-term forecasts weight current execution + live red flags most; long-term forecasts weight succession/governance most, since those risks compound over time rather than being immediately visible.

### Failure mode found and fixed
**Conflating tenure with succession quality inverts the real risk ranking.** Raw CEO tenure alone would rank JPMorgan's Dimon (20yrs) above Apple's Cook (14yrs, mid-transition) — but Apple's transition is a clean, unanimous, long-planned handoff with a named successor, while JPMorgan has had two consecutive heirs-apparent withdraw and no successor named as of Aug 2026 despite years of signaling. Fixed by splitting "track record" (backward-looking, proven performance) from "succession quality" (forward-looking, process risk) into separate sub-factors.

### Test results (raw 1-5 sub-scores, real situations researched as of Aug 2026)
| Company | track_record | succession | capital_alloc | governance | insider_own |
|---|---|---|---|---|---|
| Apple | 5 | 5 | 5 | 4 | 3 |
| JPMorgan Chase | 5 | 2 | 5 | 3 | 5 |
| Coca-Cola | 4 | 4 | 5 | 4 | 2 |
| Boeing | 3 | 3 | 2 | 2 | 2 |
| Tesla | 4 | 1 | 2 | 1 | 5 |
| Datalogic | 4 | 3 | 3 | 3 | 5 |
| Technogym | 5 | 2 | 4 | 3 | 5 |
| Misitano & Stracuzzi | 2 | 3 | 2 | 3 | 5 |

### Composite scores by horizon
| Company | 3mo | 6mo | 1yr | 3yr | 5yr+ | Pattern |
|---|---|---|---|---|---|---|
| Apple | 92.0 | 92.0 | 90.0 | 90.0 | 89.0 | Flat, uniformly strong |
| JPMorgan | 83.0 | 80.0 | 80.0 | 77.0 | 75.0 | Declining — slow-burn succession risk |
| Coca-Cola | 81.0 | 80.4 | 78.0 | 78.0 | 78.0 | Flat, stable |
| Boeing | 49.0 | 49.6 | 49.0 | 49.0 | 48.0 | Flat — broad-based distress, not horizon-sensitive |
| Tesla | 51.0 | 49.2 | 51.0 | 48.0 | 45.0 | Declining — governance/succession risk compounds |
| Datalogic | 70.0 | 69.6 | 71.0 | 70.0 | 69.0 | Flat — succession already proven once (2017) |
| Technogym | 78.0 | 75.6 | 76.0 | 73.0 | 71.0 | Declining — succession never yet tested (40+yr founder-CEO) |
| Misitano & Stracuzzi | 53.0 | 54.0 | 57.0 | 58.0 | 59.0 | **Rising** — weak near-term execution, comparatively stronger structural/governance signals |

Seven distinct, explainable score trajectories validate that the horizon-reweighting mechanism responds sensibly to real, different risk profiles rather than producing arbitrary noise.

---

## Next session — pick up here

1. Design and stress-test **Risk & Opportunity Balance** pillar (net score, opportunity minus risk, or ratio-based — TBD).
2. Design and stress-test **Geopolitical Score** pillar (likely referencing GPR Index / World Bank governance indicators + revenue-by-region exposure).
3. Decide top-level pillar weights (w_fin, w_mgmt, w_risk, w_geo) — confirmed direction: adjustable in-app, possibly also horizon-dependent like the management sub-weights.
4. Only after all 4 pillars are validated → move to building the actual application (company list management, AI research automation with sourced rationale, weight sliders, "discover companies" AI feature, persistent storage).

## Files in this session
- `scoring_model_v1.py` — naive fixed-threshold financials model (superseded, kept for reference)
- `scoring_model_v2.py` — sector-aware financials model with ROIC cross-check (current version)
- `management_rubric_v1.py` — initial 5-factor management rubric (superseded)
- `management_rubric_v2.py` — management rubric + horizon-based weights + full 8-company test suite (current version)
