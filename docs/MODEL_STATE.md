# Company performance forecasting model — session state

**Last updated:** 2026-12-19
**Status:** All four pillars (Financials, Management, Risk & Opportunity, Geopolitical) built, stress-tested, and validated. Top-level weight calibration methodology decided (constrained OLS regression on realized TSR, per horizon). Data-collection agent architecture confirmed (4 specialized pillar agents + shared intake agent + orchestrator + TSR module + weight-optimization module). Risk & Opportunity weights and risk gate confirmed 2026-12-19. Implementation reality: executable code exists only for the Financials pillar (v2 scoring + calculator, 11 tests, one real-data case: Apple 2021-03-31); the other pillars and all agents are specifications only. Next: design each component's internals and decide the calibration sample size.

## Overall architecture

Four pillars combine into a single composite performance score (0-100) per company, per forecast horizon:

```
Composite(T) = w_fin·P_fin + w_mgmt·P_mgmt + w_risk·P_risk + w_geo·P_geo
where w_fin + w_mgmt + w_risk + w_geo = 1   (user-adjustable in the eventual app)
T ∈ {3_month, 6_month, 1_year, 3_year, 5yr_plus}
```

- P_risk (Risk & Opportunity Balance) — **VALIDATED**, see `risk_opportunity_pillar.md`
- P_geo (Geopolitical Score) — **VALIDATED**, see `geopolitical_pillar.md`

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

---

## Pillar 3 — Risk & Opportunity Balance (VALIDATED)

Two independent scores (Risk Score, Opportunity Score), each built from 5 factors rated 1-5, converted to 0-100 indices, combined via horizon-dependent weighted formula. Short-term (3-6mo) is risk-dominant; medium-to-long term (1-5yr+) opportunity weight grows progressively.

Optional risk gate (`enable_risk_gate`, default off): caps score at 45 when any single risk factor = 5 (severe), caps at 65 when max risk factor = 4 (elevated), no cap when all factors ≤3.

Horizon weights confirmed (2026-12-19): 0.75/0.25, 0.65/0.35, 0.60/0.40, 0.45/0.55, 0.30/0.70 (risk/opportunity). Gate kept as is (cap on the maximum risk factor only; known limit: does not distinguish one factor at 4 from several, and creates ties at 65). Stress test with gate on: binding in 4 of 14 cells (TSMC at 1yr and 5yr+, Tesla and Novo Nordisk at 5yr+); TSMC at 5yr+ falls from first (78.8) to 65.0, tied with Tesla and below Apple (70.0). Qualitative ratings date from August 2026 and have not been re-researched.

Validated via stress test on 7 companies. TSMC was the key evidence case: geopolitical concentration risk was diluted by moderate averages elsewhere, letting AI chip demand opportunity dominate misleadingly — this is what motivated building the gate mechanism.

Full detail: `risk_opportunity_pillar.md`

---

## Pillar 4 — Geopolitical Score (VALIDATED)

### Structure
Dual score — **Tailwind** (public investment/bloc alignment) vs. **Threat** (conflict/sanctions/instability) — computed per macro geographic area and aggregated by real company exposure.

### Macro areas (8, standardized)
North America, Europe (EU+UK), **Russia** (standalone, always tracked separately — never folded into Europe/RoW, even when disclosure aggregates it, to avoid diluting a concentrated risk signal), China, Asia-Pacific ex-China, Middle East, Latin America, Africa/RoW.

### Exposure basis — codified rule (confirmed by Simone, 2026-08-12)
```
IF a single critical asset/input (plant, foundry, mine, sole supplier) is concentrated
>50% in one geographic area, AND that asset isn't quickly relocatable/substitutable
    → use PRODUCTION/STRATEGIC DEPENDENCY as the exposure basis
ELSE
    → use REVENUE MIX by area as the exposure basis
```
Applied: TSMC and Axelera AI (semiconductor production concentration) use production basis; the other 5 tested companies use revenue basis.

### Formula
```
TailwindIndex = Σ(area_weight × Tailwind_area) × 20
ThreatIndex   = Σ(area_weight × Threat_area) × 20
Geo_Score(h)  = w_threat(h) × (100 − ThreatIndex) + w_tailwind(h) × TailwindIndex
```

### Horizon weights
| Horizon | w_threat | w_tailwind |
|---|---|---|
| 3mo | 0.75 | 0.25 |
| 6mo | 0.65 | 0.35 |
| 1yr | 0.60 | 0.40 |
| 3yr | 0.45 | 0.55 |
| 5yr+ | 0.30 | 0.70 |

### Optional threat gate — `enable_threat_gate` (default off, thresholds confirmed as-is)
Fires when an area with weight ≥20% has: Threat=5 → cap 40; Threat=4 → cap 60 (single critical-asset exposure) or 65 (diffuse market exposure); otherwise no cap.

### Test results (7 companies, gate active)
| Company | Exposure basis | Geo@1yr | Geo@5yr+ |
|---|---|---|---|
| TSMC | Production | 30.9 | 40.0 (capped) |
| Axelera AI | Production/dependency | 57.0 | 60.0 (capped) |
| Novo Nordisk | Revenue | 32.4 | 35.7 |
| Datalogic | Revenue | 46.0 | 47.8 |
| Misitano & Stracuzzi | Revenue | 46.8 | 42.3 |
| Technogym | Revenue | 53.4 | 52.6 |
| Bending Spoons | Revenue | 66.0 | 67.3 |

Full detail and rationale per company: `geopolitical_pillar.md`

---

## Project objective and coherence check (2026-10-09)

**Objective (Simone):** a system that provides forecasts on any company, learns from historical data of known companies, and updates itself over time.

**Coherence of the current design with that objective — gaps found (open, no decision taken yet):**
1. **Output is a score, not a forecast.** The formal output defined so far is a composite score 0-100 per horizon. No component maps score -> forecast (expected relative return + uncertainty). Needs a calibration layer, only after showing the score ranks companies correctly (rank correlation, best vs worst quintile).
2. **"Learning" covers only the 4 top-level weights.** Sub-weights per horizon (Management, Risk & Opportunity, Geopolitical) and the rubrics are hand-set. Learning more with limited data risks overfitting; hand-set values could be kept as priors.
3. **"Updates over time" is not designed.** The feedback module is specified as a one-off regression. Missing: forecast log (inputs, rubric versions, brief), outcome matching when horizons mature, refit cadence and window, weight versioning, drift/calibration monitoring.
4. **Live forecasts are the clean dataset.** Backtest data are exposed to LLM hindsight leakage; forecasts logged live are true out-of-sample. Short horizons mature fast, 5-year ones will rely on backtest data for years.
5. **"Any company" is aspirational.** Unlisted companies can be scored but not validated; insurers/REITs/asset managers excluded in v1; small caps with sparse data; bands need >=5 peers. Each forecast needs an explicit coverage/confidence flag.
6. **Target scale:** TSR is a percentage, scores are 0-100; the target should be standardized (rank or excess return vs benchmark) before regression.

**Decisions (Simone, 2026-10-09), resolving gaps 1 and 6 and fixing scope:**
- Forecast is **relative** (excess return vs a benchmark, with interval), not absolute.
- Final output has two parts: a synthetic relative forecast and a **storytelling** section (what the company does, vision, key people, product strengths, using pillar data). See `output_report_spec.md` (draft v0.1): narrative explains the forecast but cannot change it; live mode only; anti-bias rules.
- New components implied: Profile Agent, forecast calibration layer, Report Agent.
- **Scope (revised 2026-10-09):** (A) tangible-goods companies, (B) B2C software, (C) professional B2B software essential to product companies (CAD, simulation, PLM, EDA). Out: finance, horizontal enterprise software, cloud, IT services, telecom, ad-funded platforms, content streaming. JPMorgan out; Bending Spoons in (class B, live only: listed July 2026, no backtest history). **Financials v2 has never been validated on software** (negative equity, deferred revenue, SBC, acquisition-driven growth): stress test on 2-3 software companies required before including them in the sample.

## Design change (Simone, 2026-12-19): four separate judgments instead of one weighted score

- The four pillars are treated as **independent judgments**: each agent works on its own and does not see the others. Independent as method; in practice the results are correlated (good management tends to go with good financials), so this is not a statistical independence claim.
- **Final output = four separate judgments**, each with its own explanation, plus a synthesis saying where they agree and where they disagree. The forecast is a **band/range**, not a single number.
- The **composite score with weights stays as an optional view**, with weights chosen by the reader (slider). Estimated fixed weights are no longer a required output.
- The **constrained OLS weight calibration is now optional**; the large sample is no longer a blocking prerequisite. This supersedes the earlier plan that treated a calibrated composite as the main deliverable (see the calibration items below, which become optional).
- **New primary validation question:** does each pillar, taken alone, rank companies well? Measured four times, once per pillar (rank correlation with later relative return, best vs worst quintile). A small pilot (~30 companies, annual T0, ~150 cases) gives a first indication, **not statistical proof**: a weak signal (rank correlation around 0.05) needs thousands of independent observations to be confirmed.
- The company narrative is built on the four judgments and their agreement/disagreement.
- **Still open:** how each pillar's score is turned into a relative-return band (calibration layer per pillar), and the synthesis rule for agreement/disagreement.

## Next session — pick up here

1. **Data-collection agent architecture — CONFIRMED (2026-08-12).** Five components, to be designed/built in upcoming sessions:

   a. **4 pillar data-collection agents** (specialized, not one generic agent) — Financials Agent, Management Agent, Risk & Opportunity Agent, Geopolitical Agent. Rationale: source types and rigor requirements differ sharply per pillar (Financials = structured historical filings, low hindsight-bias risk; Management/Risk/Geopolitical = qualitative narrative research, high hindsight-bias risk) — specialized prompts calibrate point-in-time rigor per domain instead of one generic prompt being weak everywhere.

   b. **Shared intake/spec agent** — takes the input prompt (company + T0 date + horizons needed), asks clarifying questions, and dispatches structured requests to the 4 pillar agents. Also carries the shared point-in-time discipline (the "reason as if situated at T0, no hindsight" rule) so all 4 pillar agents apply it consistently rather than each interpreting it independently.

   c. **Orchestrator agent** — coordinates execution across the 4 pillar agents (+ the TSR module below), aligns their outputs per company × T0 × horizon into unified rows ready for regression.

   d. **Realized-returns (TSR) module** — separate from the 4 pillar agents, since it's pure historical market data (price + dividends), not AI research. Feeds the regression's target variable. Simplest piece to automate; must also help address survivorship bias (include delisted/underperforming companies, not just current winners).

   e. **Weight-optimization / feedback ("retroazione") module** — takes the assembled dataset (4 pillar scores + realized TSR per company/T0/horizon) and runs the constrained OLS regression (w≥0, Σw=1) per horizon to compute the calibrated top-level weights. This closes the loop from raw data collection back into the weight calibration step defined earlier.

   **Intake agent — design closed (2026-10-09), see `intake_agent_spec.md` v0.2:** emits a structured brief (company, T0, horizons, sector band + peers at T0, pinned rubric versions, leakage/sparsity flags) with an 8-rule point-in-time discipline shared by all pillar agents (publication date not period date, as-originally-reported data, null instead of hindsight estimates). Decisions: T0 at quarter-ends; "5yr+" fixed at exactly 5 years; TSR in local currency; sealed post-T0 blocklist deferred past v1; overlapping return windows handled in the regression module. Date validator + hindsight-language scan sit with the orchestrator.

   **Financials agent — design closed (2026-10-09), see `financials_agent_spec.md` v0.3:** 3 stages (LLM extractor of raw line items with source + publication date; deterministic calculator `financials_calculator.py` with fixed ratio definitions and unchanged v2 scoring; LLM rationale constrained to the data). Decisions: TTM with fiscal-year fallback; sector bands = p10/p90 of >=5 peers at T0 (null otherwise); insurers/REITs/asset managers excluded from first sample; min 3 sub-scores. Calculator passes 9 acceptance tests (reproduces v2: Apple 73.2, KO 61.3, JPM 75.8). Known caveat: v2 validation used vendor-quoted ratios, so re-baseline from raw filings is pending; stage 1 (extractor) untested on real data.

   **Financials agent — first real-data test (2026-10-09):** Apple at T0 = 2021-03-31, from 10-K FY2020 + 10-Q Q1 FY2021 + 10-Q Q1 FY2020 (all filed <= T0). Score 72.3 vs 73.2 with vendor ratios (v2): small shift. Findings: "cash" in ROIC must be cash & equivalents only (including marketable securities makes invested capital negative -> ROIC undefined, score 74.8); flag `roe_saturated_no_roic` added; opening-balance items exempt from staleness check; extraction needs 4 documents; data at quarter-end T0 are ~3 months old. Test was manual (not an automated extractor) and on an easy case. Pending Simone's confirmation: cash definition.

   **Not yet decided:** internal design of the other components (prompts, question sets for the intake agent, exact orchestration logic), and sample scope (deferred, per earlier decision). These are the next design tasks.

2. Once historical data is available: run the 5 constrained OLS regressions, inspect coefficient stability and whether any pillar gets floored to w=0 in any horizon (informative, not necessarily an error).
3. Composite-score stress test across the full company set with calibrated weights — sanity-check Composite(T) behaves sensibly across horizons for companies already profiled.
4. Only after weight calibration is validated → move to building the actual application (company list management, AI research automation with sourced rationale, weight sliders, "discover companies" AI feature, persistent storage).

## Files (cumulative across sessions)
- `scoring_model_v1.py` — naive fixed-threshold financials model (superseded, kept for reference)
- `scoring_model_v2.py` — sector-aware financials model with ROIC cross-check (current version)
- `management_rubric_v1.py` — initial 5-factor management rubric (superseded)
- `management_rubric_v2.py` — management rubric + horizon-based weights + full 8-company test suite (current version)
- `risk_opportunity_pillar.md` — Risk & Opportunity Balance pillar, full design + 7-company stress test
- `financials_agent_spec.md` — Financials Agent spec v0.3 (3 stages, ratio definitions, output contract)
- `financials_calculator.py` + `test_financials_calculator.py` — deterministic calculator stage and 11 acceptance tests
- `run_apple_2021q1.py` + `apple_2021-03-31_financials.json` — first real-data run (Apple, T0 2021-03-31)
- `output_report_spec.md` — final output spec v0.1 (synthesis + storytelling, new components, anti-bias rules, product-company scope)
- `intake_agent_spec.md` — intake agent spec v0.2 (brief schema, clarifying questions, point-in-time rules, feasibility checks)
- `geopolitical_pillar.md` — Geopolitical Score pillar, full design + 7-company stress test (updated 2026-08-12: exposure-basis criterion codified, Russia added as standalone area, gate thresholds confirmed)
