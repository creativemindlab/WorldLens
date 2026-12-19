"""Prova stadio 1->2 su dati reali: Apple, T0 = 2021-03-31 (fine Q1 solare 2021).
Fonti: 10-K FY2020 (filed 2020-10-30), 10-Q Q1 FY2021 (filed 2021-01-28), 10-Q Q1 FY2020 (saldi al 28-dic-2019).
Il 10-Q del trimestre chiuso il 27-mar-2021 NON e' usato: per la regola point-in-time e' fuori (pubblicato dopo T0)."""
import json
from datetime import date
from financials_calculator import Item, run, ttm

T0 = date(2021, 3, 31)
K  = ("10-K FY2020 0000320193-20-000096", date(2020, 10, 30))
Q1 = ("10-Q Q1 FY2021 0000320193-21-000010", date(2021, 1, 28))
Q0 = ("10-Q Q1 FY2020 0000320193-20-000010", date(2020, 1, 29))   # data di deposito esatta non verificata (comunque < T0)
E1, E0 = date(2020, 12, 26), date(2019, 12, 28)

def it(v, src, pe): return Item(v, src[1], src[0], pe)

# --- TTM al 26-dic-2020 = FY2020 + Q1 FY21 - Q1 FY20 ---
raw = dict(
  revenue=it(ttm(274515, 111439, 91819), Q1, E1),
  revenue_prior=it(ttm(260174, 91819, 84310), K, E0),        # TTM al 28-dic-2019
  net_income=it(ttm(57411, 28755, 22236), Q1, E1),
  ebit=it(ttm(66288, 33534, 25569), Q1, E1),
  interest_expense=it(ttm(2873, 638, 785), Q1, E1),
  tax_rate=it(ttm(9680, 4824, 3682) / ttm(67091, 33579, 25918), Q1, E1),
  equity_begin=it(89531, Q0, E0), equity_end=it(66224, Q1, E1),
  debt_begin=it(4990 + 10224 + 93078, Q0, E0),               # CP + term debt corrente + non corrente
  debt_end=it(5000 + 7762 + 99281, Q1, E1),
  cash_begin=it(39771, Q0, E0), cash_end=it(36010, Q1, E1),  # solo cassa e equivalenti
  current_assets=it(154106, Q1, E1), current_liabilities=it(132507, Q1, E1),
)
out = run("mega_cap_tech", T0, raw)
print(json.dumps(out, indent=1))

# sensitivita': 'cassa' includendo i titoli negoziabili
raw2 = dict(raw, cash_begin=it(39771 + 67391 + 99899, Q0, E0), cash_end=it(36010 + 40816 + 118745, Q1, E1))
o2 = run("mega_cap_tech", T0, raw2)
print("\nSensitivita' (cassa + titoli negoziabili):", o2["score"], o2["flags"], "roic" in o2["ratios"])
json.dump(out, open("apple_2021-03-31_financials.json", "w"), indent=1)
