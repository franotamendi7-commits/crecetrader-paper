# PROMPT PARA SOLAR — FIX de auditoría 2026-12-07 (PAPER_ONLY, read-only hasta el diff)

Eres un agente de corrección de código. Aplicá SOLO los 5 fixes de abajo. No refactorices,
no toques nada que no esté listado, no cambies lógica de motor de trading más allá de lo pedido,
no hagas push. Trabajo local sobre `~/YouTubeTradingAgent`, rama `crecetrader-limpio`.

## Reglas generales
- Un commit por fix, mensaje claro, SIN push.
- Antes y después de cada fix, corré las verificaciones y pegá el resultado.
- Si un diff no aplica limpio (archivo cambió), pará y reportá, no improvises.
- PAPER_ONLY. No hay órdenes reales.
- Los números de línea son del HEAD `e1e128ba`; usá el patch tool de Hermes para no desalinear.

---

## FIX 1 (P1) — Correción: sizing a 1.5%, no a 0.35%

**Archivo:** `daily_pilot/scripts/tracker_paper.py`

**Problema:** cuando `determinar()` devuelve `correccion`, la op registra `riesgo_usd` de 1.5%
($4.50), pero `size_position` se llama con `pct=0.35%`, así que `unidades`/`notional`/`margen`
quedan 4.3x más chicos. El read model hace `resultado_usd = R * riesgo_usd`, inflando el USD.

**Cambio LONG (línea 366):**
```python
# ANTES
                sz = EV.size_position(s['entry'], s['stop'],
                                      pct=EV.RIESGO_SHY if par == 'SHY' else EV.RIESGO_PCT) or {}
# DESPUÉS
                sz = EV.size_position(s['entry'], s['stop'], pct=_pct) or {}
```

**Cambio SHORT (línea 432):**
```python
# ANTES
                sz = EV.size_position_short(s['entry'], s['stop']) or {}
# DESPUÉS
                sz = EV.size_position_short(s['entry'], s['stop'], pct=_pct) or {}
```

**Nota importante:** `_pct` ya está definido antes, dentro del bloque `if o is None:` (línea 344
para LONG, línea 418 para SHORT). El bloque de sizing solo corre cuando `not o.get('congelado')`,
que únicamente es verdadero para ops recién creadas — o sea, exactamente cuando `_pct` está en
scope. No hay riesgo de `NameError`.

**Test a sumar/regenerar:** confirmá que `test_c01_correccion.py` sigue pasando (15/15; 16/16 con la aserción) y añadí
una aserción: para una op `tipo_operacion=='correccion'`, `unidades == round(300*0.015/ (entry-stop))`.

---

## FIX 2 (P2) — Métricas forward: incluir PARCIAL_BE / BE

**Archivo:** `daily_pilot/scripts/tracker_paper.py`, línea 199.

**Problema:** `_cerrado_paper()` (línea 170-173) trata `PARCIAL_BE` y `BE` como cerradas, pero el
filtro de métricas forward usa `estado.startswith('CERRADA')`, dejando fuera los resultados forward
de 0R y sesgando `forward_E` al alza.

**Cambio:**
```python
# ANTES
        fwd_out = [float(o.get('resultado_R') or 0.0) for o in fwd
                   if str(o.get('estado') or '').startswith('CERRADA')]
# DESPUÉS
        fwd_out = [float(o.get('resultado_R') or 0.0) for o in fwd
                   if _cerrado_paper(o)]
```

**Verificación:** `_cerrado_paper` es función de módulo, ya visible en ese punto. Sin cambios de import.

---

## FIX 3 (P2) — Hacer explícito que no hay SHORT_VALIDADAS (decisión, no código)

**Archivo:** `daily_pilot/scripts/tracker_paper.py`, línea 397.

**Problema:** `getattr(EV, 'SHORT_VALIDADAS', {})` devuelve `{}` porque nada define `SHORT_VALIDADAS`.
La corrección promete emitir LONG y SHORT, pero en producción solo emite LONG (el SHORT solo corre
en el test, que lo inyecta a mano).

**Pedido:** NO cambies la lógica. Sólo añadí un comentario de una línea arriba del loop documentando
"no hay shorts validados todavía; `SHORT_VALIDADAS` está indefinido a propósito y esta sección es
no-op". Si preferís, definí `SHORT_VALIDADAS = {}` explícito en `estrategias_validadas.py` con el
mismo comentario — pero elegí UNA de las dos, no ambas.

---

## FIX 4 (P3) — Alertas: no marcar replay como "nuevas" ni "vistas"

**Archivo:** `daily_pilot/scripts/alertas_senales.py`, líneas 80-84.

**Problema:** las ops con `origen != 'forward'` se agregan a `vistos` y a `nuevas`, aunque las
replay nunca disparan alerta. `nuevas` se usa para decidir si reescribir el estado, así que
`any(nuevas.values())` puede ser True por replays sin ninguna forward nueva.

**Cambio:**
```python
# ANTES
                if o.get('origen') != 'forward':
                    if marcar:
                        vistos.add(key)
                        nuevas[nombre].add(key)
                    continue
# DESPUÉS
                if o.get('origen') != 'forward':
                    continue
```

**Atención:** verificá que `vistos` todavía se persiste para las forward que sí alertan (el `continue`
anterior no debe romper el flujo de forward). Corré el test de alertas si existe; si no, verificá
que `--preview`/estado sigue funcionando.

---

## FIX 5 (P3) — scalein: "R" que no es R-multiple

**Archivo:** `daily_pilot/scripts/scalein_fibo.py`, líneas 113-114.

**Problema:** `'R':(exit_price-stop)/stop` es un ratio de precio sobre stop, no un R-multiple, y
`R_entrada` es "% de target sobre stop" (se usa como filtro `MIN_R`), no R.

**Cambio (mínimo, sin tocar el filtro):**
```python
# ANTES
                    'pnl':pnl,'ret_pct':100*pnl/CAPITAL,'R':(exit_price-stop)/stop,
                    'R_entrada':(tgt-stop)/stop if stop>0 else 0.0,
# DESPUÉS
                    'pnl':pnl,'ret_pct':100*pnl/CAPITAL,
                    'R': (pnl / (CAPITAL*RIESGO_TOTAL)) if CAPITAL and RIESGO_TOTAL else 0.0,
                    'R_entrada':(tgt-stop)/stop if stop>0 else 0.0,  # se mantiene como filtro MIN_R
```

Si preferís no redefinir semántica de `R_entrada`, dejalo como está y sólo corregí `R`. Documentá
en el docstring qué significa cada uno.

---

## Verificación (corré todo al final y pegá resultados)

```bash
cd ~/YouTubeTradingAgent
python3 -B -c "import ast; ast.parse(open('daily_pilot/scripts/tracker_paper.py').read())"   # compila
python3 -B -c "import ast; ast.parse(open('daily_pilot/scripts/alertas_senales.py').read())"
python3 -B -c "import ast; ast.parse(open('daily_pilot/scripts/scalein_fibo.py').read())"
python3 -B daily_pilot/tests/run_all.py          # read-only: debe seguir 16 OK / 0 FAIL (incl. test_c01 15/15)
python3 -B daily_pilot/scripts/ledger.py         # debe seguir: forward=20, validas=8, cuarentena=11, total_r=-1.3828
git diff --stat                                    # revisá que SÓLO tocaste los 4 archivos esperados
```

**Criterio de aceptación:** `run_all.py` sigue en verde (16/16), el ledger da exactamente los mismos
números de la auditoría, y `git diff` toca sólo `tracker_paper.py`, `alertas_senales.py`,
`scalein_fibo.py` y (si elegiste) `estrategias_validadas.py`. Si algo de verde a rojo o cambia el
ledger, revertí ese fix y reportá.

## Entregable
- Resumen: por fix, "aplicado OK / no aplica / bloqueado", con el diff real aplicado.
- Output de `run_all.py` y `ledger.py`.
- Nada commit-eado sin confirmar que las verificaciones pasan. Hacé los commits, NO pushees.
