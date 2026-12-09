# Pre-registro — candidato `volbreak_atr` (BTCUSDT 4h)

> **ESTADO: RECHAZADO — NO VALIDADO.** La auditoría honesta cerró **NO SIGNIFICATIVO**:
> ver `investigacion/AUDITORIA_VOLBREAK_20261208.md`. El mejor E real del universo buscado
> queda por debajo de la mediana del null del máximo (P=0.85–0.89). **No se monta en PAPER.**
> BTCUSDT se cierra sin edge.

## Regla exacta (congelada — no tocar por resultados)
- **Activo / TF:** BTCUSDT, velas 4h (datos Binance desde 2017-08).
- **Indicadores:**
  - `rolling_high` = máximo de `high` en las últimas **120** velas, tomado con `shift(1)`
  - `rolling_low`  = mínimo de `low`  en las últimas **120** velas, tomado con `shift(1)`
  - `avg_vol` = media de `volume` en **120** velas
  - `ATR` = ATR(120)
- **LONG:** `close > rolling_high + 1.0·ATR` **Y** `volume > 2.0·avg_vol` → entrar al **open de la vela siguiente (t+1)**.
- **SHORT:** `close < rolling_low − 1.0·ATR` **Y** `volume > 2.0·avg_vol` → entrar al open t+1.
- **Stop / Target:** stop 2% / target 6% (3:1). *(La variante ancha 3%/9% también funcionaba, pero la geometría ancha infla la varianza y el null del máximo — ver auditoría. Usar 2/6 como base.)*
- **Horizonte máximo:** 30 velas (time-exit al close).
- **Tamaño:** fijo por riesgo (1R = stop). Dirección long+short.
- **Costos:** 0.10%/lado comisión + 0.05%/lado slippage = 0.30% ida-vuelta, incluidos en el R.

## Evidencia backtest (NO auditada aún)
| frame | n | win | E neto R | per-trade | DD | null p (individual) | WF |
|---|---|---|---|---|---|---|---|
| 4h 2/6 | 170 | 45.9% | +93.1 | +0.548 | −11.5 | 0.001 | 4/4 folds + |
| 4h 3/9 | 170 | 50.6% | +105.6 | +0.621 | −7.1 | 0.001 | 4/4 folds + |
| 6h 2/6 | 115 | 43.5% | +54.9 | +0.477 | −10.9 | 0.001 | parcial |

## Auditoría honesta (en curso)
1. **Concentración:** top-5 trades = 15% del E; E sin top-5 = +78.9R. → no es outlier puro. ✅
2. **Independencia:** 120 vs 55 (Jaccard 0.66); 6h vs 4h (85% solapado). → NO son confirmaciones independientes, es 1 señal. ❌ (corrige el claim de "3 confirmaciones")
3. **WF OOS anidado (sin fuga):** spec elegida sólo en train, congelada, test held-out → 4/4 folds +, pooled +80.6R / +0.445 per-trade. ✅ *pero*
4. **Null del máximo (White RC) sobre el universo buscado:** ❌ PENDIENTE confirmación fina. Preliminar (B=8): real best +567 (macro_mom 4h 3/9) vs null-max mediana +795, p95 +1113 → **p=0.78, NO significativo**.

## Veredicto esperado
Si el null del máximo se confirma NO significativo → **no hay edge BTC** (el candidato no supera el best-of-N). No se monta en PAPER.
