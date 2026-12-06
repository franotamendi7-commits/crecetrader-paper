# PROMPT A GROK — decisión de método: cómo resolver el caso "corrección" en la jerarquía C01

> Leé esto y decidí **cuál de 3 opciones** es la correcta para el mapeo del caso "corrección" en el gate de señales forward del paper tracker. **Read-only.** No modifiques nada.

## Contexto (repo: /Users/franciscootamendi/YouTubeTradingAgent)

Hay un gate C01 (jerarquía W>D>4H) en `daily_pilot/scripts/tracker_paper.py` (función `actualizar`). Se calcula `allowed_dir` por par usando `jerarquia.determinar(w,d,1)` (en `core/jerarquia.py`) y `regimen_de` (en `core/tramos.py`). Cuando `determinar` devuelve `'correccion'`, el gate tiene que **resolver a long/short** (determinar no lo hace). Hoy lo resuelve así (línea ~286):

```
elif _dj == 'correccion': _a = 'long' if _wn == 'alcista' else ('short' if _wn == 'bajista' else None)
```

Es decir: **corrección → la dirección del semanal** (W alcista → long; W bajista → short).

## El problema

El docstring de `core/jerarquia.py:8-14` dice lo contrario:

```
W alcista  + D correccion               -> CORRECCION (short temporal)
W bajista  + D correccion               -> CORRECCION (long temporal)
```

O sea: la corrección es la dirección **temporal (opuesta al W)**, no la del W. El gate actual mapea a la dirección del W — el opuesto. (Auditoría previa: "NO APROBADO — el gate no se sostiene en el caso correccion".)

## Las 3 opciones

**A · Temporal (opuesta al W)** — la corrección se opera en la dirección temporal:
- W alcista + D corrección → **short**
- W bajista + D corrección → **long**
- (Equivale a: la dirección del D, que en corrección es la opuesta del W.)

**B · Dirección del W** — la corrección se opera en la dirección del semanal (lo que hace hoy el gate):
- W alcista + D corrección → **long**
- W bajista + D corrección → **short**

**C · No operar** — la corrección no se emite (bloquear la señal forward; es contraterrena y de bajo win rate):
- W alcista + D corrección → no se emite
- W bajista + D corrección → no se emite

## Lo que quiero que analices (leé el código real)

1. `daily_pilot/core/jerarquia.py` (docstring + `determinar` + `sin_semanal`) y `daily_pilot/core/tramos.py`.
2. `daily_pilot/scripts/tracker_paper.py` (el gate C01) y cómo se usa el mapeo en `agente_ticket.py` / el dashboard v5 (¿otros consumidores del mapeo?).
3. La lógica del C01: W manda, D/4H confirman **o corrigen**. Cuando el D corrige al W, ¿la operación va con la corrección (temporal) o con el W?
4. **Reproducí los 3 casos** con `determinar` real (W alcista/D corrección/4H alcista; W bajista/D corrección/4H bajista) y mirá qué hace cada opción (emite qué, bloquea qué).

## Qué te pido

- Recomendá **cuál de A/B/C** es la correcta (o la mejor), con:
  - la razón (semántica del C01 + coherencia con el docstring y con los demás consumidores),
  - la evidencia (`archivo:línea` + salida de `determinar`/reproducción),
  - el impacto en el backtest/forward (¿qué señales se emiten de más/menos?),
  - y si hay una **4.ª opción** mejor que estas 3, decila.
- No modifiques nada. Si algo no se sostiene, decilo con `archivo:línea` y reproducción.

## Formato
- Recomendación: **A / B / C** (o "ninguna, propon D"), + 3-6 bullets de razón y evidencia.
- Si querés, una tabla: opción | qué emite en (W alcista, D corrección) | (W bajista, D corrección) | pros | contras.
