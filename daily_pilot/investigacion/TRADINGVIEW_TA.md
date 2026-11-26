# AUDITORÍA: python-tradingview-ta (AnalyzerREST)

2026-11-26 · PAPER_ONLY · solo consultas de lectura, cero órdenes.

## Instalación y prueba

```
pip install tradingview_ta → v3.3.0
Repo: github.com/AnalyzerREST/python-tradingview-ta (MIT, 1260 stars, ARCHIVADO)
```

Consulta real BTCUSDT (screener `crypto`, exchange `BINANCE`) en 1h / 4h / 1d:

| TF | Recomendación | BUY/NEUTRAL/SELL | RSI | EMA10 | close |
|---|---|---|---:|---:|---:|
| 1h | BUY | 13/10/3 | 60,43 | 60.707 | 60.940 |
| 4h | BUY | 11/10/5 | 54,37 | 60.427 | 60.940 |
| 1d | SELL | 3/9/14 | 29,34 | 62.064 | 60.945 |

**Funciona** ✅. Devuelve 91 indicadores + resumen por timeframe.

## El problema (crítico para lo que querés)

Este wrapper **NO devuelve velas OHLC históricas**. Devuelve:
```
summary      → RECOMENDACIÓN + conteo BUY/NEUTRAL/SELL
indicators   → 91 valores (RSI, EMA, MACD, Stoch, ATR, pivot points, etc.)
moving_averages / oscillators → conteos
time         → timestamp de la consulta
```

No hay `open/high/low/close` por vela ni serie histórica. Es un **screener
de análisis técnico en vivo**, no un proveedor de datos para backtest.

## Consecuencia

No puede reemplazar a Binance/Yahoo en el pipeline de backtesting:
- Nuestros detectores (scale-in, pullback, reversión, BOS) necesitan
  series de velas de 6-9 años para calcular EMAs, swings, stops y targets.
- tradingview-ta da **un snapshot actual** de indicadores ya calculados.
- No se puede reconstruir un backtest, ni correr el null de 20 seeds,
  ni el walk-forward, sin las velas.

## Lo que SÍ sirve

Como **confirmación en vivo** (confluencia): si el RSI/EMA/recomendación
de TradingView coincide con la dirección de una señal de nuestros trackers,
suma evidencia. Es exactamente el mismo canal que usás vos para analizar.

Proposal concreto (no aplicado):
- Panel "Validación técnica (confluencia)" del dash Pro → consultar
  tradingview-ta para el par de la señal activa y mostrar
  `RECOMENDACIÓN / RSI / EMA10` como confirmación.
- Nunca usar sus valores para abrir ni cerrar operaciones (PAPER_ONLY).

## Veredicto

| Uso | Sirve |
|---|---|
| Backtest / velas históricas | ❌ NO |
| Reemplazar Binance/Yahoo | ❌ NO |
| Indicadores en vivo para confluencia | ✅ SÍ |
| Dashboard tipo institutional | ✅ SÍ (un panel) |

Instalado en `/usr/bin/python3` (donde está yfinance). No se agregó al repo
ni al pipeline de backtest. Los backtests siguen saliendo de Binance/Yahoo.

**Se deja en cola la integración de confluencia para cuando vuelvas.**
