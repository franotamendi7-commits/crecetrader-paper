# UNIVERSO CURADO DE ACCIONES — 30/11/2026

## Criterio (objetivo, no por fama)

79 tickers: top market cap + IA/semis, energía, financieras y mega caps de consumo/salud.
Excluidos ADRs/illíquidos. Sin elegir por "nombre conocido" — se eligió por
liquidez e historia de velas.

## Resultado del batch

```
79/79 velas 4h reales verificadas
316 pruebas (79 × 4 estrategias)
118 resultados con profit > 0
68 pares finales (1 estrategia por par)
```

## Confirmación (multi-split 50/60/70 + 20 seeds)

```
16 VALIDAR con profit>0 → 11 OK → 8 tras filtro de seeds>=14
```

Fuera: BRK-B (13/20, DD 7.31%), EOG (10/20), MPC/OXY/XOM/BAC/LLY (condicionales).

## Cartera final ($100, riesgo 0.17%)

```
Acción  Estrategia  Profit/año  DD      Seeds  Score  Capital
AAPL    pullback     +4.70%     1.87%   17/20   2.51   $19.7  ← mejor
PSX     pullback     +3.13%     1.53%   16/20   2.05   $16.1
VLO     pullback     +3.41%     1.70%   19/20   2.01   $15.8
TSM     pullback     +4.27%     2.38%   18/20   1.79   $14.1
MSFT    pullback     +3.20%     2.38%   19/20   1.34   $10.5
TMO     bos          +1.70%     1.43%   14/20   1.19   $ 9.3
NOW     pullback     +2.92%     2.72%   18/20   1.07   $ 8.4
CRWD    pullback     +2.13%     2.72%   15/20   0.78   $ 6.1
                                                      ─────
                                                      $100.0
```

Deduplicación: TMO tenía dos estrategias válidas; se quedó `bos` (score 1.19 > pullback 0.66).

## Observación

**AAPL es la mejor acción — y también estaba en el lote 1.** Confirma que el
pipeline es consistente: el mismo par vuelve a salir con el mismo score 2.51.

El capital se asigna por score = profit/DD. Ningún DD supera 2.72% con 0.17%.
Todos con profit positivo y al menos 14/20 semillas.

## Estado

Quedan ~1.817 acciones del listado original. El pipeline por lotes sigue disponible.

PAPER_ONLY. Sin órdenes reales.
