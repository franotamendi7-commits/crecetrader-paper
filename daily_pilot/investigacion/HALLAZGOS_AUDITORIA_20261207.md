# Hallazgos de auditoría — 2026-12-07 (read-only, para que Solar aplique)

Verificado por Hermes con lectura del código real + reproducción. **No se tocó nada.**
Cada hallazgo: archivo:línea · descripción · evidencia · por qué importa · severidad.
HEAD auditado: `e1e128ba`.

---

## H1 · [P1] La corrección se etiqueta 1.5% pero el sizing usa 0.35%

**Archivo/línea:** `daily_pilot/scripts/tracker_paper.py:344-351` (declara riesgo) · `:365-366` (LONG) · `:431-432` (SHORT)

**Qué pasa:** cuando `determinar()` devuelve `correccion`, la operación se registra con
`riesgo_pct=1.5` y `riesgo_usd = round(CAPITAL * 0.015, 2) = 4.50` (1.5% de $300). Pero el
tamaño de posición (`unidades` / `notional_usd` / `margen_20x_usd`) se calcula llamando a
`size_position(..., pct=EV.RIESGO_PCT)` — es decir **0.35%**, no 1.5%:

```python
# :344   _pct = 0.015 si corrección, si no EV.RIESGO_PCT (0.35%)
# :351   'riesgo_usd': round(CAPITAL * _pct, 2)      -> 4.50 (1.5%)
# :366   sz = EV.size_position(s['entry'], s['stop'],
#              pct=EV.RIESGO_SHY if par=='SHY' else EV.RIESGO_PCT)  # <- siempre 0.35% (o 2% SHY)
# :377   'unidades': sz.get('unidades')              -> 300*0.0035/dist  (riesgo real $1.05)
```

El SHORT es peor: `:432` llama `size_position_short(s['entry'], s['stop'])` **sin pasar `pct`**,
así que defaultea a `RIESGO_PCT` (0.35%) incluso para una corrección que declara 1.5%.

**Evidencia:** `size_position(entry, stop, capital=CAPITAL, pct=RIESGO_PCT)` en
`estrategias_validadas.py:154` (y `size_position_short`:162) devuelven `unidades = capital*pct/dist`.
Con `_pct=0.015` el journal declara riesgo $4.50; con `pct=0.0035` las `unidades` son 1/4.3.

**Por qué importa:** el read model (`ledger.py:297-298`) hace
`resultado_usd = resultado_R * riesgo_usd`. Para una corrección usa `riesgo_usd=4.50`, pero la
posición real está dimensionada a $1.05 de riesgo. El USD queda **inflado ~4.3x** y el margen/notional
no corresponden al riesgo declarado. Es latente hoy (todavía no hay ninguna forward de corrección en
el journal: 0 ops con `tipo_operacion`), pero muerde en cuanto aparezca la primera.

**Fix para Solar:** pasar el `_pct` real al sizing. LONG → `pct=_pct`; SHORT → `size_position_short(..., pct=0.015 if _is_corr else EV.RIESGO_PCT)`.

---

## H2 · [P2] Las métricas forward excluyen PARCIAL_BE / BE

**Archivo/línea:** `daily_pilot/scripts/tracker_paper.py:197-199` (vs `:170-173` que sí las cuenta)

**Qué pasa:** `_cerrado_paper()` (línea 170-173) considera cerradas `CERRADA_*` **y también**
`PARCIAL_BE` y `BE`. Pero el cálculo de métricas forward usa otro criterio:

```python
fwd_out = [float(o.get('resultado_R') or 0.0) for o in fwd
           if str(o.get('estado') or '').startswith('CERRADA')]
```

Es decir, una forward que cierra en `PARCIAL_BE` (0R) o `BE` **no entra** a `forward_cerradas`
ni a `forward_E`. Las métricas principales usan una definición de "cerrada" y las forward usan otra.

**Por qué importa:** precisamente los resultados forward de 0R (los que se re-categorizaron de
`CERRADA_STOP` a `PARCIAL_BE`) quedan fuera del cálculo de expectativa forward, sesgando
`forward_E` al alza y reportando menos `forward_cerradas` de las reales.

**Fix para Solar:** usar `_cerrado_paper(o)` en vez de `startswith('CERRADA')` en la línea 199.

---

## H3 · [P2] El lado SHORT de la corrección no tiene data path en producción

**Archivo/línea:** `daily_pilot/scripts/tracker_paper.py:397`

**Qué pasa:** el bucle de shorts itera `getattr(EV, 'SHORT_VALIDADAS', {})`, pero **nada define
`SHORT_VALIDADAS`** en el módulo (verificado: `grep -rn 'SHORT_VALIDADAS\s*='` no da resultados).
Devuelve `{}`, así que no se emite ningún short, tampoco en modo corrección.

**Por qué importa:** el commit `b595df6a` ("se emite LONG y SHORT") funciona en el test solo porque
el test inyecta `EV.SHORT_VALIDADAS` a mano. En producción, una corrección emite **solo LONG**,
la 1.5% de SHORT nunca sale. No es un crash, pero el comportamiento real difiere de lo que el gate
promete. Conviene explicitarlo (o documentar que no hay shorts validados todavía).

**Fix para Solar:** decisión de Francisco: o dejar un `SHORT_VALIDADAS = {}` explícito con comentario
"sin shorts validados", o no tocar nada y documentarlo en el contrato.

---

## H4 · [P3] Alertas marcan señales replay como "vistas" y las cuentan como "nuevas"

**Archivo/línea:** `daily_pilot/scripts/alertas_senales.py:80-84`

**Qué pasa:**

```python
if o.get('origen') != 'forward':
    if marcar:
        vistos.add(key)
        nuevas[nombre].add(key)   # <- una replay NO es una señal nueva
    continue
```

Una operación `replay` (histórica, que nunca se alertó porque las alertas solo disparan en forward)
se agrega a `vistos` y a `nuevas`. `nuevas` se usa en `main()` (`:145`) para decidir si escribir el
estado: `any(nuevas.values())` puede ser True por replays sin que exista ninguna forward nueva.

**Por qué importa:** el archivo de estado se reescribe y las replay se marcan como "vistas" aunque
nunca generaron una alerta. No manda nada malo a Discord (el envío real pasa por `origen=='forward'`
en `:85+`), pero ensucia el estado y hace que el nombre `nuevas` mienta.

**Fix para Solar:** no agregar a `nuevas` (y probablemente tampoco a `vistos`) en la rama
`origen != 'forward'`; solo marcar seen cuando realmente se arma el mensaje.

---

## H5 · [P3] `scalein_fibo.py` calcula "R" con una fórmula que no es R-multiple

**Archivo/línea:** `daily_pilot/scripts/scalein_fibo.py:113-114`

**Qué pasa:**

```python
'R':(exit_price-stop)/stop,
'R_entrada':(tgt-stop)/stop if stop>0 else 0.0,
```

`R` debería ser un múltiplo de riesgo (`pnl / riesgo_usd_total` o `(exit-entry)/(entry-stop)`).
En cambio es `(exit - stop)/stop`, un **ratio de precio sobre el stop**, que ignora la entrada y
el riesgo. `R_entrada` es "% del target por encima del stop", no un R (y se usa como filtro `MIN_R=0.04`,
que es realmente "target ≥4% sobre stop").

**Por qué importa:** hoy no rompe las métricas (en `metricas()` solo se usan `pnl`/`pct`/`win`/`dd`,
no `R`), pero el campo queda en cada operación con un valor que no significa lo que su nombre dice.
Si alguien más consume `R` pensando que es un múltiplo de riesgo, hace mal los números.

**Fix para Solar:** recalcular `R` como `pnl / (sum(riesgo_usd por pierna))` o documentar que es
"multiplicador sobre stop" y renombrar el campo.

---

## Verificación cruzada (no son bugs, para que Solar no los "arregle")

- `ledger.py` reconstruido hoy: `forward=20 · activas=1 · cerradas=19 · validas=8 · cuarentena=11`,
  `total_r=-1.3828`, `PF 0.6543`, `DD -4.0`, `usd_parcial=1.698`. Coincide con las checks L1–L7d.
- `tracker_bos.py` guard de congelamiento ya lee `congelada`/`congelado` (fix previo) y compila limpio.
- `generar_dashboard_v6.py` / `panel_pro.py` compilan; el `IndentationError` del `.err` es residual (viejo).
- `capacidad`: los 67 derivados (velas/trackers) del día anterior son append-only, sin borrado de histórico.

## Resumen de severidad

| # | Severidad | Dónde | Resumen |
|---|---|---|---|
| H1 | **P1** | tracker_paper.py:365-366,432 | corrección etiquetada 1.5% pero sized 0.35% → USD inflado ~4.3x |
| H2 | P2 | tracker_paper.py:197-199 | métricas forward excluyen PARCIAL_BE/BE |
| H3 | P2 | tracker_paper.py:397 | SHORT de corrección sin SHORT_VALIDADAS en producción |
| H4 | P3 | alertas_senales.py:80-84 | replay marcadas como nuevas/vistas |
| H5 | P3 | scalein_fibo.py:113-114 | "R" no es R-multiple |

Nada es P0 (sin riesgo de crash ni de pérdida real; PAPER_ONLY). H1 es el que conviene atacar
primero: es el único que produce números de dinero incorrectos en el read model.
