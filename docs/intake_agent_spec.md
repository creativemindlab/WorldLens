# Agente Intake / Spec condivisa — v0.2

Stato: decisioni di design chiuse il 2026-10-09 (vedi sezione 8); interni dei prompt ancora da scrivere. Componente 2 di 5 dell'architettura di raccolta dati (vedi `MODEL_STATE.md`).

## 1. Ruolo (e cosa NON fa)

L'intake agent **non fa ricerca e non assegna punteggi**. Fa quattro cose:
1. Riceve una richiesta in linguaggio naturale (es. "Boeing, gennaio 2021").
2. Risolve le ambiguità con poche domande mirate.
3. Verifica la fattibilità (esiste il TSR realizzato? l'azienda era quotata a T0?).
4. Emette una **scheda di incarico (brief)** identica nella struttura per i 4 agenti pillar, con la disciplina point-in-time scritta una sola volta.

Principio: tutto ciò che deve essere uguale per i 4 pillar vive qui, non nei singoli agenti.

## 2. Modalità

| Modalità | T0 | Domande | Uso |
|---|---|---|---|
| `backtest` | data storica | sì, ma in modalità batch usa i default e segnala i flag | costruzione del dataset di regressione |
| `live` | oggi | sì | uso futuro nell'app (la regola point-in-time diventa banale) |

Lo stesso agente serve entrambe le modalità, così il modello calibrato sul passato e quello usato nell'app leggono lo stesso brief.

## 3. Campi del brief

```json
{
  "brief_id": "boeing_2021-01-04",
  "mode": "backtest",
  "company": {
    "name": "The Boeing Company",
    "ticker": "BA", "exchange": "NYSE", "isin": "US0970231058",
    "listing_status_at_t0": "listed",
    "sector_band": "industrial_aerospace",
    "peers_at_t0": ["AIR.PA", "GD", "LMT"]
  },
  "t0": "2021-01-04",
  "scope": {"scope_class": "tangible_goods", "scope_eligible": true},
  "horizons": ["3_month", "6_month", "1_year", "3_year", "5yr_plus"],
  "horizon_availability": {"3_month": true, "6_month": true, "1_year": true,
                           "3_year": true, "5yr_plus": true},
  "point_in_time": {
    "source_cutoff": "2021-01-04",
    "filing_rule": "usa solo documenti con data di pubblicazione <= t0",
    "vintage_rule": "indici e dati macro nella versione disponibile a t0",
    "missing_data_rule": "null + motivo, mai stima col senno di poi"
  },
  "rubric_versions": {"financials": "v2", "management": "v2",
                      "risk_opportunity": "corrente", "geopolitical": "corrente"},
  "flags": {"leakage_risk": "high", "data_sparsity": "low",
            "survivorship_note": "azienda ancora quotata"},
  "output_contract": "vedi sezione 5"
}
```

Note sui campi:
- `sector_band` deve mappare su `SECTOR_BANDS`. Se il settore non è coperto, l'intake propone 2-3 peer e lo segnala: le bande non vanno inventate.
- `peers_at_t0` sono i peer **come erano a T0** (anche le bande settoriali sono dati point-in-time).
- `rubric_versions` fissa le rubriche usate. Modificare una rubrica dopo aver visto i risultati della regressione è una seconda forma di leakage (overfitting sul campione): ogni riga del dataset porta con sé la versione.

## 4. Domande di chiarimento

Regole: una sola tornata, massimo 5 domande, solo per ciò che non è deducibile. In batch non si chiede: si applica il default e si scrive il flag.

| # | Domanda | Quando la fa | Default |
|---|---|---|---|
| 1 | Quale azienda esatta (ticker/ISIN)? | nome ambiguo o più quotazioni | nessun default: blocca |
| 2 | Quale T0? | assente o vaga ("qualche anno fa") | nessun default: blocca |
| 3 | Quali orizzonti? | assenti | tutti i 5, limitati dalla disponibilità |
| 4 | Settore e peer a T0? | settore non nelle bande | proposta di 2-3 peer da confermare |
| 5 | Modalità backtest o live? | T0 non chiaro | `backtest` se T0 < oggi |

## 5. Disciplina point-in-time (testo condiviso, iniettato in tutti gli agenti pillar)

1. **Data della fonte ≤ T0.** Ogni fonte citata riporta la data di pubblicazione. Fonti senza data: ammesse solo per fatti statici (data di fondazione, sede).
2. **Conta la data di pubblicazione, non la data di competenza.** I risultati del IV trimestre escono settimane dopo la chiusura: a T0 = 4 gennaio non esistono ancora. Si usa l'ultimo filing con data ≤ T0.
3. **Dati come originariamente riportati**, non come ristampati o rettificati dopo.
4. **Vietato qualsiasi evento successivo a T0**, anche se noto al modello. Vietato il linguaggio retrospettivo ("poi", "successivamente", "si sarebbe rivelato").
5. **Informazione insufficiente → `null` con motivo.** Meglio un buco dichiarato che un punteggio contaminato.
6. **Indici esterni (GPR, World Bank WGI, ecc.)** nella versione pubblicata a T0, con il loro ritardo di pubblicazione.
7. **Rubrica congelata** alla versione indicata nel brief.
8. **Auto-dichiarazione finale**: ogni agente elenca gli elementi della propria rationale che potrebbero essere influenzati da conoscenza post-T0.

## 6. Controlli di leakage (a carico dell'orchestratore, definiti qui)

- **Validatore delle date**: ogni citazione con data > T0 invalida il punteggio che la usa.
- **Scansione lessicale**: segnala il linguaggio retrospettivo.
- **Blocklist sigillata (opzionale)**: l'intake, che ha il senno di poi, può elencare gli eventi noti successivi a T0 per quell'azienda (es. il caso door-plug di Boeing nel 2024). La lista va **solo al validatore e mai agli agenti pillar**, altrimenti li innesca. Utile ma delicata: da decidere.
- Limite onesto: il modello conosce gli eventi successivi. Il divieto nel prompt riduce il leakage, non lo azzera, soprattutto su aziende famose. Per questo `leakage_risk` è un flag nel dataset e il campione deve mescolare aziende note e poco note.

## 7. Verifiche di fattibilità

| Caso | Esito |
|---|---|
| Non quotata a T0 (es. Bending Spoons, quotata a luglio 2026) | rifiuto: nessun TSR da usare come target |
| T0 + orizzonte oltre i dati disponibili | orizzonte marcato `false`; riga parziale |
| Delistata/acquisita dopo T0 | accettata, con nota di sopravvivenza; il TSR si chiude alla data di uscita |
| Dati a T0 molto scarsi (small cap) | `data_sparsity: high`; accettata con segnalazione |
| Fuori scope (finanza, software orizzontale, cloud, servizi IT, telecom, pubblicità, streaming) | rifiuto: `scope_eligible: false`. Classi ammesse: `tangible_goods`, `consumer_software`, `professional_engineering_software` (vedi `output_report_spec.md` sez. 6) |

Con la data odierna (ottobre 2026): 5 anni completi richiedono T0 ≤ ottobre 2021; 3 anni, T0 ≤ ottobre 2023.

## 8. Decisioni (chiuse, 2026-10-09)

1. **Granularità dei T0**: snapshot a fine trimestre per tutto il campione (panel regolare, confrontabile tra aziende).
2. **Orizzonte "5yr+"**: fissato a 5 anni esatti per la regressione.
3. **Valuta del TSR**: valuta locale, per non mescolare l'effetto cambio nei pesi.
4. **Blocklist sigillata**: rimandata a dopo la v1. In v1 restano il validatore delle date e la scansione lessicale.
5. **Finestre sovrapposte**: da gestire nel modulo di regressione (es. bootstrap a blocchi o T0 non ravvicinati). Con T0 trimestrali e orizzonti da 1 anno in su le osservazioni della stessa azienda si sovrappongono e non sono indipendenti: il numero effettivo di osservazioni è minore di quello nominale.
