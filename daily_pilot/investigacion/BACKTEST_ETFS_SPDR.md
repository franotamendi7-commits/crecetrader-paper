# BACKTEST ETFs SECTORIALES SPDR — 29/11/2026

## Origen

Captura de Quantfury de Francisco: 11 ETFs sectoriales SPDR que faltaban.
`XLB XLC XLE XLF XLI XLK XLP XLRE XLU XLV XLY`.
Confirmado: ninguno estaba en cartera, en resultados previos ni tenia velas.

## Datos

- Descarga: 11/11 OK, 991 velas 4h cada uno (mismo metodo anti-rate-limit de la tanda 3).
- Backtest: 44 pruebas (11 pares x 4 estrategias), gate estricto de `backtest_etfs3.py`.

```
veredictos: 7 DESCARTAR · 18 DECAY_TEST · 19 MUESTRA_CORTA · 0 VALIDAR
falsos VALIDAR (test.n=0): 0
```

## Hallazgo relevante

18 resultados tienen `p=0.000` con `n>=20` — **pero ninguno es VALIDAR**:
- 9 tienen `test.n=0` → decay sin muestra de validacion.
- 8 tienen `test.E` negativo → decaye fuera de muestra.
- El unico con `test.E>0` es `XLY pullback` (`+0.200`) pero con
  `test.n=10` (menos de 20) y `real=-0.194` (negativo).

Esto confirma otra vez que el gate `DECAY_TEST` hace su trabajo: sin el,
18 casos habrian quedado como "VALIDAR" por el p-value.

## Casos con p<0.05 y muestra real

```
XLB pullback  n106 real-0.104 test.n4  test.E-1.000
XLC pullback  n103 real-0.155 test.n1  test.E-1.000
XLC reversion n27  real-0.424 test.n7  test.E-0.161
XLK pullback  n92  real+0.370 test.n5  test.E-1.000
XLV pullback  n112 real+0.446 test.n18 test.E-0.167
XLY pullback  n103 real-0.194 test.n10 test.E+0.200
XLY reversion n23  real+0.895 test.n7  test.E-0.277
```

## Decision

**No agregar ninguno a cartera.** Cerrado el capitulo de ETFs.
Siguiente frente segun Francisco: **futuros**.

Artefactos:
- `daily_pilot/datos/velas/{XLB,XLC,XLE,XLF,XLI,XLK,XLP,XLRE,XLU,XLV,XLY}_4h.json`
- `daily_pilot/datos/resultados_etfs_spdr.jsonl`

PAPER_ONLY intacto.
