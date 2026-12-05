# BACKTEST FUTUROS — 14 contratos Quantfury (30/11/2026)

## Velas: TODAS REALES ✅

Francisco pasó 14 futuros de la captura de Quantfury. **Los 14 tienen velas reales**
en Yahoo usando simbolos continuos/indice (no contratos con vencimiento):

```
BRNG7→BZ=F   BTCZ6→BTC=F  CLF7→CL=F    DXZ6→DX-Y.NYB
ESZ6→ES=F    FCEZ6→^FCHI  FDAXZ6→^GDAXI GCG7→GC=F
HGH7→HG=F    HOF7→HO=F    INDZ26→^BVSP KCH7→KC=F
NGF7→NG=F    NIYZ6→^N225
```

Integridad verificada en `futuros_integridad.json`: n=1457..3823 velas 4h,
precios validos, gaps 4h normales. **Los indices (DXZ6, FCEZ6, FDAXZ6, INDZ26,
NIYZ6) tienen volumen=0 en Yahoo** (no reporta volumen para indices);
los precios OHLC son reales. 5 simbolos iniciales fallaron y se recuperaron
con alternativas (`BTC=F`, `^FCHI`, `^GDAXI`, `^BVSP`, `^N225`).

## Backtest: 56 pruebas con gate estricto

```
12 VALIDAR · 17 DECAY_TEST · 16 MUESTRA_CORTA · 11 DESCARTAR
0 falsos VALIDAR (test.n=0)
```

## Doble verificacion (multi-split 50/60/70/80 + real recalculado)

De los 12 `VALIDAR`, **6 son solidos** (real>0 y 4 splits positivos):

```
par      estrategia  real     splits 50/60/70/80
BRNG7    pullback   +0.198   +0.377 / +0.209 / +0.169 / +0.309
DXZ6     bos        +0.115   +0.147 / +0.157 / +0.340 / +0.671
DXZ6     pullback   +0.245   +0.071 / +0.111 / +0.169 / +0.496
ESZ6     reversion  +0.240   +0.247 / +0.357 / +0.567 / +0.500
GCG7     pullback   +0.534   +0.731 / +0.145 / +0.350 / +0.429
HGH7     pullback   +0.432   +0.541 / +0.013 / +0.143 / +0.076
```

**6 debiles** (no incorporar sin mas):

```
BRNG7    bos        real-0.002  (recalc +0.082; real casi 0)
CLF7     bos        real-0.005  (recalc -0.036; negativo)
FCEZ6    pullback   80/20 = -1.000 con n=1
FDAXZ6   pullback   real-0.063  (50/50 y 60/40 negativos)
GCG7     bos        80/20 = -1.000 con n=8
HOF7     bos        80/20 = -0.738
```

## Hallazgo metodologico

El gate `test.E>0` con un solo split (70/30) NO basta: 6 casos pasaron
el gate formal pero tenian `real` negativo o colapsaban en otro split.
La doble verificacion multi-split es obligatoria antes de dar un par por bueno.

## Decision

- **No agregar nada a cartera todavia.** Los 6 solidos son candidatos,
  pendientes de auditoria de Flint y decision de Francisco.
- Los indices con volumen=0 requieren cuidado extra en el sizing real.

Artefactos:
- `daily_pilot/datos/velas/<PAR>_4h.json` (14 archivos)
- `daily_pilot/datos/futuros_integridad.json`
- `daily_pilot/datos/resultados_futuros.jsonl` (56 filas)

PAPER_ONLY intacto.
