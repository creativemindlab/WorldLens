"""
Management Expertise Rubric — v2
Adds forecast-horizon-based weight presets, stress-tested against Boeing
(real recent governance/capital crisis + active turnaround under new CEO).
"""

def score_management(track_record, succession_quality, capital_allocation,
                      governance, insider_ownership, weights):
    factors = {
        "track_record": track_record,
        "succession_quality": succession_quality,
        "capital_allocation": capital_allocation,
        "governance": governance,
        "insider_ownership": insider_ownership,
    }
    composite = sum(factors[k] * weights[k] for k in factors) / 5 * 100
    return round(composite, 1), factors


# ---- Horizon-based weight presets ----
# Rationale:
# - Short horizons (3-6mo): near-term execution + any live governance/legal red flags dominate.
#   Succession only matters if a transition is actively imminent.
# - Medium (1yr): more balanced; succession starts to matter as its effects begin to surface.
# - Long (3yr, 5yr+): succession quality and governance structure compound over time and become
#   the dominant predictors, while today's track record fades in relevance.
HORIZON_WEIGHTS = {
    "3_month":  dict(track_record=0.30, succession_quality=0.15, capital_allocation=0.25, governance=0.20, insider_ownership=0.10),
    "6_month":  dict(track_record=0.28, succession_quality=0.20, capital_allocation=0.22, governance=0.20, insider_ownership=0.10),
    "1_year":   dict(track_record=0.25, succession_quality=0.20, capital_allocation=0.20, governance=0.20, insider_ownership=0.15),
    "3_year":   dict(track_record=0.20, succession_quality=0.25, capital_allocation=0.20, governance=0.20, insider_ownership=0.15),
    "5yr_plus": dict(track_record=0.15, succession_quality=0.25, capital_allocation=0.20, governance=0.25, insider_ownership=0.15),
}

for h, w in HORIZON_WEIGHTS.items():
    assert abs(sum(w.values()) - 1.0) < 1e-9, f"{h} weights don't sum to 1.0"


# ---- Raw 1-5 sub-scores per company (unchanged regardless of horizon — only weights shift) ----
raw_scores = {
    "Apple": dict(track_record=5, succession_quality=5, capital_allocation=5, governance=4, insider_ownership=3),
    "JPMorgan Chase": dict(track_record=5, succession_quality=2, capital_allocation=5, governance=3, insider_ownership=5),
    "Coca-Cola": dict(track_record=4, succession_quality=4, capital_allocation=5, governance=4, insider_ownership=2),
    "Boeing": dict(
        track_record=3,        # Ortberg (CEO since Aug 2024): real early turnaround discipline
                                # (halted "travelled work," 85% tool-loss reduction, Farnborough 2026
                                # order win over Airbus) but only ~2yrs in — short sample
        succession_quality=3,  # predecessor (Calhoun) was ousted amid the 737 MAX door-plug crisis;
                                # Ortberg's own installation was itself crisis-driven, not routine —
                                # situation is now stabilized but the recent history is a real flag
        capital_allocation=2,  # $53.3B debt load, debt-to-capital ratio breaching covenant thresholds,
                                # required emergency $21B equity issuance to delever
        governance=2,          # $445M DOJ fine for compliance lapses; safety-culture failures are the
                                # root cause of the entire crisis, even as reforms are underway
        insider_ownership=2,   # recent external hire, limited accumulated personal stake so far
    ),
    "Tesla": dict(
        track_record=4,        # Musk delivered extraordinary long-run value creation (met all 12
                                # tranches of the 2018 package, built category-defining EV company),
                                # though 2025 saw declining core EV revenue amid brand damage
        succession_quality=1,  # explicitly no plan: Musk has said he'll remain CEO "in 5 years unless
                                # I die"; board only required a vague non-binding succession "framework"
                                # as a late add-on to unlock final pay tranches — no named candidate,
                                # no timeline, first time this has even been required
        capital_allocation=2,  # pay package alone dilutes shareholders up to ~12% of the company;
                                # capital increasingly directed at speculative moonshot targets
                                # (robotaxis, Optimus, $8.5T market-cap goal) over disciplined returns
        governance=1,          # Delaware Court of Chancery found the board's negotiation of Musk's pay
                                # was a "textbook governance failure" lacking independence; both major
                                # proxy advisors (ISS, Glass Lewis) recommended voting against the
                                # $1T package; board reincorporated in Texas partly to escape that
                                # scrutiny — this is adjudicated fact, not speculation
        insider_ownership=5,   # ~18% voting stake growing toward ~29% — exceptionally high alignment
    ),
    "Datalogic": dict(
        track_record=4,        # Valentina Volta, CEO since 2017 (~9yrs), stable leadership of a
                                # 50+ year old family industrial business, ~€494M revenue, no scandals
        succession_quality=3,  # notably: the LAST generational succession (founder Romano Volta ->
                                # daughter Valentina, 2017) was already executed cleanly and has held
                                # for ~9 years — a real positive data point. But the NEXT succession
                                # pathway isn't publicly defined, and family control structures often
                                # lack the formal external process bigger caps are pushed toward
        capital_allocation=3,  # no red flags found, but limited public disclosure detail available on
                                # capital allocation discipline specifically — scored conservatively
                                # pending better data, not a confirmed strength
        governance=3,          # concentrated control via increased-voting-rights shares (Volta family,
                                # via Hydra S.p.A., holds ~78.5% of voting rights though economic
                                # ownership is lower) — legal under Italian loyalty-share rules, and
                                # counterbalanced by a real independent-director presence on the board,
                                # but still a genuine control concentration
        insider_ownership=5,   # founder family holds dominant voting and economic stake
    ),
    "Technogym": dict(
        track_record=5,        # Nerio Alessandri: founded 1983, ~20% revenue CAGR since inception per
                                # company IR materials, built global category leadership from a garage
        succession_quality=2,  # unlike Datalogic, no generational transition has occurred or been
                                # signaled — founder still holds combined Chairman+CEO role after 40+
                                # years with no named successor found in public disclosure; family
                                # members sit on the board but no formal succession framework surfaced
        capital_allocation=4,  # consistent dividend track record, funded decades of organic global
                                # growth without evident debt distress
        governance=3,          # combined Chairman+CEO role concentrates power in one person (the same
                                # structural flag raised for Dimon at JPMorgan), plus family board
                                # representation — moderate concentration risk, no adjudicated failures
        insider_ownership=5,   # founder/family holds a dominant, highly concentrated stake
    ),
    "Misitano & Stracuzzi": dict(
        track_record=2,        # independent analyst coverage (Robin Research) explicitly describes a
                                # "poor track record," and the stock trades at ~10x forward earnings vs.
                                # 17-30x for listed peers — a real, externally-flagged discount, not
                                # model speculation
        succession_quality=3,  # fourth-generation family control, with key roles held since 1995/2001/
                                # 2002 (20+ yr tenures) — stable in the current seat, but no fifth-
                                # generation succession has been signaled; partially offset by a real,
                                # positive move: recently building a professional layer beneath the
                                # family (external Chief Commercial Officer, external Chief Procurement
                                # Officer) rather than leaving the bench entirely family-only
        capital_allocation=2,  # no specific dividend/buyback discipline surfaced in available
                                # disclosure; scored in line with the analyst-flagged discount
        governance=3,          # has a published governance framework and a statutory auditors' board
                                # (Collegio Sindacale, standard/required for Italian issuers), and
                                # recently added an international Strategic Advisory Board seat filled
                                # by the former Group CEO of Treatt PLC (a much larger LSE-listed peer)
                                # — a genuine outside-expertise signal for a company this size — offset
                                # by ~75% family ownership concentration
        insider_ownership=5,   # Stracuzzi family holds ~75% of shares — very high alignment
    ),
}

print("=" * 90)
print("MANAGEMENT SCORE BY FORECAST HORIZON")
print("=" * 90)
header = f"{'Company':<18}" + "".join(f"{h:>12}" for h in HORIZON_WEIGHTS)
print(header)
for name, raw in raw_scores.items():
    row = f"{name:<18}"
    for h, w in HORIZON_WEIGHTS.items():
        score, _ = score_management(**raw, weights=w)
        row += f"{score:>12.1f}"
    print(row)
