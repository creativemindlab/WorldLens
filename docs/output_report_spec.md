# Output finale — Scheda azienda (sintesi + racconto) — DRAFT v0.1

> **Cambio di disegno (2026-12-19):** il forecast è una fascia costruita da quattro giudizi separati con una sintesi di accordo/disaccordo; il composito con pesi è facoltativo (vedi `MODEL_STATE.md`). Dove il testo sotto parla di "composite" come output principale, vale questa nota.


Decisioni di Simone (2026-10-09): forecast **relativo**; output sia sintetico sia in forma di racconto (cosa fa l'azienda, visione, persone chiave, punti di forza dei prodotti, con i dati dei pillar); perimetro: **aziende di prodotti, software B2C e software professionale essenziale per le aziende di prodotto**.

## 1. Principio

Il racconto **spiega** il forecast, non lo produce. Il forecast nasce solo dai 4 pillar e dalla calibrazione. Il testo viene generato dopo, dai risultati strutturati, e non può cambiarli.

## 2. Struttura della scheda

### A. Sintesi (in cima)
| Elemento | Contenuto |
|---|---|
| Forecast relativo per orizzonte (3m, 6m, 1a, 3a, 5a) | eccesso di rendimento atteso rispetto al benchmark, con intervallo; in v1, finché la calibrazione non è validata, posizione relativa nell'universo di riferimento (percentile/quintile) e tasso di successo storico di quella fascia |
| Giudizi dei pillar | **quattro giudizi separati** (Financials, Management, Risk & Opportunity, Geopolitical) per orizzonte, ognuno con la sua spiegazione, più una sintesi su dove concordano e dove no. Il punteggio composito con pesi è una vista **facoltativa**, con pesi scelti dal lettore (cursore) |
| Affidabilità | `coverage`, flag di dati mancanti, numero di aziende comparabili nel campione di calibrazione, avvertenza se l'azienda è molto nota (rischio leakage del backtest) |
| Riferimenti | benchmark usato, data di analisi, versioni di rubriche e pesi |

### B. Racconto
1. **L'azienda in breve**: cosa produce, dimensione, mercati, ricavi per prodotto e area.
2. **Visione e strategia dichiarata**: etichettata come dichiarazione dell'azienda, non come fatto verificato.
3. **Le persone chiave**: CEO, presidente, CFO, fondatori o famiglia; ruolo, anzianità, stato della successione (dati già raccolti dal Management Agent).
4. **I prodotti e i loro punti di forza**: posizionamento, differenziazione, quota di mercato, ciclo di vita, rischio di sostituzione.
5. **Cosa dicono i numeri**: un paragrafo per pillar con punteggio, fattore più favorevole e fattore più sfavorevole.
6. **Cosa potrebbe cambiare il quadro** e **cosa il modello non vede**.
7. **Fonti con data.**

## 3. Componenti nuovi

| Componente | Ruolo | Note |
|---|---|---|
| Profile Agent | ricerca descrittiva: attività, prodotti, visione, persone, punti di forza | nessun punteggio; solo modalità live; le persone chiave si riusano dal Management Agent |
| Strato di calibrazione | traduce il punteggio di ciascun pillar (e, se richiesto, del composito) in una fascia di forecast relativo | va costruito dopo aver verificato che **ciascun pillar da solo** ordini le aziende (correlazione di rango, quintile migliore vs peggiore) |
| Report Agent | compone la scheda dai risultati strutturati e dal profilo | vincolato dalle regole della sezione 4 |

## 4. Regole contro la distorsione narrativa

Un racconto ben scritto convince oltre quanto le prove giustifichino. Per questo:
1. Il testo non può modificare punteggi o forecast. Il flusso va in una sola direzione.
2. Ogni cifra citata deve coincidere con l'output dei pillar (controllo automatico).
3. Per ogni pillar il testo riporta anche il fattore più sfavorevole, qualunque sia il punteggio complessivo.
4. Ogni fatto ha fonte e data. Le dichiarazioni dell'azienda (visione, obiettivi) sono marcate come tali.
5. Le sezioni basate su elementi **misurati** dal modello sono distinte da quelle di **contesto non misurato** (visione, punti di forza dei prodotti): il lettore deve sapere che il forecast non le usa.
6. Linguaggio non promozionale; incertezza dichiarata, non nascosta nelle sfumature.

## 5. Modalità

Il racconto esiste solo in modalità `live`. Nel backtest non serve e non entra nel dataset di calibrazione, quindi non porta rischio di leakage.

## 6. Scope (rivisto 2026-10-09)

Tre classi ammesse:

| Classe | Definizione | Esempi indicativi (da verificare) |
|---|---|---|
| A. Beni tangibili | maggioranza dei ricavi da beni fisici | Apple, TSMC, Novo Nordisk, Datalogic, Technogym, Tesla, Boeing, Coca-Cola |
| B. Software B2C | ricavi pagati dai consumatori (acquisti, abbonamenti, in-app) | Bending Spoons, Duolingo |
| C. Software professionale essenziale per aziende di prodotto | strumenti per progettare, simulare, testare, produrre beni fisici (CAD, CAE/simulazione, PLM, EDA, CAM). Il criterio è la **funzione** del prodotto, non il settore dei clienti | Autodesk, Dassault Systèmes, Cadence, Synopsys |

Fuori scope: finanza e assicurazioni, software aziendale orizzontale (CRM, HR, ERP generico, collaboration), cloud e infrastruttura, consulenza e servizi IT, telecom, piattaforme finanziate dalla pubblicità, servizi di contenuti in streaming. Le aziende ibride si classificano per prevalenza dei ricavi.

Conseguenze:
- JPMorgan resta fuori. **Bending Spoons rientra** (classe B), ma solo in modalità live: quotata da luglio 2026, non ha storico per il backtest. Il ramo `bank` del calcolatore Financials resta inattivo.
- **Il Financials Agent non è validato sul software.** Il software ha caratteristiche che v2 non ha mai visto: patrimonio netto spesso negativo (ROE non definito), ricavi differiti che deprimono il current ratio, compensi in azioni e ammortamenti da acquisizioni che distorcono il margine netto, crescita trainata da acquisizioni. Serve uno stress test su 2-3 aziende software prima di includerle nel campione, con lo stesso metodo usato per i failure mode di v2.
- **Geopolitical:** per il software la base di esposizione è il mix di ricavi; minacce specifiche (controlli all'export di EDA/CAD verso la Cina, localizzazione dei dati) vanno nella rubrica.
- L'agente intake classifica in `scope_class` (A/B/C) e rifiuta il resto.

## 7. Decisioni aperte (con default proposto)

1. Casi di confine del software: piattaforme pubblicitarie e streaming di contenuti fuori scope (default: sì); criterio per la classe C basato sulla funzione del prodotto (default: sì).
2. Benchmark del forecast relativo: indice di mercato ampio del listino principale, in valuta locale, coerente con la scelta del TSR (default: sì).
3. Lunghezza e lingua del racconto: 1-2 pagine, italiano, con opzione inglese (default: sì).
4. I punti di forza dei prodotti restano contesto non misurato in v1; un eventuale fattore "prodotto/moat" misurato in Risk & Opportunity si valuta dopo i primi risultati (default: sì).
