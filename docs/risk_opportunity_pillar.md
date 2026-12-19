# Pillar: Risk & Opportunity Balance

## Struttura

Due score indipendenti (1-5 per fattore, poi convertiti in indice 0-100 = media × 20), combinati con una formula horizon-dependent.

### Risk Score (scala: 1 = rischio basso/favorevole, 5 = rischio severo)
1. **Competitivo/Disruption** — minaccia da nuovi entranti, sostituti tecnologici, erosione di quota
2. **Regolatorio/Legale** — esposizione a normative, contenziosi, antitrust, controlli export
3. **Operativo/Supply chain** — dipendenza da fornitori/impianti chiave, concentrazione geografica della produzione
4. **Concentrazione** — clienti, prodotti, geografie, canali
5. **Resilienza finanziaria in stress** — buffer di liquidità, headroom sui covenant, free cash flow (distinto dal pillar Financials, che guarda i fondamentali in condizioni normali)

### Opportunity Score (scala: 1 = debole, 5 = forte)
1. **Esposizione a mercati in crescita** — posizionamento vs TAM/CAGR di settore
2. **Pipeline innovazione/R&D**
3. **Opzionalità strategica** — capacità M&A, ingresso in nuovi mercati/segmenti
4. **Moat competitivo/difendibilità**
5. **Leva operativa/scalabilità** — capacità di espandere i margini con la crescita dei ricavi

### Formula
```
RiskIndex = media(5 fattori Risk) × 20        [0-100, più alto = più rischioso]
OpportunityIndex = media(5 fattori Opp) × 20  [0-100, più alto = più opportunità]

RO_Balance(h) = w_risk(h) × (100 − RiskIndex) + w_opp(h) × OpportunityIndex
```

### Pesi per orizzonte — CONFERMATI (Simone, 2026-12-19)
| Orizzonte | w_risk | w_opp |
|---|---|---|
| 3 mesi | 0.75 | 0.25 |
| 6 mesi | 0.65 | 0.35 |
| 1 anno | 0.60 | 0.40 |
| 3 anni | 0.45 | 0.55 |
| 5+ anni | 0.30 | 0.70 |

Razionale: nel breve periodo il rischio pesa di più (le opportunità richiedono tempo per materializzarsi); nel lungo periodo l'opportunità diventa dominante.

### Gate/cap sul rischio severo — DECISO
Parametro opzionale `enable_risk_gate` (default: off), attivabile runtime a ogni richiesta di stima al modello. Regola a due soglie basata sul fattore di rischio massimo tra i 5:

| Max fattore Risk | Cap su RO_Balance |
|---|---|
| = 5 (severo) | 45 |
| = 4 (elevato) | 65 |
| ≤ 3 | nessun cap |

Il cap si applica *dopo* il calcolo della formula horizon-dependent, come limite superiore.

### Regime dei pesi per orizzonte — DECISO
Due regimi concettuali: **breve termine (3-6 mesi)**, dove il rischio domina, e **medio-lungo (1-5+ anni)**, dove l'opportunità guadagna peso progressivamente. Ogni orizzonte specifico mantiene comunque il proprio valore puntuale (tabella sopra), coerente con gli altri pillar del modello che già usano 5 orizzonti.

---

## Stress Test — 7 aziende

Set: 4 riprese da Management (Apple, Boeing, Tesla, Coca-Cola) + 3 nuove per casi estremi (Novo Nordisk, TSMC, Intel).

| Azienda | Risk factors (1-5) | RiskIdx | Opp factors (1-5) | OppIdx | RO@1yr | RO@5yr+ |
|---|---|---|---|---|---|---|
| Apple | 2,3,2,3,1 | 44 | 3,3,4,5,4 | 76 | 64.0 | 70.0 |
| Boeing | 2,4,4,3,4 | 68 | 4,2,2,4,3 | 60 | 43.2 | 51.6 |
| Tesla | 4,3,3,4,2 | 64 | 4,5,5,3,3 | 80 | 53.6 | 66.8 |
| Coca-Cola | 2,2,1,1,1 | 28 | 2,2,3,5,3 | 60 | 67.2 | 63.6 |
| Novo Nordisk | 4,3,2,5,2 | 64 | 4,3,2,2,3 | 56 | 44.0 | 50.0 |
| TSMC | 2,3,3,4,1 | 52 | 5,5,4,5,4 | 92 | 65.6 | 78.8 |
| Intel | 4,2,3,3,4 | 64 | 4,3,3,2,3 | 60 | 45.6 | 52.8 |

(Ordine fattori Risk: Competitivo, Regolatorio, Operativo, Concentrazione, Resilienza finanziaria.
Ordine fattori Opp: Mercato in crescita, Innovazione, Opzionalità, Moat, Leva operativa.)

### Rationale sintetico per azienda

**Apple** — rischio basso e diffuso (nessun fattore critico), opportunità solida ma non eccezionale (ecosistema forte, incognita su AI). Profilo "safe compounder".

**Boeing** — rischio operativo e regolatorio ancora elevati nonostante la ripresa in corso (FAA ha alzato il cap produttivo a 42/mese a luglio 2026 e sta restituendo autorità di certificazione a Boeing, ma un nuovo directive per crepe strutturali sul 737 MAX è arrivato l'8 agosto 2026). Opportunità legata soprattutto al backlog, non a nuova innovazione.

**Tesla** — rischio competitivo e di concentrazione elevati (EV cinesi, dipendenza su segmento auto nonostante diversificazione), ma opportunità molto alta grazie a FSD/robotaxi/Optimus. Profilo "alto rischio, alta opzionalità" tipico.

**Coca-Cola** — rischio minimo su quasi tutti i fattori, ma opportunità modesta (categoria matura). **Nota interessante**: il suo score peggiora leggermente passando da 1 a 5 anni (67.2 → 63.6), perché l'assenza di crescita pesa di più quando l'opportunità ha più peso relativo. Comportamento corretto e desiderabile del modello.

**Novo Nordisk** — rischio di concentrazione estremo (quasi tutto il fatturato da Ozempic/Wegovy) con generici in arrivo in Canada, Cina e Brasile nel 2026 e un downgrade di Morgan Stanley che segnala "fierce competition". Opportunità ancora presente (mercato obesità in crescita globale) ma eroso dal moat che si indebolisce.

**TSMC** — **caso critico per la questione del gate**. Nessun singolo fattore di rischio è "5" (il tail risk esistenziale di un conflitto nello Stretto di Taiwan è distribuito tra Concentrazione=4 e Operativo=3), quindi la media diluisce un rischio che in realtà è catastrofico se si materializza. Allo stesso tempo l'Opportunity Index è il più alto del set (92, guidance di crescita ricavi 2026 alzata a oltre il 40% per domanda AI, investimento in Arizona portato a 265 miliardi di dollari come hedge geopolitico). Risultato: TSMC ottiene il punteggio più alto del gruppo a 5 anni (78.8) — ma questo nasconde un tail risk esistenziale che un investitore prudente vorrebbe vedere riflesso più esplicitamente.

**Intel** — turnaround in corso ma non ancora dimostrato: perdite di foundry ancora ampie (-2.1 miliardi $ nel Q2 2026, ma in miglioramento da -3.2 miliardi), free cash flow negativo, nodo 14A (2028) senza clienti esterni confermati a volume. Rischio e opportunità entrambi moderati-alti, score piatto e incerto — coerente con un'azienda "in bilico".

### Finding chiave dello stress test
Il caso TSMC replica, in forma invertita, il problema di saturazione già visto nel pillar Financials: lì un singolo indicatore (ROE) poteva saturare e nascondere differenze reali; qui un singolo rischio esistenziale (geopolitico) può essere **diluito** dalla media di altri fattori moderati, permettendo a un'opportunità molto alta di dominare il punteggio finale. Questo è un argomento solido a favore di introdurre un gate/cap: se un fattore di rischio tocca 5 (severo) — o se un rischio esistenziale è concentrato in un singolo elemento come la geografia produttiva — il punteggio finale dovrebbe essere limitato indipendentemente da quanto sia alta l'opportunità.

---

## Stress test con gate attivo (2026-12-19)

Gate applicato come da regola decisa (cap 45 se il fattore di rischio massimo è 5, cap 65 se è 4), dopo la formula horizon-dependent. Ricalcolati anche gli indici e i punteggi senza gate: coincidono con la tabella sopra.

| Azienda | Fattore Risk max | Cap | RO@1yr senza → con gate | RO@5yr+ senza → con gate |
|---|---|---|---|---|
| Apple | 3 | nessuno | 64.0 → 64.0 | 70.0 → 70.0 |
| Boeing | 4 | 65 | 43.2 → 43.2 | 51.6 → 51.6 |
| Tesla | 4 | 65 | 53.6 → 53.6 | 66.8 → **65.0** |
| Coca-Cola | 2 | nessuno | 67.2 → 67.2 | 63.6 → 63.6 |
| Novo Nordisk | 5 | 45 | 44.0 → 44.0 | 50.0 → **45.0** |
| TSMC | 4 | 65 | 65.6 → **65.0** | 78.8 → **65.0** |
| Intel | 4 | 65 | 45.6 → 45.6 | 52.8 → 52.8 |

- Il gate è vincolante in 4 celle su 14: TSMC (entrambi gli orizzonti), Tesla a 5 anni, Novo Nordisk a 5 anni.
- A 1 anno la classifica non cambia. A 5+ anni TSMC passa da prima (78.8) a pari merito con Tesla a 65.0, sotto Apple (70.0): la diluizione del rischio di TSMC è attenuata, ma TSMC resta tra i primi tre.
- **Limite noto del gate (accettato):** considera solo il fattore di rischio massimo. Non distingue un solo fattore a 4 (TSMC) da tre fattori a 4 (Boeing), e il cap a 65 crea pareggi artificiali (TSMC e Tesla a 5 anni). Si mantiene la regola semplice; un cap graduato sul numero di fattori elevati resta un'opzione futura, da ritestare sui 7 casi.

## Stato: COMPLETATO (2026-12-19)
- [x] Gate/cap sul rischio severo — deciso e tenuto com'è (45/65 sul fattore massimo)
- [x] Pesi per orizzonte — confermati
- [x] Stress test con gate attivo — eseguito (sezione sopra)
- Nota: i rating qualitativi dei 7 casi risalgono ad agosto 2026 (ultimo evento citato: 8 agosto 2026) e non sono stati ricercati di nuovo. Da rinfrescare prima di usarli come dati di calibrazione.
