# Prova pilota — protocollo (v0.1, 2026-12-19)

Decisa con Simone il 2026-12-19. Casi e stato di avanzamento in `pilot_cases.csv`.

## 1. A cosa serve (e a cosa no)

Serve a tre cose:
1. misurare **costo e affidabilità** della raccolta dati point-in-time;
2. vedere se l'AI **si lascia contaminare dal futuro** (leakage), soprattutto sulle aziende famose;
3. avere una **prima impressione su quali pillar** hanno qualcosa da dire.

**Non serve a dimostrare che il modello funziona.** Con circa 150 casi si vedono solo segnali forti e il rendimento dipende molto dalla fortuna; un legame debole (correlazione di rango ~0.05) richiede migliaia di osservazioni indipendenti. Serve a decidere se vale la pena costruire il campione grande.

## 2. Criteri di selezione (concordati)

1. Solo aziende **quotate**, con storico di prezzi dal 2016.
2. Solo **aziende di prodotti** (classe A) più qualche **software di progettazione** (CAD, simulazione, EDA: classe C).
3. Mix di notorietà: 10 molto famose, 10 medie, 10 poco note (con alcune italiane). Le poco note servono a misurare il leakage.
4. Almeno 5 aziende **poi andate male, in crisi o uscite dal listino**, per evitare di scegliere solo i vincitori.
5. Settori vari: elettronica, farmaceutica, alimentare, industria, auto, aerospaziale, semiconduttori.

Risultato: 30 aziende, 10 per gruppo di notorietà, 10 in crisi o uscite dal listino (Boeing, Intel, GE, Philips, GoPro, Safilo come "crisi"; IMA, Tupperware, Revlon, Nautilus/BowFlex come "uscite dal listino"). L'elenco completo con settore, borsa e benchmark è in `pilot_cases.csv`.

Esclusa dopo verifica: Cree/Wolfspeed (cambio di nome e cessione del business LED nel 2021 rendono i dati non confrontabili tra le date; fallimento 2025 con cancellazione delle vecchie azioni). Sostituita da STMicroelectronics.

Verifiche sullo stato (ricerca web, 2026-12-19): Revlon (fallimento giugno 2022, rimossa dal NYSE a ottobre 2022, uscita dal fallimento a maggio 2023), Tupperware (fallimento e procedura di delisting NYSE a settembre 2024), BowFlex/Nautilus (fallimento marzo 2024, delisting NYSE), GoPro (ancora quotata, con avvisi Nasdaq sul prezzo minimo). IMA: l'acquisizione da parte di BC Partners con offerta pubblica è del 2020-2021, quindi **l'uscita dal listino è anteriore a quanto avevo assunto** (non 2022): il caso IMA 2021 è marcato non valido e il 2020 da controllare.

## 3. Date e orizzonte

- T0: **31 marzo di ogni anno, dal 2017 al 2021** → 5 date × 30 aziende = 150 casi (149 validi, IMA 2021 escluso).
- Orizzonte misurato nella prova: **12 mesi** (da T0 al 31 marzo dell'anno dopo). Le finestre finiscono al più tardi il 31 marzo 2022.
- Conseguenza da tenere presente: le crisi lontane (Tupperware 2024, BowFlex 2024) cadono **fuori** dalle finestre a 12 mesi. La prova non può dire se i pillar le anticipavano con anni di anticipo, solo se descrivevano bene i 12 mesi successivi.

## 4. Metodo per ogni caso

Si finge di essere a T0. Quattro valutazioni **indipendenti**, una per pillar, seguendo le specifiche del repo (`docs/`): ognuna senza vedere le altre.

- Regole point-in-time dell'agente intake (`docs/intake_agent_spec.md`, sezione 5): fonti con data ≤ T0, data di pubblicazione e non di competenza, dati come originariamente riportati, `null` con motivo se l'informazione manca, nessun linguaggio retrospettivo, autodichiarazione finale degli elementi che potrebbero essere contaminati dal futuro.
- Financials: voci grezze da filing → calcolatore (`src/financials_calculator.py`).
- Management, Risk & Opportunity, Geopolitical: fattori da 1 a 5 con motivazione e fonti datate, secondo le rubriche in `docs/`.
- Per ogni pillar: punteggio, fattori, fonti, flag e autodichiarazione. Registrare anche **costo** (numero di ricerche, tempo) e **affidabilità** (campi mancanti).

## 5. Rendimento realizzato

- Rendimento totale (prezzo più dividendi) a 12 mesi, in valuta locale, meno il rendimento dell'indice ampio del listino principale (colonna `benchmark`).
- Limite noto: per le small cap un indice di grandi aziende (es. S&P 500) mescola l'effetto taglia nel rendimento relativo.
- Uscita dal listino dentro la finestra: usare il prezzo dell'offerta o l'ultimo prezzo negoziato, e annotarlo.

## 6. Analisi

Per ciascun pillar, da solo:
- correlazione di rango (Spearman) tra punteggio e rendimento relativo a 12 mesi;
- confronto tra il terzile migliore e il peggiore;
- intervallo di incertezza con ricampionamento per azienda (le osservazioni della stessa azienda non sono indipendenti);
- stesso calcolo separato per gruppo di notorietà e per anno.

Controllo del leakage: confrontare la qualità e la dispersione dei giudizi tra aziende famose e poco note; cercare linguaggio retrospettivo; verificare le date delle fonti.

Soglia di lettura: con ~150 casi un pillar "ha qualcosa da dire" solo se il segnale è forte e coerente tra gruppi e anni. Un risultato nullo non è una smentita.

## 7. Stato (2026-12-19)

- [x] Criteri, elenco delle 30 aziende e matrice dei 150 casi.
- [ ] **Rendimenti realizzati: bloccato.** La shell di questa sessione non raggiunge le fonti di prezzo (stooq.com e query1.finance.yahoo.com rifiutati dalla rete della sessione), e il fetch web legge solo pagine uscite da una ricerca. Servono host di prezzo abilitati nelle impostazioni (Settings → Capabilities) oppure i dati forniti a mano.
- [ ] Valutazioni dei 4 pillar sui 150 casi: non avviate. Ogni caso richiede una raccolta dati manuale per quattro pillar; non è completabile in una singola sessione. Va eseguita a lotti, salvando i risultati nel CSV a ogni lotto.
- [ ] Analisi e lettura dei risultati.
