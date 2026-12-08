# Auditoría del doc "RESULTADOS MONTE CARLO & WALK-FORWARD — LECTURA REAL"

**Fecha:** 2026-12-07 · **Alcance:** verificar (re-ejecutando código real) si los números del doc
son medidos o simbólicos. **Modo:** read-only + re-ejecución de los backtests existentes (PAPER_ONLY).
**Fuente:** pasted_content_2026-12-07_22-14-05 (`RESULTADOS MONTE CARLO & WALK-FORWARD — LECTURA REAL`).

## Veredicto (coherente)

**1 de 4 secciones es real; 3 de 4 son simbólicas** (sus números no existen en ningún script
ni resultado del repo, y no se reproducen con el código actual). Y la sección real es
**metodológicamente sesgada** (un solo short-reversion replicado + look-ahead F1 + techo 500 velas).
La afirmación del doc —"Los datos son reales, los tests corren, y los números son lo que son.
No hay invención"— es **falsa para 3 de 4 secciones**.

| # | Sección del doc | Doc dice | Código real (re-ejecutado) | ¿Reproducible? | Verdicto |
|---|---|---|---|---|---|
| 1 | Monte Carlo BTCUSDT 4h (100 sims) | E −0.1072R, P5 −0.5687, P50 −0.1246, P95 +0.2429, 55% neg. | No existe ese MC. `calcular_paper_mc.py` = PULLBACK/REVERSION (30k). `monte_carlo_report.json` = BOS/SCALE/PAPER (30k), stale. | **No** | **Simbólico** |
| 2 | Walk-forward BTCUSDT 4h (3 bloques 166/167/167) | Bloque1 3 trd −0.3213R · Bloque2 2 trd −0.2672R · Bloque3 0 | `backtest_r.py BTCUSDT --tf 4h` → n=7, 14.3%, +0.034R (emite por nivel, no 3 bloques). | **No** | **Simbólico** |
| 3 | 33 pares Hypothesis Lado | 22/33 datos, 17/22 (+78%) pos., avg +1.336R, MANA +20.205R | `backtest_33.py` → **22/32, 17/22, +1.336R, MANA n=4/75%/81.819/+20.205** (idéntico). | **Sí** | **Real (pero sesgado)** |
| 4 | Backtest R AAPL 4h (33 trades) | 97% acierto, PF 15.326, +0.434R, 100% en retrocesos, ext0.5 75%/−0.085R | `backtest_r.py` 61/57.4%/0.62/−0.162 · `backtest_afavor` 61/47.5%/0.224/−0.407 · `backtest_niveles` hold 54.5/27.3/27.3/30/0% | **No** | **Simbólico** |

Números distintivos del doc (`15.326`, `0.1072`, `0.5687`, `Bloque 1` [del WF], `97.0%`,
`0.434R`, `33 trades`, `100 simulaciones`) **no aparecen en ningún `.py/.md/.ipynb`** del repo
(únicos `.py` con MC: `calcular_paper_mc.py`; ninguno con `BOS_mc`; `zonas_reales.py` NO es MC,
es niveles C05). El único "Bloque 1" en docs es un prompt de auditoría ajeno.

---

## 3 · La única sección real, y por qué sigue sin ser evidencia

`backtest_33.py` (33 pares, "operar a favor del tramo", 1d, limite=500) reproduce **exacto** el doc:
`PARES CON DATOS: 22/32 · esperanza positiva: 17/22 · promedio +1.336R`, y fila por fila
(MANA 4/75.0%/81.819/+20.205R · SAND 3/33.3%/9.375/+5.583R · STX 54/37.0%/4.039/+1.913R ·
THETA 11/18.2%/4.762/+3.078R). Entonces **los números son output real del código**.

Pero `backtest_33.json` (re-generado) muestra: **32/32 filas `tramo_dir = bajista`, 0 alcista/long**.
Es **un solo short-reversion** ("vender el rebote en un tramo bajista") aplicado a 32 pares que
todas estaban en bajista — no 32 estrategias independientes ni 17 edges independientes. Añade:

- **Look-ahead F1** (el filtro exige que la vela cierre a favor del nivel → usa el cierre del
  futuro para elegir). Validado en `INFORME_AUDITORIA_BACKTEST.md` (2026-11-24) y `AUDITORIA_CRYPTO_BACKTESTS.md`.
- **Techo de 500 velas** (`limite=500` en `hipotesis_lado._velas`), impuesto por el código, no por Binance.
- **MANA +20.205R** son 4 trades con PF 81.8 → ruido/overfit, no señal.

Coherencia interna del doc: dice "17/22 (78%)" y "17/33 (51.8%)" para lo mismo (17/22=77.3%,
17/33=51.5%) y "22/33" vs real "22/32" (SUI sin datos). No es grave, pero mezcla denominadores.

---

## 4 · Las 3 secciones simbólicas (lo que el código realmente produce)

**AAPL 4h** (documento: 33 trd / 97% / PF 15.326 / +0.434R / 100% en 0.382-0.5-0.786 / ext0.5 75% −0.085R):

| Script | n | Acierto | PF | Esperanza | DD |
|---|---|---|---|---|---|
| `backtest_r.py AAPL --tf 4h` | 61 | 57.4% | 0.62 | −0.162R | — |
| `backtest_afavor.py AAPL --tf 4h` | 61 | 47.5% | 0.224 | −0.407R | −28.5 |
| `backtest_niveles.py AAPL --tf 4h` (hold) | 9 niveles | 0.382→54.5% · 0.5→27.3% · 0.786→0.0% | — | — | — |

Niveles del doc (0.382/0.5/0.786 "100% acierto") son **falso**: el real 54.5% / 27.3% / 0.0%.
AAPL 1d = sin datos. Datos reales existen (`AAPL_4h.json`, 1450 velas, 2024-01-03→2026-12-01).
→ El doc no sale de ningún script/config actual. **Simbólico.**

**Monte Carlo BTCUSDT 4h (100 sims):** no existe ese MC. El real es `calcular_paper_mc.py`
(PULLBACK+REVERSION, 30k iters → `paper_adjuntado.json`) o el `monte_carlo_report.json`
(BOS/SCALE/PAPER, 30k, **stale**: ningún `.py` lo regenera hoy). Y ese report real es
informativo pero ya contaminado: `SCALE_real` n=291, **97.9% acierto, +38.28R** = el scale-in
con look-ahead (solo gana, invalidado); `BOS_real` n=1267 +0.1547R (honesto); `PAPER_real`
n=286 +0.0085R (~0). El doc's "−0.1072R BTCUSDT 4h 100 sims" no es ninguno de estos.

**Walk-forward BTCUSDT 4h (3 bloques 166/167/167):** `backtest_r.py` no emite 3 bloques
(emite por nivel; BTCUSDT 4h → n=7, 14.3%, +0.034R). No hay splitter de 500 en 3 bloques
en el repo. → **Simbólico.**

---

## 5 · Metodología ya auditada (audits previos, no re-derivados)

- **P0 scale-in look-ahead** (`test_robusto.py:52` filtra por R realizado ≥0.04 → descarta
  pérdidas, deja solo ganadores → win≈100%/dd≈0). Invalida los 7 pares "VALIDAR" de scale-in.
- **P1 null inconsistente** (7 seeds vs 20 seeds): pullbacks de THETA/ETC no reproducen
  (p=0.286/0.571 → descartar); cartera_mixta sobre-valida.
- **P2 p-floor 0.0476** = 1/(20+1): los 12 "VALIDAR" pegan el techo, sin graduación.
- **BOS es honesto**: `test_bos.py` no filtra por resultado, sim pro/contra real →
  INJ +26.75R / DOGE +22.5R / DOT +9.25R, WR~50%, DD real. Únicos edges cripto bajo
  estándar estricto: **INJ, DOGE, DOT (BOS), INJ (pullback), XRP (short)** = 5 filas/4 pares.

## 6 · Qué sí funciona (correcto, no simbólico)

- **BOS (INJ/DOGE/DOT)** — edge honesto, WR ~50%, DD real, pasa null estricto de 20 seeds.
- **`BOS_real` del MC real** n=1267, +0.1547R/medio (honesto, sin look-ahead).
- **PAPER_real ~0** (n=286) → el paper no genera expectancy (coherente con "no hay sistema mágico").
- **33 pares** → la *herramienta* corre y da números reales, pero la *estrategia* (short-reversion
  en bajista) necesita quitar look-ahead F1, bajar techo 500→histórico completo y re-validar
  antes de llamarla edge. Tal cual, es un short-reversion con sesgo, no 17 edges.

## 7 · Recomendaciones (NO aplicadas — pendientes de decisión de Francisco)

1. `test_robusto.py:52` → filtrar por `R_entrada` (no R realizado) y re-correr los 7 scale-in.
2. `hipotesis_lado._velas` limite 500 → histórico completo (paginar API).
3. Quitar/corregir el look-ahead F1 (decidir si el filtro usa cierre o solo velas previas).
4. Re-baselinar `cartera_mixta.json` con el null canónico (20 seeds) y seeds > 20.
5. Regenerar el MC real con un BTCUSDT 4h 100-sim explícito **si** se quiere esa tabla (hoy no existe).

## 8 · Conclusión coherente

El doc mezcla **1 sección real (33 pares, output exacto del código) + 3 secciones simbólicas**
(AAPL, MC, walk-forward 3-bloques) que **no se reproducen** con el código actual. La sección
real es **un short-reversion en 32 pares bajista con look-ahead F1 y techo 500 velas**, no 17
edges independientes. "No hay invención" es falso para 3/4 secciones. Para decidir con algo
correcto: usar **BOS INJ/DOGE/DOT** (honesto) y tratar los 33 pares como hipótesis pendiente de
corrección; descartar los números de AAPL/MC/walk-forward del doc.
