# ACCIONES — LOTE 1 (captura 30/11, 1.936 resultados sugeridos)

## Aclaración del usuario

"Tenemos casi 2000" = **1.936 acciones en el listado**, no capital.
Por el volumen se procesa **por lotes** con el mismo pipeline de futuros.

## Lote 1 — 14 tickers visibles de la captura

```
8TRA, A, A5G, AA, AAL, AALB, AAOI, AAON, AAP, AAPL, AB, ABBV, ABCB, ABCB4
```

Los 14 tenían velas 4h reales. Las no-US necesitan sufijo Yahoo:

```
8TRA→8TRA.DE · A5G→A5G.IR · AALB→AALB.AS · ABCB4→ABCB4.SA
El resto (A, AA, AAL, AAOI, AAON, AAP, AAPL, AB, ABBV, ABCB) sin sufijo.
```

## Backtest

```
56 pruebas → 6 VALIDAR → 4 profit>0 → 4 OK (multi-split + 20 seeds)
```

```
par     estrategia  profit/año  DD     WR      E      seeds  score
AAPL    pullback     +4.70%    1.87%  47.3%  +0.504  14/20   2.51
A       pullback     +1.57%    2.55%  39.6%  +0.218  16/20   0.61
A       bos          +1.39%    2.80%  60.6%  +0.154  14/20   0.50
AALB    pullback     +1.07%    3.40%  37.9%  +0.146  12/20   0.31
```

Los 4 tienen splits 50/60/70 positivos. Ningún DD supera 3.4% con 0.17%.

## Asignación Risk Manager (un par = una estrategia)

A tiene dos estrategias válidas → se queda `pullback` (score 0.61 > 0.50).

```
AAPL pullback  score 2.51 → $59.5   (mejor del lote)
A    pullback  score 0.61 → $14.5
AALB pullback  score 0.31 → $ 7.4
A    bos       → descartado por duplicado con A pullback
... el resto del capital queda sin asignar hasta completar los 1.936 tickers
```

No forzamos $100 con solo 3 pares: se asigna proporcionalmente y el resto
se completa cuando se procesen más lotes. Regla: nunca meter profit negativo
solo para "llenar" la cartera.

## Siguiente

Faltan ~1.922 acciones. Se procesan en lotes de ~14-30 con el mismo pipeline.
Cada lote se commitea por separado.

PAPER_ONLY. Sin órdenes reales.
