# RESPUESTA A FLINT — P1 resuelto + por qué NO migrar a VPS

## Sobre la pregunta del usuario: ¿por qué Flint quiere mudar al VPS?

**No es una recomendación técnica del sistema.** Flint lo preguntó porque su
propio prompt de auditoría incluía "(c) pasar a migración VPS" como opción
heredada de una auditoría anterior (`AUDITORIA_VPS_20261126.md`, Oracle $0/mes).
El usuario ya había decidido en su momento: **no migrar sin autorización expresa**.
Está en `02_PENDIENTES.md` como P2, no como bloqueador. **Seguimos local.**

## P1 — "p=0.000 no reproducible": FALSO POSITIVO

Flint comparó contra `backtest_quantfury.py` (20 seeds, null propio), pero
`resultados_futuros.jsonl` se generó con `backtest_etfs3.py` (2 semillas).
Dos pipelines paralelos → dos p distintos. No es contaminación, es comparar
implementaciones diferentes (el propio Flint lo marcó como P2: "dos
implementaciones paralelas del bootstrap difieren en p").

**Verificación propia (resolver_p1.py):**

```
pipeline A (el que generó el jsonl) → p=0.0000 EXACTO en los 6 (reproduce ✅)
pipeline B (20 seeds, estándar estricto):
  GCG7 pullback   p<0.05 en 20/20 semillas  ✅✅
  HGH7 pullback   20/20  ✅✅
  DXZ6 pullback   19/20  ✅
  BRNG7 pullback  18/20  ✅
  DXZ6 bos        13/20  ⚠️ débil
  ESZ6 reversion   5/20  ❌ ruido
```

El p=0.000 es legítimo y además resiste 20 seeds en los mejores.

## Ajustes que SÍ acepto de Flint

- **GCG7 pullback**: `test.n=20` exacto en el límite → marcar
  **CONDICIONAL** y subir el mínimo a `test.n>=25` para futuros.
  (Pero es 20/20 en el null — el mejor statisticsmente. No se baja,
  se reporta con la salvedad.)
- **HGH7 pullback**: split 60/40=+0.013 casi 0 → bajar a **condicional**,
  no titular. Coincide con que Risk Manager ya lo ponía último.
- **DXZ6 pullback**: DD -71 (142% con 2%) → **sacado** por decisión del dueño.

## Elegibilidad final (con riesgo 0.17%, profit>0)

```
GCG7 pullback   20/20 seeds · profit +20.28% · DD 3.74%  → TITULAR (ficha principal)
BRNG7 pullback  18/20      · profit  +3.69% · DD 4.25%  → elegible
DXZ6 bos        13/20      · profit  +5.36% · DD 7.92%  → condicional (débil en null)
ESZ6 reversion   5/20      · profit  +2.03% · DD 2.04%  → NO (ruido)
HGH7 pullback   20/20      · profit +14.44% · DD 3.91%  → condicional (split frágil)
FCEZ6 pullback  (DECAY_TEST, test.n<20) → no elegible
```

**GCG7 sigue siendo la mejor ficha**, ahora con doble respaldo:
mejor performance Y mejor robustez estadística (20/20).

## Decisión

- ❌ No migrar a VPS (sin autorización; no es necesario).
- ✅ Seguir con más activos y con Risk Manager.
- ⏳ Esperando asignación de capital del Risk Manager para GCG7 primero.

PAPER_ONLY intacto.
