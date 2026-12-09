# BANCO DE CANDIDATOS BTCUSDT — filtro null sintetico (ampliado)

PAPER_ONLY. Par: BTCUSDT | TF: 4h | Velas: 500 (2026-09-16 -> 2026-12-08)

Costos: comision 0.10% + slippage 0.05% por pasada. Stop 2.0% / Target 4.0% (2:1) base. Horizonte 30 barras. Muestra minima 30 trades.

Null sintetico: 1000 sims, block bootstrap, percentil 95. Seed 42.

Categorias: Base (20) + Gestion de posicion (6) + Regimen EMA200 (6) + Multi-timeframe 4h/1d (6).

| regla | cat | n trades | acierto% | esperanza R | p-valor | veredicto |
|---|---|---:|---:|---:|---:|---|
| MA cross 20/50 (golden) long | Base | 6 | 0.0 | -1.15 | 0.848 | MUESTRA CHICA (no declarar) |
| MA cross 50/200 (golden) long | Base | 0 | 0.0 | NA | 1.0 | MUESTRA CHICA (no declarar) |
| Precio cruza EMA200 al alza long | Base | 1 | 0.0 | -1.15 | 0.9918 | MUESTRA CHICA (no declarar) |
| EMA50 pendiente positiva long | Base | 10 | 40.0 | -0.008 | 0.2329 | MUESTRA CHICA (no declarar) |
| Momentum 5 velas >3% long | Base | 9 | 33.3 | -0.15 | 0.371 | MUESTRA CHICA (no declarar) |
| Momentum 20 velas >5% long | Base | 5 | 20.0 | -0.4 | 0.5431 | MUESTRA CHICA (no declarar) |
| Rotura maximo 20 velas long | Base | 11 | 0.0 | -1.15 | 0.991 | MUESTRA CHICA (no declarar) |
| Rotura minimo 20 velas short | Base | 29 | 48.3 | 0.264 | 0.402 | MUESTRA CHICA (no declarar) |
| RSI(14) rebote desde <30 long | Base | 11 | 36.4 | -0.318 | 0.421 | MUESTRA CHICA (no declarar) |
| RSI(14) rechazo desde >70 short | Base | 2 | 100.0 | 1.148 | 0.1874 | MUESTRA CHICA (no declarar) |
| Mean reversion z<-2 long | Base | 21 | 28.6 | -0.352 | 0.418 | MUESTRA CHICA (no declarar) |
| Mean reversion z>+2 short | Base | 10 | 60.0 | 0.65 | 0.209 | MUESTRA CHICA (no declarar) |
| Baja vol (ATR/px<2.5%) + uptrend long | Base | 33 | 18.2 | -0.616 | 0.749 | RUIDO |
| Alta vol (ATR/px>4%) + downtrend short | Base | 1 | 0.0 | -1.15 | 1.0 | MUESTRA CHICA (no declarar) |
| Solo lunes long | Base | 12 | 25.0 | -0.4 | 0.476 | MUESTRA CHICA (no declarar) |
| Solo viernes short | Base | 12 | 75.0 | 0.729 | 0.153 | MUESTRA CHICA (no declarar) |
| Donchian breakout 10 long | Base | 26 | 11.5 | -0.804 | 0.906 | MUESTRA CHICA (no declarar) |
| Donchian breakdown 10 short | Base | 36 | 50.0 | 0.22 | 0.447 | RUIDO |
| Regresion lineal slope>0 R2>0.5 long | Base | 11 | 18.2 | -0.749 | 0.733 | MUESTRA CHICA (no declarar) |
| Regresion lineal slope<0 R2>0.5 short | Base | 11 | 63.6 | 0.553 | 0.268 | MUESTRA CHICA (no declarar) |
| Donchian breakout 10 long — stop movil a BE tras +1R | Gestion de posicion | 26 | 11.5 | -0.65 | 0.771 | MUESTRA CHICA (no declarar) |
| Donchian breakdown 10 short — stop movil a BE tras +1R | Gestion de posicion | 36 | 16.7 | -0.247 | 0.65 | RUIDO |
| Donchian breakout 10 long — cierre mitad en +1R, dejar correr | Gestion de posicion | 26 | 26.9 | -0.668 | 0.868 | MUESTRA CHICA (no declarar) |
| Donchian breakdown 10 short — cierre mitad en +1R, dejar correr | Gestion de posicion | 36 | 55.6 | 0.127 | 0.685 | RUIDO |
| Donchian breakout 10 long — 3 objetivos escalonados 1R/2R/3R | Gestion de posicion | 26 | 26.9 | -0.637 | 0.866 | MUESTRA CHICA (no declarar) |
| Donchian breakdown 10 short — 3 objetivos escalonados 1R/2R/3R | Gestion de posicion | 36 | 55.6 | 0.113 | 0.568 | RUIDO |
| Momentum 5 velas >3% long (regimen EMA200) | Regimen | 0 | 0.0 | NA | 1.0 | MUESTRA CHICA (no declarar) |
| Momentum 20 velas >5% long (regimen EMA200) | Regimen | 0 | 0.0 | NA | 1.0 | MUESTRA CHICA (no declarar) |
| Rotura maximo 20 velas long (regimen EMA200) | Regimen | 2 | 0.0 | -1.15 | 0.9984 | MUESTRA CHICA (no declarar) |
| Donchian breakout 10 long (regimen EMA200) | Regimen | 2 | 0.0 | -1.15 | 0.9984 | MUESTRA CHICA (no declarar) |
| Rotura minimo 20 velas short (regimen EMA200) | Regimen | 23 | 56.5 | 0.474 | 0.2042 | MUESTRA CHICA (no declarar) |
| Donchian breakdown 10 short (regimen EMA200) | Regimen | 26 | 57.7 | 0.483 | 0.1772 | MUESTRA CHICA (no declarar) |
| Momentum 5 velas >3% long (MTF: entrada 4h solo si 1d a favor) | Multi-timeframe | 3 | 33.3 | -0.15 | 0.3818 | MUESTRA CHICA (no declarar) |
| Momentum 20 velas >5% long (MTF: entrada 4h solo si 1d a favor) | Multi-timeframe | 2 | 50.0 | 0.35 | 0.2117 | MUESTRA CHICA (no declarar) |
| Rotura maximo 20 velas long (MTF: entrada 4h solo si 1d a favor) | Multi-timeframe | 9 | 0.0 | -1.15 | 0.8639 | MUESTRA CHICA (no declarar) |
| Donchian breakout 10 long (MTF: entrada 4h solo si 1d a favor) | Multi-timeframe | 19 | 10.5 | -0.834 | 0.815 | MUESTRA CHICA (no declarar) |
| Rotura minimo 20 velas short (MTF: entrada 4h solo si 1d a favor) | Multi-timeframe | 21 | 57.1 | 0.564 | 0.163 | MUESTRA CHICA (no declarar) |
| Donchian breakdown 10 short (MTF: entrada 4h solo si 1d a favor) | Multi-timeframe | 23 | 56.5 | 0.546 | 0.17 | MUESTRA CHICA (no declarar) |

**Pasan el null: 0 / 38**

**NINGUNA regla supera el null sintetico.**

Muestra chica (<30): 33 reglas.

## Gestion de posicion — comparacion contra base

| variante | n | acierto% | esperanza R | p-valor | veredicto |
|---|---:|---:|---:|---:|---|
| Donchian breakout 10 long — stop movil a BE tras +1R | 26 | 11.5 | -0.65 | 0.771 | MUESTRA CHICA (no declarar) |
| Donchian breakdown 10 short — stop movil a BE tras +1R | 36 | 16.7 | -0.247 | 0.65 | RUIDO |
| Donchian breakout 10 long — cierre mitad en +1R, dejar correr | 26 | 26.9 | -0.668 | 0.868 | MUESTRA CHICA (no declarar) |
| Donchian breakdown 10 short — cierre mitad en +1R, dejar correr | 36 | 55.6 | 0.127 | 0.685 | RUIDO |
| Donchian breakout 10 long — 3 objetivos escalonados 1R/2R/3R | 26 | 26.9 | -0.637 | 0.866 | MUESTRA CHICA (no declarar) |
| Donchian breakdown 10 short — 3 objetivos escalonados 1R/2R/3R | 36 | 55.6 | 0.113 | 0.568 | RUIDO |

## Regimen (EMA200) — comparacion

| regla | n | acierto% | esperanza R | p-valor | veredicto |
|---|---:|---:|---:|---:|---|
| Momentum 5 velas >3% long (regimen EMA200) | 0 | 0.0 | NA | 1.0 | MUESTRA CHICA (no declarar) |
| Momentum 20 velas >5% long (regimen EMA200) | 0 | 0.0 | NA | 1.0 | MUESTRA CHICA (no declarar) |
| Rotura maximo 20 velas long (regimen EMA200) | 2 | 0.0 | -1.15 | 0.9984 | MUESTRA CHICA (no declarar) |
| Donchian breakout 10 long (regimen EMA200) | 2 | 0.0 | -1.15 | 0.9984 | MUESTRA CHICA (no declarar) |
| Rotura minimo 20 velas short (regimen EMA200) | 23 | 56.5 | 0.474 | 0.2042 | MUESTRA CHICA (no declarar) |
| Donchian breakdown 10 short (regimen EMA200) | 26 | 57.7 | 0.483 | 0.1772 | MUESTRA CHICA (no declarar) |

## Multi-timeframe 4h/1d

| regla | n | acierto% | esperanza R | p-valor | veredicto |
|---|---:|---:|---:|---:|---|
| Momentum 5 velas >3% long (MTF: entrada 4h solo si 1d a favor) | 3 | 33.3 | -0.15 | 0.3818 | MUESTRA CHICA (no declarar) |
| Momentum 20 velas >5% long (MTF: entrada 4h solo si 1d a favor) | 2 | 50.0 | 0.35 | 0.2117 | MUESTRA CHICA (no declarar) |
| Rotura maximo 20 velas long (MTF: entrada 4h solo si 1d a favor) | 9 | 0.0 | -1.15 | 0.8639 | MUESTRA CHICA (no declarar) |
| Donchian breakout 10 long (MTF: entrada 4h solo si 1d a favor) | 19 | 10.5 | -0.834 | 0.815 | MUESTRA CHICA (no declarar) |
| Rotura minimo 20 velas short (MTF: entrada 4h solo si 1d a favor) | 21 | 57.1 | 0.564 | 0.163 | MUESTRA CHICA (no declarar) |
| Donchian breakdown 10 short (MTF: entrada 4h solo si 1d a favor) | 23 | 56.5 | 0.546 | 0.17 | MUESTRA CHICA (no declarar) |

## Walk-forward (2/3 train, 1/3 test) — top 3 reglas base

| regla | n_train | n_test | E_IS | E_OOS | degradacion (OOS/IS) |
|---|---:|---:|---:|---:|---:|
| Rotura minimo 20 velas short | 333 | 137 | -0.416 | 0.35 | -0.842 |
| Mean reversion z<-2 long | 333 | 137 | 0.014 | -0.55 | -40.562 |
| Donchian breakdown 10 short | 333 | 137 | -0.358 | 0.45 | -1.257 |

## Detalle por regla

### MA cross 20/50 (golden) long

- cat: Base
- n trades: 6
- acierto%: 0.0
- esperanza R: -1.15
- p-valor: 0.848
- null p95: 0.7575 | null media: -0.4031 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### MA cross 50/200 (golden) long

- cat: Base
- n trades: 0
- acierto%: 0.0
- esperanza R: None
- p-valor: 1.0
- null p95: 1.85 | null media: -0.3248 | sims validas: 627
- veredicto: MUESTRA CHICA (no declarar)

### Precio cruza EMA200 al alza long

- cat: Base
- n trades: 1
- acierto%: 0.0
- esperanza R: -1.15
- p-valor: 0.9918
- null p95: 1.85 | null media: -0.2279 | sims validas: 612
- veredicto: MUESTRA CHICA (no declarar)

### EMA50 pendiente positiva long

- cat: Base
- n trades: 10
- acierto%: 40.0
- esperanza R: -0.008
- p-valor: 0.2329
- null p95: 0.6114 | null media: -0.3523 | sims validas: 996
- veredicto: MUESTRA CHICA (no declarar)

### Momentum 5 velas >3% long

- cat: Base
- n trades: 9
- acierto%: 33.3
- esperanza R: -0.15
- p-valor: 0.371
- null p95: 0.4866 | null media: -0.2727 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Momentum 20 velas >5% long

- cat: Base
- n trades: 5
- acierto%: 20.0
- esperanza R: -0.4
- p-valor: 0.5431
- null p95: 0.672 | null media: -0.3358 | sims validas: 998
- veredicto: MUESTRA CHICA (no declarar)

### Rotura maximo 20 velas long

- cat: Base
- n trades: 11
- acierto%: 0.0
- esperanza R: -1.15
- p-valor: 0.991
- null p95: 0.3444 | null media: -0.3769 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Rotura minimo 20 velas short

- cat: Base
- n trades: 29
- acierto%: 48.3
- esperanza R: 0.264
- p-valor: 0.402
- null p95: 0.6428 | null media: 0.1518 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### RSI(14) rebote desde <30 long

- cat: Base
- n trades: 11
- acierto%: 36.4
- esperanza R: -0.318
- p-valor: 0.421
- null p95: 0.5105 | null media: -0.3389 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### RSI(14) rechazo desde >70 short

- cat: Base
- n trades: 2
- acierto%: 100.0
- esperanza R: 1.148
- p-valor: 0.1874
- null p95: 1.85 | null media: 0.4119 | sims validas: 955
- veredicto: MUESTRA CHICA (no declarar)

### Mean reversion z<-2 long

- cat: Base
- n trades: 21
- acierto%: 28.6
- esperanza R: -0.352
- p-valor: 0.418
- null p95: 0.2305 | null media: -0.3855 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Mean reversion z>+2 short

- cat: Base
- n trades: 10
- acierto%: 60.0
- esperanza R: 0.65
- p-valor: 0.209
- null p95: 1.2021 | null media: 0.2253 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Baja vol (ATR/px<2.5%) + uptrend long

- cat: Base
- n trades: 33
- acierto%: 18.2
- esperanza R: -0.616
- p-valor: 0.749
- null p95: 0.2642 | null media: -0.3702 | sims validas: 1000
- veredicto: RUIDO

### Alta vol (ATR/px>4%) + downtrend short

- cat: Base
- n trades: 1
- acierto%: 0.0
- esperanza R: -1.15
- p-valor: 1.0
- null p95: 1.85 | null media: 0.4818 | sims validas: 52
- veredicto: MUESTRA CHICA (no declarar)

### Solo lunes long

- cat: Base
- n trades: 12
- acierto%: 25.0
- esperanza R: -0.4
- p-valor: 0.476
- null p95: 0.1941 | null media: -0.4146 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Solo viernes short

- cat: Base
- n trades: 12
- acierto%: 75.0
- esperanza R: 0.729
- p-valor: 0.153
- null p95: 0.9809 | null media: 0.2875 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Donchian breakout 10 long

- cat: Base
- n trades: 26
- acierto%: 11.5
- esperanza R: -0.804
- p-valor: 0.906
- null p95: 0.2531 | null media: -0.3466 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Donchian breakdown 10 short

- cat: Base
- n trades: 36
- acierto%: 50.0
- esperanza R: 0.22
- p-valor: 0.447
- null p95: 0.6021 | null media: 0.1591 | sims validas: 1000
- veredicto: RUIDO

### Regresion lineal slope>0 R2>0.5 long

- cat: Base
- n trades: 11
- acierto%: 18.2
- esperanza R: -0.749
- p-valor: 0.733
- null p95: 0.3556 | null media: -0.4345 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Regresion lineal slope<0 R2>0.5 short

- cat: Base
- n trades: 11
- acierto%: 63.6
- esperanza R: 0.553
- p-valor: 0.268
- null p95: 0.9929 | null media: 0.2881 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Donchian breakout 10 long — stop movil a BE tras +1R

- cat: Gestion de posicion
- n trades: 26
- acierto%: 11.5
- esperanza R: -0.65
- p-valor: 0.771
- null p95: -0.01 | null media: -0.4492 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Donchian breakdown 10 short — stop movil a BE tras +1R

- cat: Gestion de posicion
- n trades: 36
- acierto%: 16.7
- esperanza R: -0.247
- p-valor: 0.65
- null p95: 0.1976 | null media: -0.1648 | sims validas: 1000
- veredicto: RUIDO

### Donchian breakout 10 long — cierre mitad en +1R, dejar correr

- cat: Gestion de posicion
- n trades: 26
- acierto%: 26.9
- esperanza R: -0.668
- p-valor: 0.868
- null p95: 0.3162 | null media: -0.3071 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Donchian breakdown 10 short — cierre mitad en +1R, dejar correr

- cat: Gestion de posicion
- n trades: 36
- acierto%: 55.6
- esperanza R: 0.127
- p-valor: 0.685
- null p95: 1.021 | null media: 0.3295 | sims validas: 1000
- veredicto: RUIDO

### Donchian breakout 10 long — 3 objetivos escalonados 1R/2R/3R

- cat: Gestion de posicion
- n trades: 26
- acierto%: 26.9
- esperanza R: -0.637
- p-valor: 0.866
- null p95: 0.2014 | null media: -0.2896 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Donchian breakdown 10 short — 3 objetivos escalonados 1R/2R/3R

- cat: Gestion de posicion
- n trades: 36
- acierto%: 55.6
- esperanza R: 0.113
- p-valor: 0.568
- null p95: 0.552 | null media: 0.145 | sims validas: 1000
- veredicto: RUIDO

### Momentum 5 velas >3% long (regimen EMA200)

- cat: Regimen
- n trades: 0
- acierto%: 0.0
- esperanza R: None
- p-valor: 1.0
- null p95: 1.1065 | null media: -0.367 | sims validas: 519
- veredicto: MUESTRA CHICA (no declarar)

### Momentum 20 velas >5% long (regimen EMA200)

- cat: Regimen
- n trades: 0
- acierto%: 0.0
- esperanza R: None
- p-valor: 1.0
- null p95: 1.85 | null media: -0.3504 | sims validas: 475
- veredicto: MUESTRA CHICA (no declarar)

### Rotura maximo 20 velas long (regimen EMA200)

- cat: Regimen
- n trades: 2
- acierto%: 0.0
- esperanza R: -1.15
- p-valor: 0.9984
- null p95: 0.5643 | null media: -0.5716 | sims validas: 610
- veredicto: MUESTRA CHICA (no declarar)

### Donchian breakout 10 long (regimen EMA200)

- cat: Regimen
- n trades: 2
- acierto%: 0.0
- esperanza R: -1.15
- p-valor: 0.9984
- null p95: 0.509 | null media: -0.5608 | sims validas: 614
- veredicto: MUESTRA CHICA (no declarar)

### Rotura minimo 20 velas short (regimen EMA200)

- cat: Regimen
- n trades: 23
- acierto%: 56.5
- esperanza R: 0.474
- p-valor: 0.2042
- null p95: 0.7189 | null media: 0.1071 | sims validas: 999
- veredicto: MUESTRA CHICA (no declarar)

### Donchian breakdown 10 short (regimen EMA200)

- cat: Regimen
- n trades: 26
- acierto%: 57.7
- esperanza R: 0.483
- p-valor: 0.1772
- null p95: 0.6891 | null media: 0.1113 | sims validas: 999
- veredicto: MUESTRA CHICA (no declarar)

### Momentum 5 velas >3% long (MTF: entrada 4h solo si 1d a favor)

- cat: Multi-timeframe
- n trades: 3
- acierto%: 33.3
- esperanza R: -0.15
- p-valor: 0.3818
- null p95: 0.725 | null media: -0.2994 | sims validas: 998
- veredicto: MUESTRA CHICA (no declarar)

### Momentum 20 velas >5% long (MTF: entrada 4h solo si 1d a favor)

- cat: Multi-timeframe
- n trades: 2
- acierto%: 50.0
- esperanza R: 0.35
- p-valor: 0.2117
- null p95: 1.1244 | null media: -0.3439 | sims validas: 959
- veredicto: MUESTRA CHICA (no declarar)

### Rotura maximo 20 velas long (MTF: entrada 4h solo si 1d a favor)

- cat: Multi-timeframe
- n trades: 9
- acierto%: 0.0
- esperanza R: -1.15
- p-valor: 0.8639
- null p95: 0.4864 | null media: -0.4453 | sims validas: 999
- veredicto: MUESTRA CHICA (no declarar)

### Donchian breakout 10 long (MTF: entrada 4h solo si 1d a favor)

- cat: Multi-timeframe
- n trades: 19
- acierto%: 10.5
- esperanza R: -0.834
- p-valor: 0.815
- null p95: 0.3686 | null media: -0.3922 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Rotura minimo 20 velas short (MTF: entrada 4h solo si 1d a favor)

- cat: Multi-timeframe
- n trades: 21
- acierto%: 57.1
- esperanza R: 0.564
- p-valor: 0.163
- null p95: 0.8248 | null media: 0.0767 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)

### Donchian breakdown 10 short (MTF: entrada 4h solo si 1d a favor)

- cat: Multi-timeframe
- n trades: 23
- acierto%: 56.5
- esperanza R: 0.546
- p-valor: 0.17
- null p95: 0.7952 | null media: 0.1011 | sims validas: 1000
- veredicto: MUESTRA CHICA (no declarar)
