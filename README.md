# WorldLens

Company performance forecasting: a composite 0–100 score per company and per forecast horizon (3 months → 5+ years), built from four pillars — Financials, Management, Risk & Opportunity, Geopolitical.

## Repository layout

| Path | Contents |
|---|---|
| `src/scoring_model_v2.py` | Financials pillar — sector-aware bands, winsorized ROE + ROIC cross-check, interest coverage / CET1 |
| `src/financials_calculator.py` | Financials Agent stage 2 (v0.1) — point-in-time validation, fixed ratio definitions, peer-derived p10/p90 bands, v2 scoring |
| `src/run_apple_2021q1.py` | First real-data run: Apple at T0 = 2021-03-31 from 10-K/10-Q filings (output in `results/`) |
| `tests/test_financials_calculator.py` | 11 acceptance tests for the calculator |
| `src/management_rubric_v2.py` | Management pillar — 5-factor rubric with horizon-dependent weights and test suite |
| `docs/MODEL_STATE.md` | Overall architecture, pillar formulas, validation results |
| `docs/intake_agent_spec.md` | Intake agent v0.2 — brief schema, clarifying questions, point-in-time rules, feasibility checks |
| `docs/financials_agent_spec.md` | Financials Agent v0.3 — 3-stage architecture, raw items, fixed ratio definitions, output contract, Apple 2021-Q1 real-data test |
| `docs/geopolitical_pillar.md` | Geopolitical pillar — Tailwind/Threat per area, horizon weights, optional threat gate, 7-company stress test |
| `docs/risk_opportunity_pillar.md` | Risk & Opportunity pillar — Risk/Opportunity indices, horizon weights, risk gate, 7-company stress test with and without gate |
| `docs/output_report_spec.md` | Final output spec v0.1 — relative forecast plus company narrative, new components, anti-bias rules, scope |

Run the models with `python3 src/scoring_model_v2.py` and `python3 src/management_rubric_v2.py`; run the tests with `PYTHONPATH=src python3 tests/test_financials_calculator.py` (no dependencies).

## License

This project is dual-licensed under the **GNU Affero General Public License v3.0 (AGPLv3)** and a **Commercial License**.

### 1. Open Source License (GNU AGPLv3)
You may use, modify, and distribute this software for free under the terms of the [GNU AGPLv3](LICENSE), provided that:
* Your entire application (including any modified or combined code, as well as server-side/network deployments) is also licensed and released as open source under the **GNU AGPLv3**.
* You retain all original copyright and license notices.

### 2. Commercial License
If you wish to use, modify, or integrate this software into a **proprietary, closed-source, or commercial application** without releasing your application's source code under the GNU AGPLv3, you must purchase a **Commercial License**.

* **To inquire about commercial licensing or request a quote:** Contact `[your-email@example.com]` or visit `[https://your-website.com]`.

---
*Note: By contributing to this repository, you agree that your contributions will be licensed under both the GNU AGPLv3 and our Commercial License terms.*


## Prova pilota
- `pilot/pilot_protocol.md` — protocollo della prova pilota (v0.1)
- `pilot/pilot_cases.csv` — 150 casi (30 aziende x 5 date T0), valutazioni e rendimenti ancora da compilare
