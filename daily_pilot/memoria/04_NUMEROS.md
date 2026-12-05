# 04 · NÚMEROS VERIFICADOS

Solo valores con salida real de herramienta. No estimados.

## Estrategias

- ETFs tanda 3: 44 filas → 1 VALIDAR / 20 DECAY_TEST / 3 DESCARTAR / 20 MUESTRA_CORTA.
- SHY reversion: `n=194`, `E=+1.2343`, `win 39.2%`, `PF 3.03`, `DD -28.0`.
  Null 20 semillas: 15/20 con p<0.05. WF 60/40 +0.5465 · 70/30 +0.8383 · 80/20 +0.1453.
  Journal == backtest: DIF 0.0.
- Cartera mixta previa: 35.6 señales/mes, `E=+0.217R`, win 46.6%, PF 1.45.
- Scale-in: 291 ops, 97.9% win, +$11.138,82, DD -$17.18, riesgo 2%.
- BOS: 768 ops, 50.0%, +49.75R, DD -27.50R.

## Sistema

- E1 store: 42 videos / 34.061 cues / 6.831 claims.
- Suite: 15 OK · 0 FALLO · FUENTES INTACTAS.
- 8 jobs launchd `com.crecetrader.*`.
- Video vigente: `DTmS7zDo6TE`, 1440 cues, 1503s, rango BTC 55.000-67.000 para diciembre.

## Riesgo

- Capital histórico: $6.000. `scalein_fibo.py` usa $5.680,38.
- Tracker paper: capital $300, riesgo 0.35% ($1,05) salvo SHY 2% ($6,00).
- 20x: margen = notional/20; el riesgo no cambia por apalancamiento.
