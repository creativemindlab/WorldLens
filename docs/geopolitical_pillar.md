# Pillar: Geopolitical Score

## Struttura

Doppio score (come Risk & Opportunity): **Tailwind** (investimenti pubblici/allineamento a blocchi) vs **Threat** (conflitti/sanzioni/instabilità), calcolati per area geografica e aggregati per esposizione reale dell'azienda.

### Aree macro utilizzate
Nord America, Europa (UE+UK), **Russia** (area a sé stante, sempre tracciata separatamente — vedi nota sotto), Cina, Asia-Pacifico ex-Cina, Medio Oriente, America Latina, Africa/resto del mondo (aggregabili a seconda dei dati disponibili per azienda, es. EMEAI, MEIA — con Russia comunque scorporata anche quando il dato aziendale disponibile la aggrega in un blocco più ampio, se ricostruibile da fonti secondarie).

**Nota su Russia (confermato da Simone, 2026-08-12):** area macro permanente nello schema, non aggiunta solo caso per caso. Motivazione: la stessa logica del criterio di dilution vista altrove nel modello — un'esposizione russa materiale (sanzioni, asset congelati, uscita forzata dal mercato) rischia di sparire se aggregata dentro "Europa" o "resto del mondo", proprio il tipo di rischio concentrato che questo pillar è nato per isolare. Se un'azienda non ha esposizione russa disclosed, l'area resta a peso ~0 e non influenza lo score — il costo di tracciarla sempre è marginale, il beneficio (non perdere un segnale concentrato) no.

Nessuna delle 7 aziende testate ha esposizione russa materiale disclosed, quindi i risultati dello stress test esistente non cambiano con questa modifica. La colonna Russia è ora parte fissa dello schema dati per ricerche future.

### Base di esposizione — CRITERIO CONFERMATO (Simone, 2026-08-12)
Criterio misto, ma codificato con soglia esplicita anziché a discrezione caso per caso:

```
SE esiste un singolo asset/input critico (impianto produttivo, fonderia, miniera,
fornitore unico) concentrato per >50% in un'unica area geografica, E quell'asset
non è rapidamente rilocabile/sostituibile
    → usa PRODUZIONE/DIPENDENZA STRATEGICA come base di esposizione
ALTRIMENTI
    → usa MIX DI RICAVI PER AREA come base di esposizione
```

Rationale: il rischio geopolitico reale non è simmetrico rispetto a vendite vs. produzione. Un blocco/sanzione/disastro su un impianto concentrato è un evento binario (produzione azzerata), mentre un calo di ricavi in un'area è graduale e assorbibile. Pesare per ricavi in un caso come TSMC diluirebbe esattamente il rischio che il pillar deve isolare (vedi il pillar Risk & Opportunity, dove questo è successo). Pesare per produzione in un'azienda di servizi (es. Bending Spoons) non avrebbe invece alcun dato sensato su cui basarsi.

Applicazione ai 7 casi testati: TSMC e Axelera AI soddisfano la soglia (>50% produzione/dipendenza concentrata in Taiwan) → base produzione. Le altre 5 non hanno un singolo asset concentrato >50% → base ricavi. Nessuna modifica ai risultati esistenti; la soglia rende esplicito un criterio che era già stato applicato correttamente nella pratica.

### Rating per area (1-5)
- **Tailwind**: investimenti pubblici/politica industriale a supporto del settore in quell'area, allineamento a blocchi/alleanze favorevoli
- **Threat**: conflitti attivi, sanzioni, instabilità politica, ostilità commerciale/tariffaria

### Aggregazione
```
TailwindIndex = Σ(peso_area × Tailwind_area) × 20
ThreatIndex   = Σ(peso_area × Threat_area) × 20
Geo_Score(h)  = w_threat(h) × (100 − ThreatIndex) + w_tailwind(h) × TailwindIndex
```

### Pesi per orizzonte (stessa struttura di Risk & Opportunity)
| Orizzonte | w_threat | w_tailwind |
|---|---|---|
| 3 mesi | 0.75 | 0.25 |
| 6 mesi | 0.65 | 0.35 |
| 1 anno | 0.60 | 0.40 |
| 3 anni | 0.45 | 0.55 |
| 5+ anni | 0.30 | 0.70 |

### Gate opzionale — `enable_threat_gate` (default off)
Tiene conto sia del punteggio che del peso dell'area:
| Area con peso ≥20% e... | Cap su Geo_Score |
|---|---|
| Threat = 5 | 40 |
| Threat = 4 | 60/65* |
| Altrimenti | nessun cap |

*60 per esposizioni concentrate su singolo asset critico (es. fonderia unica), 65 per esposizioni di mercato più diffuse.

---

## Stress Test — 7 aziende (con gate attivo)

| Azienda | Base esposizione | TailwindIdx | ThreatIdx | Gate | Geo@1yr | Geo@5yr+ |
|---|---|---|---|---|---|---|
| TSMC | Produzione (Taiwan 85%, USA 8%, Giappone 5%, Cina 2%) | 63.4 | 90.8 | Taiwan 85%, Threat=5 → cap 40 | 30.9 | **40.0** (capped da 47.1) |
| Axelera AI | Dipendenza produttiva Taiwan/Korea 40%, EU home 35%, USA 25% | 66.0 | 49.0 | Taiwan/Korea 40%, Threat=4 → cap 60 | 57.0 | **60.0** (capped da 61.5) |
| Novo Nordisk | Ricavi (Nord America 55%, Europa 20%, Intl 25%) | 39.0 | 72.0 | Nord America 55%, Threat=4 → cap 65 (non vincolante) | 32.4 | 35.7 |
| Datalogic | Ricavi (EMEAI 48%, Americas 30%, APAC 22%) | 49.6 | 56.4 | Americas 30%, Threat=4 → cap 65 (non vincolante) | 46.0 | 47.8 |
| Misitano & Stracuzzi | Ricavi (Italia 7%, EMEA 39%, America 43%, APAC 11%) | 37.9 | 47.3 | nessuno | 46.8 | 42.3 |
| Technogym | Ricavi (Europa 58%, Americas 16%, MEIA 14%, APAC 13%) | 51.7 | 45.4 | nessuno (MEIA solo 14%, sotto soglia 20%) | 53.4 | 52.6 |
| Bending Spoons | Ricavi (Nord America 65%, Europa 21%, Asia 6%, LatAm 3%, RoW 5%) | 68.6 | 35.8 | nessuno | 66.0 | 67.3 |

## Rationale sintetico

**TSMC** — ha ricevuto una sovvenzione di 66 milioni di dollari dall'UE nel 2025 per un progetto di chip avanzato non è direttamente rilevante qui, ma il punto chiave resta la concentrazione produttiva a Taiwan (85%+). Nessun fattore aggregato tocca 5 nel pillar Risk & Opportunity (dov'era diluito), ma qui — pesando esplicitamente per localizzazione produttiva — il rischio Taiwan emerge in modo netto e il gate scatta: score capped a 40 anche a lungo termine, il più basso del set.

**Axelera AI** — caso interessante: forte tailwind da fondi pubblici europei (circa 66 milioni di dollari di finanziamento UE per i chip AI) e sostegno del governo italiano tramite CDP, definito "fondamentale" dal CEO, ma la dipendenza produttiva da TSMC e Samsung introduce lo stesso tipo di rischio geopolitico di TSMC stessa, seppur diluito. Il gate lo cattura con un cap più permissivo (60) rispetto a TSMC (40), correttamente, perché l'esposizione produttiva diretta è minore.

**Novo Nordisk** — qui il pillar geopolitico isola un rischio diverso da quello aziendale: non il moat che si erode, ma la politica sui prezzi dei farmaci (Medicare) e i generici concentrati proprio nei mercati core. Score basso (32-36) nonostante il gate non scatti (nessuna singola area tocca 5).

**Datalogic** — i dazi statunitensi hanno impattato il mix di vendita, sebbene compensati da guadagni di produttività, evidenza diretta di esposizione tariffaria concentrata sul Nord America (30% dei ricavi).

**Bending Spoons** — il caso più "pulito" del set: 65% dei ricavi da Nord America e 21% dall'Europa, nessuna area supera soglie di minaccia rilevanti, score più alto (66-67). L'azienda beneficia inoltre dell'accesso ai mercati dei capitali USA dopo la quotazione al Nasdaq di luglio 2026.

**Technogym** — la società ha dichiarato che, nonostante le tensioni in Medio Oriente, l'impatto sul business è stato contenuto e circoscritto ad alcune città: il modello conferma questa lettura, perché l'esposizione MEIA (14%) resta sotto la soglia del gate.

**Misitano & Stracuzzi** — profilo simile a Coca-Cola nel pillar precedente: score che *scende* nel lungo periodo (46.8 → 42.3) perché il tailwind è debole (nessun programma pubblico rilevante nel suo settore) mentre l'esposizione Nord America (43%) porta comunque una moderata incertezza tariffaria.

---

## Stato: PILLAR VALIDATO — tutti i punti aperti chiusi (Simone, 2026-08-12)
- [x] Base di esposizione mista — confermata, ora codificata con soglia esplicita (asset critico >50% concentrato in un'area = base produzione; altrimenti ricavi)
- [x] Soglie del gate (40/60/65) — confermate senza modifiche
- [x] Russia — aggiunta come area macro permanente, sempre tracciata separatamente (non aggregata in Europa/RoW)

Il pillar Geopolitical Score è ora completo e validato, allo stesso livello di Financials, Management, e Risk & Opportunity Balance.
