# Auditoría de backtests de criptomonedas (read-only)

Fecha: 2026-12-07. Alcance: los 169 resultados de backtest cripto repartidos en 5 JSONL de `daily_pilot/datos/`, más su cruce contra `cartera_mixta.json`.

---

## Veredicto

**Hay un bug de look-ahead en el scale-in que invalida los 7 pares "VALIDAR" más rentables.** El resto (BOS) es honesto; pullback/reversion muestra una inconsistencia de null entre dos pipelines.

---

## [P0 — CONFIRMADO] Scale-in: filtro por resultado (look-ahead / selection bias)

**Archivo:** `daily_pilot/scripts/test_robusto.py:52`

```python
ops = [o for o in S.detectar(v1, v4, CFG) if o.get('R', 0) >= 0.04]
```

`R` es el **R realizado** (`scalein_fibo.py:114` = `pnl / riesgo_total`), no el riesgo-recompensa de entrada. El filtro correcto existe y es `R_entrada` (`scalein_fibo.py:115` = `(target−stop)/stop`), que `detectar_validados()` (`scalein_fibo.py:126-129`) sí usa para `MIN_R`.

**Consecuencia:** el backtest descarta toda operación que haya perdido (`CERRADA_STOP` da R≈−1, `CERRADA_TIEMPO` perdedora R<0) y se queda **solo con los ganadores**. Por eso salen win≈100% y dd≈0.

**Reproducción (velas reales actuales, `/usr/bin/python3`):**

| Par | ops totales | ganadores mantenidos (R≥0.04) | perdedores descartados | R_entrada≥0.04 (filtro correcto) |
|---|---|---|---|---|
| BTCUSDT | 125 | 96 | **29** | 123 |
| AVAXUSDT | 22 | 15 | **7** | 22 |
| NEARUSDT | 14 | 9 | **5** | 14 |

**El null usa el mismo filtro viciado** (`test_robusto.py:62`), así que también descarta sus propias pérdidas y produce `null_media` gigante (300–1200 R). La comparación `p<0.05` queda corrompida de punta a punta: no mide si el edge supera al azar, mide ganadores-filtrados contra ganadores-filtrados.

**Impacto:** los 7 pares "VALIDAR" del scale-in (BTC, XRP, HBAR, LINK, AVAX, FIL, NEAR) están en `cartera_mixta.json` (con `E_R=0.45` y sin null) y el tracker `tracker_scalein.json` los opera en forward sobre una validación falsa.

---

## [P1 — CONFIRMADO] Pullback/reversion: dos null que no coinciden

`cartera_mixta.json` da por validados pullbacks que el re-run estricto de 20 seeds descarta:

| Par | cartera_mixta (null 7 seeds) | test_pullback_reversion (20 seeds, sign-permutación) |
|---|---|---|
| THETA pullback | `null_p=0.0`, seeds `7/7`, wf_test +0.119 | **p=0.286 → DESCARTAR** |
| ETC pullback | `null_p=0.025`, seeds `5/7`, wf_test −0.147 | **p=0.571 → DESCARTAR** |
| HBAR pullback | `null_p=0.0`, seeds `7/7`, wf_test **−0.154** | no re-testeado (fuera de los 22) |
| BTC pullback | `null_p=0.013`, seeds `5/7` | no re-testeado |

- ARB/XRP reversion figuran en cartera con solo `wf_test` positivo, **sin null_p** — su validación no pasó por el null estricto.
- Los 5 JSONL (test_robusto, test_bos, test_pullback_reversion, quantfury) usan **el mismo** null de sign-permutación de 20 seeds. No hay dos null entre ellos; la divergencia es contra el null de 7 seeds con el que se construyó `cartera_mixta.json` para pullback.

---

## [P2 — CONFIRMADO] p=0.0476 es el piso (resolución gruesa)

`test_robusto.py:63` (y homólogos): `p = (cant_null≥real + 1) / (SEEDS + 1)`, con `SEEDS=20`.

Mínimo posible = `1/21 = 0.0476`. **Los 12 "VALIDAR" pegan exactamente ese techo** → todos "le ganaron a las 20 semillas null", pero no hay graduación entre ellos. Limitación de método, no bug.

---

## Sanos — BOS (INJ/DOGE/DOT)

`test_bos.py` no filtra por resultado (solo `len(sen) < 8`), el `simular()` tiene pro/contra honesto (BE en 1R, parcial en 1R, stop −1R, target +1.5R), y da WR ~50% con DD real y R modesto (INJ +26.75R, DOGE +22.5R, DOT +9.25R). Son los únicos edges cripto que pasan el null estricto de 20 seeds **sin** look-ahead.

---

## Resumen de impacto

| Estrategia | Veredicto | Edges legítimos |
|---|---|---|
| Scale-in (7 pares) | **INVALIDADO por look-ahead** | 0 |
| Pullback | validación de cartera no reproduce a 20 seeds | **1** (INJ pullback, p=0.0476) |
| Reversion | sin null estricto en cartera | — |
| BOS | honesto | **3** (INJ, DOGE, DOT) |
| Short | honesto | **1** (XRP reversion_short) |

Edges cripto reales bajo el estándar estricto: **INJ, DOGE, DOT (BOS), INJ (pullback), XRP (short)** — 5 filas, 4 pares únicos.

---

## Detenido.

Pendiente de decisión de Francisco:
1. **P0 scale-in**: corregir el filtro a `R_entrada` y re-correr los 7 pares (¿o sacar el scale-in del universo paper hasta re-validar?).
2. **P1 pullback/reversion**: decidir qué null es canónico (7 seeds vs 20 seeds) y re-baselinar `cartera_mixta.json`.
3. ¿Aplico los fixes o solo querías el informe?
