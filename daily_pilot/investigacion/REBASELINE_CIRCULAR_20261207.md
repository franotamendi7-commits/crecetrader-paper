# Re-baseline con null circular — cartera validada (22 pares)

Fecha: 2026-12-07. Método: null circular = desplazar TODO el OHLC un offset aleatorio (preserva
la estructura de tendencia, rompe el alineamiento temporal). 20 turnos por (par, estrategia).
`p_circular = (#turnos ≥ real + 1)/(20+1)`; `OK` si `p < 0.05`.

Script: `daily_pilot/scripts/rebaseline_circular.py` · salida: `datos/resultados_rebaseline_circular.jsonl`.

---

## Resultado por par

| Par | Estrategia | n | real_R | null_media_R | p_circular | Veredicto |
|---|---|---|---|---|---|---|
| ARBUSDT | reversion | 191 | +77.88 | +72.13 | **0.048** | ✅ OK |
| USDBRL | bos | 150 | +36.50 | +33.35 | **0.048** | ✅ OK |
| XRPUSDT | reversion | 372 | +108.40 | +108.61 | 0.095 | RUIDO |
| SLV | bos | 55 | +30.00 | +27.62 | 0.095 | RUIDO |
| BTCUSDT | pullback | 2429 | +383.43 | +357.88 | 0.143 | RUIDO |
| GDX | bos | 57 | +37.50 | +33.85 | 0.143 | RUIDO |
| COPX | bos | 52 | +8.75 | +7.15 | 0.286 | RUIDO |
| GLD | bos | 63 | +25.25 | +22.39 | 0.333 | RUIDO |
| ECH | bos | 47 | +16.00 | +15.46 | 0.476 | RUIDO |
| BOVA11 | bos | 48 | +6.00 | +4.94 | 0.524 | RUIDO |
| THETAUSDT | pullback | 1417 | +233.33 | +231.94 | 0.619 | RUIDO |
| HBARUSDT | pullback | 1259 | +118.49 | +116.44 | 0.619 | RUIDO |
| INJUSDT | bos | 228 | +24.75 | +24.62 | 0.619 | RUIDO |
| DOGEUSDT | bos | 351 | +19.50 | +19.31 | 0.619 | RUIDO |
| DIA | bos | 70 | +8.50 | +8.07 | 0.667 | RUIDO |
| EWY | bos | 52 | +12.25 | +12.30 | 0.809 | RUIDO |
| DOTUSDT | bos | 289 | +9.25 | +10.61 | 0.857 | RUIDO |
| ETCUSDT | pullback | 1433 | +81.22 | +102.13 | 0.952 | RUIDO |

**18 chequeados → 2 sobreviven (ARB reversion, USDBRL bos).**

Fuera de esta tabla (no re-checkeados acá):
- **Scale-in** (BTC, XRP, HBAR, LINK, AVAX, FIL, NEAR): **muerto por look-ahead** (`test_scalein_corregido.py`, 0/30 pares).
- **SHY** (rango lateral, mean-reversion): el null de signos **es el correcto** para mean-reversion, así que se **mantiene** (15/20 seeds, WF +0.838).

---

## Veredicto

La cartera "validada" de 23 pares colapsa a **3 honestos**:

| Par | Estrategia | Por qué queda |
|---|---|---|
| ARB | reversion | null circular p=0.048, E=+0.37R, WF +0.50 |
| USDBRL | bos | null circular p=0.048, E=+0.24R |
| SHY | rango | mean-reversion, null signos correcto, 15/20 |

**Sale todo el resto** (20 pares): pullback 4 (BTC/THETA/HBAR/ETC), reversion XRP, BOS cripto 3
(INJ/DOGE/DOT), BOS ETF/forex 9 (BOVA11/COPX/DIA/ECH/EWY/GDX/GLD/SLV), scale-in 7 (look-ahead).

**Por qué caen:** pullback y BOS son momentum/breakout. Su `real_R` positivo era la tendencia base
de la muestra — el null circular (que conserva esa tendencia) lo reproduce casi idéntico
(THETA real 233R vs null 232R; XRP rev 108R vs null 109R). El edge no existe.

---

## Propuesta de cambio (cartera_mixta.json — pendiente tu OK)

1. `estrategias.pullback.pares` → `[]` (4 fuera).
2. `estrategias.reversion.pares` → `["ARBUSDT"]`.
3. `estrategias.scalein.pares` → `[]` (7 fuera).
4. `estrategias.bos.pares` → `["USDBRL"]` (11 fuera, queda USDBRL).
5. `tracker_paper.pares` → `["ARBUSDT"]`.
6. Sección `pares`: marcar los 20 como `estado: "DESCARTADA · null circular 2026-12-07"`.

**Efecto en vivo:** el tracker paper quedaría operando solo ARB; el dash perdería ~20 cards.
Es PAPER_ONLY y reversible (backup en `datos/_backup_rebaseline_20261207/`).

¿Aplico el recorte a `cartera_mixta.json` + regenero read-model/dash, o querés revisar algo antes?
