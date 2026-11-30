# CIERRE DE FUTUROS — 30/11/2026

## Universo procesado

```
Captura 1: 14 contratos (BRNG7, BTCZ6, CLF7, DXZ6, ESZ6, FCEZ6, FDAXZ6,
           GCG7, HGH7, HOF7, INDZ26, KCH7, NGF7, NIYZ6)
Captura 2: 13 contratos nuevos (NQZ6, PAH7, PLF7, RBF7, RTYZ6, SBH7, SIH27,
           VXZ6, YMZ6, ZCH7, ZNH7, ZSF7, ZWH7) — NGF7 y NIYZ6 ya estaban
TOTAL: 27 contratos únicos · TODOS con velas 4h reales
```

## Filtros aplicados (en este orden, sin excepciones)

1. **Gate formal**: `n>=20`, `p<0.05`, `test.n>=20`, `test.E>0`.
2. **Doble verificación**: `real>0` y splits 50/60/70 positivos.
3. **Multi-seed (20 semillas)**: `p<0.05` en la mayoría. <10/20 = ruido → fuera.
4. **Profit > 0** sobre $100 con riesgo 0.17%. Negativo nunca entra.
5. **Exclusión por DD**: `|DD_R| × 0.02 > 1` → fuera (DXZ6 pullback, 142%).
6. **Fragilidades de Flint**: `test.n=20` límite o split 60/40≈0 → CONDICIONAL (peso 50%).
7. **Un par = una estrategia**: se queda la de mayor score (ZWH7 bos, no pullback).

## Cartera final (capital $100 · riesgo 0.17% por operación)

```
#  Par      Estrategia  Profit/año  DD      Seeds  Score  Peso   Capital
1  GCG7     pullback     +20.28%    3.74%   20/20  5.42  2.710  $27.3  COND (test.n=20)
2  RTYZ6    reversion     +5.53%    2.72%   12/20  2.03  2.030  $20.4  OK
3  HGH7     pullback     +14.44%    3.91%   20/20  3.69  1.845  $18.6  COND (split 60/40)
4  PLF7     pullback      +6.33%    6.63%   18/20  0.95  0.950  $ 9.6  OK
5  BRNG7    pullback      +3.69%    4.25%   18/20  0.87  0.870  $ 8.8  OK
6  ZWH7     bos           +2.51%    3.21%   15/20  0.78  0.780  $ 7.9  OK
7  RBF7     bos           +1.80%    4.44%   11/20  0.41  0.410  $ 4.1  OK
8  DXZ6     bos           +5.36%    7.92%   13/20  0.68  0.340  $ 3.3  COND (13/20)
                                                          ─────
                                                          $100.0
```

Peso = score × (1 si OK, 0.5 si condicional). Capital = peso / suma pesos × 100.

## Fuera (con motivo)

```
ESZ6 reversion  → 5/20 semillas = ruido (Flint/Hermes)
FCEZ6 pullback  → DECAY_TEST, no pasa gate formal
DXZ6 pullback   → DD 142% con 2% (decisión del dueño)
ZWH7 pullback   → duplicado, se queda bos (score mayor)
GCG7 bos, CLF7 bos, FDAXZ6 pullback, etc. → profit negativo o gate
```

## Resultado

- **8 pares, todos con profit > 0**, ninguno con DD que pueda fundar la cuenta.
- **GCG7 sigue siendo el titular** ($27.3), aunque con peso reducido por `test.n=20`.
- **Capital asignado: $100 exactos** (estándar del dueño).
- El riesgo por operación sigue siendo 0.17% en TODOS, sin importar la ficha.
- 20x de Quantfury cambia el margen, nunca el riesgo.

## Estado

**FUTUROS CERRADO.** Siguiente frente: **ACCIONES**.

PAPER_ONLY. Sin comisiones, slippage ni roll de futuros. Sin orden real.
