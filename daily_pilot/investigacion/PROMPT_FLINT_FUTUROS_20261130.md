# BACKTEST FUTUROS + AUDITORÍA FLINT — 30/11/2026

## Parte 1 — Backtest completo (6 candidatos sólidos)

14 contratos Quantfury, velas 4h REALES (Yahoo `XX=F` / `^INDICE`).
56 pruebas: 12 VALIDAR · 17 DECAY_TEST · 16 MUESTRA_CORTA · 11 DESCARTAR.
Doble verificación multi-split redujo 12 → **6 sólidos**.

```
par      estrategia  n    win%   real    dd     null_p  train.E  test.n  test.E  splits 50/60/70/80
BRNG7    pullback   262  39.3  +0.198  -25.0   0.000   +0.250    89    +0.169  +.377/.209/.169/.309
DXZ6     bos        655  63.4  +0.115  -46.6   0.000   +0.172   212    +0.340  +.147/.157/.340/.671
DXZ6     pullback   681  40.1  +0.245  -71.0   0.000   +0.418   272    +0.169  +.071/.111/.169/.496
ESZ6     reversion  119  32.8  +0.240  -12.0   0.000   +0.103    40    +0.567  +.247/.357/.567/.500
GCG7     pullback   534  49.8  +0.534  -22.0   0.000   +0.583    20    +0.350  +.731/.145/.350/.429
HGH7     pullback   470  46.4  +0.432  -23.0   0.000   +0.579   105    +0.143  +.541/.013/.143/.076
```

### Auditoría del null ya realizada (no repetir)

`null_media=0.0` en el jsonl es la **media de p-values**, no un null vacío.
Se verificó que el bootstrap genera señales: BRNG7 22.590 señales en 60 corridas
vs 262 reales, 0 bootstrap vacíos. Los 6 tienen `p=0.000` legítimo.

### Descartados por doble verificación (no reincorporar)

```
BRNG7 bos real-0.002 · CLF7 bos real-0.005 · FDAXZ6 pullback real-0.063
FCEZ6 pullback 80/20=-1.000(n1) · GCG7 bos 80/20=-1.000(n8) · HOF7 bos 80/20=-0.738
```

---

## Parte 2 — Prompt para Flint

Repo: `/Users/franciscootamendi/YouTubeTradingAgent` · rama `crecetrader-limpio`.
**Auditoría SOLO LECTURA.** No modificar nada. Hallazgos `[P0/P1/P2] archivo:línea`.

### Alcance a auditar

1. `daily_pilot/datos/resultados_futuros.jsonl` (56 filas) y
   `daily_pilot/datos/futuros_integridad.json` (14 series).
2. `daily_pilot/investigacion/BACKTEST_FUTUROS.md` y este archivo.
3. Código usado: `backtest_etfs3.py` (`correr_par`, `descargar`),
   `estrategias_frecuencia.py` (`simular`, `detectar_*`).
4. Velas `daily_pilot/datos/velas/<PAR>_4h.json` de los 14 contratos.

### 10 chequeos obligatorios (salida real)

1. Los 14 pares del jsonl de integridad tienen `estado=OK` y n>=200 velas.
2. Mapeo Quantfury→Yahoo correcto (BTC=F, ^FCHI, ^GDAXI, ^BVSP, ^N225, etc.).
   Verificar que `BTCZ6→BTC=F` sea el continuo correcto y no un dato espurio.
3. 56 filas en resultados; veredictos = 12/17/16/11; 0 VALIDAR con test.n=0.
4. Recalcular `real` de los 6 sólidos desde las velas: debe coincidir con el jsonl.
5. Verificar multi-split de los 6: los 4 splits (50/60/70/80) positivos.
6. Confirmar que el null NO está vacío (bootstrap genera señales). Revisar
   `p=0.000` de los 6 — ¿es legítimo o artefacto?
7. Indices con volumen=0 (DXZ6, FCEZ6, FDAXZ6, INDZ26, NIYZ6):
   ¿afecta la simulación? `EF.simular` usa close/high/low, ¿no volumen?
8. GCG7 pullback tiene `test.n=20` exacto (limite del gate). ¿Fragil?
9. HGH7 pullback 60/40=+0.013 (casi 0). ¿Confiable?
10. `metodo/`, FIRMA, `store.db`, webhook intactos; `run_all.py` → 15/15.

### Veredicto esperado

¿Cuáles de los 6 sólidos son **realmente** elegibles para cartera?
¿Hay que bajar alguno por fragilidad (test.n=20, split 60/40 casi 0, indices sin volumen)?
¿El gate necesita又一个 ajuste antes de agregar futuros?

No modificar nada. Auditoría de lectura. PAPER_ONLY.
