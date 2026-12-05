# ACCIONES — LOTE 2 (ABEV..ACGL de la captura)

## Resolver conflicting tickers

- `ABEV` y `ABEV3` → ambos `ABEV3.SA` (mismo instrumento, se deduplica).
- `AC` aparece dos veces en la captura: Arca Continental (`AC.MX`, bandera MX)
  y Accor (`AC.PA`, bandera FR) → se procesan como `AC_MX` y `AC_PA`.
- `ABI` sin velas 4h → `SIN_VELAS` (no se insiste).
- Resto con sufijo: `ABN.AS`, `ACA.PA`, `ACE.MI`.

## Backtest

```
52 pruebas → 5 VALIDAR → 4 profit>0 → 1 OK
```

```
par     estrategia  profit/año  DD     WR      E      seeds  estado
ABN     pullback     +4.55%    3.91%  42.1%  +0.296  13/20   OK ✅
ABN     bos          +5.48%    2.38%  68.6%  +0.302  10/20   COND (split 60/40=-0.063)
AC_PA   pullback     +2.28%    4.93%  38.6%  +0.174  14/20   COND (split 50/50=-0.029)
ACA     bos          +1.11%    5.39%  60.3%  +0.075   4/20   COND (ruido)
```

**Único elegible limpio: ABN pullback** (+4.55%, DD 3.91%, 3 splits positivos, 13/20 seeds).

Nota: ABN bos tiene mayor profit y WR, pero el split 60/40 es negativo (-0.063) →
por la regla de doble verificación se baja a condicional y se descarta frente a
ABN pullback (además sería duplicado del mismo par).

## Acumulado acciones (lotes 1+2)

```
Lote 1: AAPL, A, AALB
Lote 2: ABN
Total acciones confirmadas: 4
```

Faltan ~1.908 acciones del listado de 1.936.

PAPER_ONLY. Sin órdenes reales.
