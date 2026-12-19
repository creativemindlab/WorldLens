# Financials Agent — v0.3

Componente 1 di 4 agenti pillar. Riceve il brief dell'intake agent (`intake_agent_spec.md`) e restituisce il pillar Financials a T0, con fonti e flag. La logica di scoring è quella validata in `scoring_model_v2.py`, invariata.

## 1. Architettura a 3 stadi

| Stadio | Chi | Cosa fa |
|---|---|---|
| 1. Estrattore | LLM + ricerca/fetch | Raccoglie **voci grezze di bilancio** con fonte e data di pubblicazione. Non calcola rapporti, non assegna punteggi. |
| 2. Calcolatore | codice (`financials_calculator.py`) | Valida le date, deriva i rapporti con definizioni fisse, applica il scoring v2. Nessun giudizio LLM tocca un numero. |
| 3. Rationale | LLM, vincolato ai dati dello stadio 2 | Scrive 2-3 righe di motivazione, senza linguaggio retrospettivo. |

Motivo della separazione: è la lezione del failure mode 3 di v2 (il D/E di JPMorgan citato 1.38, 1.42, 2.60 e 3.20 a seconda del provider). Se l'LLM pesca rapporti già calcolati da fonti diverse, le definizioni cambiano da riga a riga del dataset e la regressione eredita rumore. Prendendo le voci grezze e calcolando noi, la definizione è una sola. In più il calcolo è riproducibile e testabile.

## 2. Voci grezze richieste (stadio 1)

Ogni voce: `value`, `published` (data del documento), `source`, `period_end`.

`revenue`, `revenue_prior`, `net_income` (di competenza del gruppo), `ebit`, `interest_expense`, `tax_rate` (aliquota effettiva), `equity_begin`, `equity_end`, `debt_begin`, `debt_end` (debito finanziario lordo), `cash_begin`, `cash_end`, `current_assets`, `current_liabilities`, `cet1_ratio` (solo banche, come dichiarato nel filing).

Base temporale: ultimi 12 mesi riportati (TTM), costruiti con `ttm(FY, YTD corrente, YTD precedente)`; ripiego sull'ultimo anno fiscale con flag `stale` se più vecchio di 450 giorni a T0.

## 3. Definizioni fisse (stadio 2)

| Rapporto | Definizione |
|---|---|
| growth | revenue / revenue_prior − 1 |
| margin | net_income / revenue |
| ROE | net_income / media(equity_begin, equity_end); se la media ≤ 0 → `null` + flag `negative_equity` |
| ROIC | EBIT·(1 − t) / media(debito + equity − cassa); cassa = **solo cassa e equivalenti, esclusi i titoli negoziabili** (vedi sez. 10); t = aliquota effettiva limitata a [0, 35%], default 21% |
| coverage | EBIT / interest_expense; interesse = 0 → tetto di banda (20) + flag `no_interest_expense` |
| current ratio | current_assets / current_liabilities |
| capitale (banche) | CET1 come dichiarato |

Il ROIC cross-check scatta come in v2 solo quando il sotto-punteggio ROE satura (≥ 95), non-banche. Con equity negativo il ROE non è definito: il sotto-punteggio ROE ripiega sul solo ROIC (flag `roe_from_roic`).

## 4. Regole di qualità

- Voce con `published` > T0 → scartata e segnalata (`pit_violation`). Mai usata.
- Meno di 3 sotto-punteggi disponibili → pillar `null` (`insufficient_data`), non stimato.
- Composite = media dei sotto-punteggi disponibili; `coverage` (quota disponibile) viaggia con il risultato.
- Fonti ammesse: filing ufficiali (10-K/10-Q, bilanci annuali e semestrali, relazioni sui requisiti di capitale). I rapporti pre-calcolati dei provider non sono ammessi come input.

## 5. Bande settoriali

Le bande di v2 coprono solo 3 settori e sono segnaposto. Per un campione ampio servono bande per settore **a T0**. Metodo proposto: percentili p10/p90 di crescita, margine e ROE su almeno 5 peer, calcolati con gli stessi stadi 1-2 e lo stesso T0 (`derive_bands`). Con meno di 5 peer, o settore senza bande → pillar `null` (`no_bands`). Le bande fisse v2 restano solo come ripiego per i 3 settori già validati.

## 6. Contratto di output

```json
{
  "brief_id": "...", "pillar": "financials", "rubric_version": "v2",
  "score": 67.5, "coverage": 1.0,
  "subscores": {"revenue_growth": 85.7, "net_margin": 75.0, "roe": 63.5,
                "debt_serviceability": 44.4, "liquidity": 68.8},
  "ratios": {"growth": 10.0, "margin": 20.0, "roe": 25.88, "roic": 21.82,
             "coverage": 10.0, "current_ratio": 1.5},
  "inputs": [{"field": "revenue", "value": 110, "published": "2020-11-01",
              "source": "...", "period_end": "2020-09-30"}],
  "flags": [],
  "rationale": "2-3 righe, solo dati a T0",
  "hindsight_self_declaration": ["..."]
}
```

## 7. Test di accettazione (eseguiti: `test_financials_calculator.py`)

1. Riproduce i punteggi validati di v2 dagli stessi rapporti: Apple 73.2, Coca-Cola 61.3, JPMorgan 75.8.
2. Percorso dalle voci grezze: rapporti coerenti con le definizioni.
3. Voce pubblicata dopo T0: scartata e segnalata.
4. Equity negativo: ROE non forzato.
5. Dati insufficienti: `null`.
6. Dati vecchi: flag `stale`.
7. Interesse zero: coverage al tetto, flag.
8. Settore senza bande: `null`; peer-derived richiede ≥ 5 peer.
9. Helper TTM.

## 8. Limiti da dichiarare

- **I punteggi validati di v2 usavano rapporti quotati da provider** (es. ROE 151.9% e ROIC 51.0% di Apple). Calcolati dalle voci grezze con le definizioni fisse, i risultati possono spostarsi di qualche punto. Il test 1 verifica la logica di scoring, non i dati. Da fare: rifare Apple e Coca-Cola dalle voci grezze di bilancio e confrontare con 73.2 / 61.3 (JPMorgan è fuori perimetro dal 2026-10-09 e non viene ricalcolato).
- **Nessun test su dati reali dello stadio 1.** L'estrattore non esiste ancora; qui è validato solo lo stadio 2.
- **Scope (rivisto 2026-10-09):** le banche restano fuori (il ramo `bank` è inattivo); entrano software B2C e software professionale per aziende di prodotto. **v2 non è validato sul software**: patrimonio netto negativo, ricavi differiti, compensi in azioni, ammortamenti da acquisizioni e crescita per acquisizioni possono distorcere i rapporti. Stress test su 2-3 aziende software richiesto prima dell'inclusione nel campione.
- **Settori non supportati in v1**: assicurazioni, REIT, asset manager (nessuna metrica di leva adeguata nel modello).
- **Il ROIC dipende dal debito lordo**: i leasing operativi entrano o no a seconda del principio contabile (IFRS 16 vs US GAAP). Va normalizzato o segnalato per aziende a cavallo tra i due regimi.

## 9. Decisioni (chiuse, 2026-10-09)

1. Base temporale: TTM con ripiego sull'ultimo anno fiscale (flag `stale`).
2. Bande settoriali: p10/p90 su almeno 5 peer a T0; altrimenti `null`.
3. Esclusi dal primo campione: assicurazioni, REIT, asset manager.
4. Soglia minima: 3 sotto-punteggi.

Prossimo passo: prova dello stadio 1 (estrattore) su un'azienda reale a una data storica, e ricalcolo di Coca-Cola dalle voci grezze per confrontarla con 61.3 (Apple è già stata ricalcolata: 72.3 contro 73.2; JPMorgan è fuori perimetro).

## 10. Prova su dati reali — Apple, T0 = 31 marzo 2021 (2026-10-09)

File: `run_apple_2021q1.py`, risultato in `apple_2021-03-31_financials.json`.

**Documenti usati** (tutti con data di deposito ≤ T0): 10-K FY2020 (depositato 2020-10-30), 10-Q Q1 FY2021 (2021-01-28), 10-Q Q1 FY2020 per i saldi di apertura al 28-12-2019. Il 10-Q del trimestre chiuso il 27-03-2021 non è stato cercato: per la regola point-in-time è fuori.

**Risultato: 72.3** (v2 con rapporti da provider: 73.2). Rapporti ricavati dalle voci grezze: crescita 9.88%, margine 21.73%, ROE 82.09%, ROIC 42.29%, coverage 27.2, current ratio 1.16. Sotto-punteggi: crescita 59.5, margine 66.9, ROE 87.3 (saturato, miscelato con ROIC), debito 100, liquidità 47.7. Copertura 100%, nessun flag.

**Cosa ha mostrato la prova**
1. **Lo spostamento da v2 è piccolo (−0.9)**, quindi il passaggio ai rapporti calcolati non rompe la validazione. Ma è un solo caso.
2. **La definizione di "cassa" nel ROIC cambia il risultato.** Con cassa e equivalenti (36.0 mld) il ROIC è 42.3%. Includendo i titoli negoziabili (195.6 mld) il capitale investito diventa negativo, il ROIC non è definito, il cross-check non scatta e il ROE resta saturo a 100: punteggio 74.8 (+2.5). Fissata la definizione "solo cassa e equivalenti"; **da confermare**. Aggiunto il flag `roe_saturated_no_roic`, perché senza ROIC il difetto di saturazione di v2 tornerebbe in silenzio.
3. **Servono quattro documenti, non tre**: oltre a 10-K e 10-Q più recente, serve il 10-Q dell'anno precedente per i saldi di apertura (debito, cassa, patrimonio) e il 10-K per i trimestri comparativi. Più documenti = più punti di errore per l'estrattore.
4. **Le voci di apertura erano segnalate "stale" per errore** (hanno 12 mesi in più per costruzione). Corretto: il controllo vale solo per le voci di fine finestra.
5. **A T0 a fine trimestre i dati più recenti hanno circa 3 mesi** (la finestra TTM chiude il 26-12-2020, T0 è il 31-03-2021). Per gli orizzonti da 3 e 6 mesi è un ritardo strutturale, non eliminabile con filing ufficiali.
6. **Limite della prova**: l'estrazione è stata fatta da me con ricerca e fetch, non da un estrattore automatico, e su un caso ideale (Apple, XBRL pulito, ricerca facile). Non prova che l'estrattore regga su small cap italiane o bilanci IFRS non in XBRL. Rischio di leakage per Apple: alto (azienda notissima).
