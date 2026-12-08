# PROMPT EJECUCIÓN — Tablero de señales (rediseño presentación, SOLO render)

Sos un ingeniero trabajando en `~/YouTubeTradingAgent` (rama `crecetrader-limpio`).
Modo **PAPER_ONLY** (obligatorio): no hay órdenes reales, no tocás datos vivos.

## Objetivo

Reorganizar el tablero para que un trader vea **primero la señal viva** y después el
monitoreo ordenado por cercanía. **La data ya está completa en el read model** — el
problema es que el generador la pinta mal (entierra la señal, ordena por categoría y
no por proximidad). No hay que calcular nada nuevo: solo reordenar y exponer campos que
ya existen.

## Arquitectura (NO la cambies)

```
motor_velas  →  build_read_model.py  →  datos/dashboard_read_model.json
                                        →  generar_dashboard_v6.py  →  dashboard/index.html
```

**Archivo único a editar:** `daily_pilot/scripts/generar_dashboard_v6.py` (401 líneas,
función `render()` + `CSS`). Nada más.

**PROHIBIDO tocar:** `motor_velas*`, `build_read_model.py`, `tracker_paper.py`,
`tracker_bos.py`, `tracker_scalein.py`, `datos/velas/*`, `datos/tracker_*.json`.
El generador **lee** `dashboard_read_model.json` y **no escribe** nada de eso. No cambies
el read model ni el esquema: solo cómo se renderiza.

## Contrato de datos (campos reales del read model, verificado hoy)

`rm['signals']` (lista; hoy 1 elemento = la señal viva). Cada elemento:
```json
{
  "par": "USDBRL", "display": "USDBRL", "direccion": "LONG", "estado": "ABIERTA",
  "estrategia": "bos_long", "estrategia_label": "BOS 4h+1h",
  "tf_senal": "4h", "tf_confirmacion": "1h", "tf_stop": "4h",
  "entrada": 5.5947, "stop": 5.4762, "stop_actual": 5.5947, "target": 5.7724,
  "cantidad": 25.32, "riesgo_usd": 3.0,
  "senal_fecha": "2026-12-02 00:00", "abierta_en": "2026-12-02T04:00:00Z",
  "precio": 5.7034, "r_no_realizado": 0.9173, "usd_no_realizado": 2.75,
  "plan_reproducible": false, "plan_nota": "...", "plan_motivo": "sin_setup_en_senal_ts"
}
```
Riesgo:beneficio se **calcula** en el render:
- LONG: `(target - entrada) / (entrada - stop)`
- SHORT: `(entrada - target) / (stop - entrada)` — con stop != entrada; si `stop == entrada`, mostrar "—".

`rm['monitoring']` (38). Cada elemento: `par`, `display`, `categoria` (`Cripto`/`Divisa`/
`ETF`/`Futuros`/`Acciones`), `precio`, `cambio_24h` (número, %), `estado`
(`RECHAZADO`/`SIN FORMACIÓN`/`EN SEÑALES`/…), `semaforo` (`ok`/`warn`/`bad`/`gray`),
`motivo` (string legible), `setups[]`. Cada setup: `estrategia_label`, `modo`
(`forward`/`replay`), `direccion`, `tf`, `distancia_abs_pct` (número), `confirmado`,
`estado`, `motivo`. La función `primary_setup(x)` ya elige el setup a mostrar.

`rm['meta']`: `generado_en` ("2026-12-07T19:49:44Z"), `snapshot_ts` (epoch ms), `video_id`.
`rm['history']` (8), `rm['quarantine']` (11), `rm['metrics']`.

## Cambios exactos en `generar_dashboard_v6.py`

### 1. Hero de SEÑALES primero (el cambio principal)

Hoy la sección Señales está en la línea ~291, **debajo** de Monitoreo, y cada señal se
pinta como un `<div class="chip">` de texto plano. Eso entierra la única señal accionable.

- Mové la sección **Señales arriba de todo** (antes de Monitoreo, después del
  `<div class="hoy">` y los `filters_html`).
- Renderizá cada señal como **tarjeta hero destacada** (borde `var(--ok)` verde, ancho
  100%, padding generoso). Contenido, arriba→abajo:
  1. Línea título: `● SEÑAL VIVA — {display} · {direccion}` + badge verde `OK`.
  2. Sub: `{estrategia_label} · {tf_senal}/{tf_confirmacion}/{tf_stop}` + `abierta {senal_fecha}`.
  3. Grilla de números (reusá el estilo `.kpi`): **Entrada / Stop / Target / R:R /
     Riesgo USD / Cantidad / R no realizado / USD no realizado**. Usá `fmt_precio`.
  4. R no realizado y USD no realizado **en color**: verde si `>= 0`, rojo si `< 0`.
  5. Si `plan_reproducible is False`, badge `plan no reproducible` + su `plan_nota` en gris.
- Si `signals` está vacío: estado vacío claro `Sin señal forward activa` (centrado, gris).
- Titular de sección: `Señales · {len(signals)} forward activas` (quito el "1" escondido).

### 2. Monitoreo ordenado por proximidad, no por categoría

Hoy los grupos se ordenan por `categoria` (Cripto→…→Acciones) y dentro, por orden de
lista. Cambialo:

- Orden de semáforo: `ok`(0) → `warn`(1) → `bad`(2) → `gray`(3).
- Dentro de cada semáforo, ordená por **distancia ascendente** (`distancia_abs_pct` del
  `primary_setup`, menor = más cerca de la señal). Par sin setup → al final de su color.
- Conservá las píldoras de filtro por `categoria` (funcionan: `data-grupo` + `display:none`),
  pero el orden dentro de "Todo" es el de proximidad. Podés ordenar solo la vista "Todo"
  y dejar cada grupo por categoría cuando hay filtro activo, si querés.

### 3. Card de monitoreo con dato accionable

Añadí a cada `.mcard` (hoy solo par/precio/estrategia/estado/modo/motivo):
- `cambio_24h` junto al precio: `+2.74%` verde / `−1.20%` rojo (ya está en `cambio_24h`).
- El precio con `cambio_24h` en la `.top`, y el `modo` (`forward`/`replay`) como badge sutil.

### 4. Legibilidad / jerga

- `snapshot {epoch ms}` (header, línea ~274) → **`actualizado {hora relativa}`**. Calculá
  al render: `("hace %d min" % round((now−generado_en).total_seconds()/60))` con
  `generado_en` parseado de `rm['meta']` (ISO UTC). Dejá el epoch en un `title=""` para debug.
- Corregí **`Leído`** en el subtitle (hoy sin tilde, línea 272). No uses la palabra
  "read model" como jerga visible: `Leído del read model` → `Datos reales · PAPER ONLY`.
- Añadí leyenda corta (de una línea, bajo el header) que explique los conteos:
  `Monitoreo = universo completo. Señales = forward abiertas. Historial = cerradas.
  Cuarentena = rechazadas.` — porque hoy `38 · 1 · 8 · 11` no suma y confunde.
- Uniformá idioma ES en las etiquetas visibles (`monitoring` → `Monitoreo`, `forward` →
  `forward` con leyenda, etc.).

## Qué NO hacer

- No toques `build_read_model.py`, `motor_velas*`, trackers, velas, ni el JSON del read model.
- No agregues canvas/gráficos (la página no lleva chart; el canvas vive solo en
  `generar_auditoria_velas.py`).
- No agregues fetch de red ni dependencias nuevas. Todo es render de un JSON local.
- No cambies la lógica de `primary_setup()` salvo que agregue una llave de orden; si la
  tocás, verificá que `build_setups_map()` siga indexando igual (`m[par + "|" + id]`).

## Verificación obligatoria (evidencia real, no afirmes)

```bash
cd ~/YouTubeTradingAgent
# hashes ANTES de generar (probar que no escribís datos):
sha256sum daily_pilot/datos/tracker_paper.json daily_pilot/datos/tracker_bos.json \
  daily_pilot/datos/tracker_scalein.json daily_pilot/datos/dashboard_read_model.json > /tmp/antes.sha

# regenerar con el intérprete del LaunchAgent (leé ProgramArguments de com.crecetrader.dash-refresh):
#   <python_interpretador> daily_pilot/scripts/generar_dashboard_v6.py
# (si no sabés el interpretador, usá /usr/bin/python3 y avisá que lo corriste con ese)

# hashes DESPUÉS (deben ser IDÉNTICOS a /tmp/antes.sha):
sha256sum daily_pilot/datos/tracker_paper.json daily_pilot/datos/tracker_bos.json \
  daily_pilot/datos/tracker_scalein.json daily_pilot/datos/dashboard_read_model.json > /tmp/despues.sha
diff /tmp/antes.sha /tmp/despues.sha && echo "NO ESCRIBIÓ DATOS"

# verificar el render:
grep -c 'SEÑAL VIVA' daily_pilot/dashboard/index.html          # >= 1 si hay señal
grep -c 'USDBRL' daily_pilot/dashboard/index.html              # señal presente
grep -c 'Entrada' daily_pilot/dashboard/index.html             # hero con campos
```

- Los hashes de los 4 archivos de datos deben ser **idénticos antes y después** (el
  generador es read-only). Si alguno cambia, parás y reportás — NO es tu cambio.
- El hero debe mostrar la señal real (hoy `USDBRL LONG`, entrada `5.5947`, stop `5.4762`,
  target `5.7724`, R:R `1.5`, riesgo `$3`).
- Commit **solo** `daily_pilot/scripts/generar_dashboard_v6.py` + el `index.html`
  regenerado (`git add` de esos dos, no `-A`). Local, **sin push**.

## Fuera de alcance (no lo toques)

- Capa de alertas a Discord (`alertas_senales.py`) y su estado: es otro trabajo.
- Feed de velas de los ETFs, limpieza de huérfanos, re-baseline de snapshot: ya en curso
  por otra vía; no interfieras.
