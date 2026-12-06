# PROMPT DE AUDITORÍA A GROK — fix P1-1 (jerarquía W>D>4H en señales FORWARD) — v2

> Pegá esto en Grok. **Read-only.** Verificá el fix P1-1 (la jerarquía C01 W>D>4H aplicada a las señales forward del paper tracker), incluyendo un P1 que ya se corrigió, y los hallazgos P2/P3 que quedan. No modifiques nada.

## Snapshot
- archivo del fix: `daily_pilot/scripts/tracker_paper.py` (+42 / -2)
- referencia: `daily_pilot/core/jerarquia.py`, `daily_pilot/core/tramos.py`, `daily_pilot/scripts/estrategias_validadas.py`
- suite read-only: 15 OK · 0 FALLO · FUENTES INTACTAS
- suite integración: 16 OK · 1 FALLO (`test_dashboard_v5.py` 16/19 — pre-existing en `generar_dashboard_v5.py`, no toca tracker)

## El fix P1-1 (C01 sin jerarquía W>D>4H → ahora se aplica)
1. Imports: `from tramos import regimen_de`, `from jerarquia import determinar`.
2. En `actualizar()`, antes del bucle de señales, se calcula `allowed_dir` por par:
   - sin velas 1w/1d o excepción → `'any'` (fallback sin gate).
   - `determinar(w,d,h)['direccion']` → long/short/correccion/no_operar.
   - `long`→`'long'`; `short`→`'short'`; `correccion`→ dirección de la semanal (long si W alcista, short si W bajista).
   - **`no_operar`** tiene DOS causas y se distinguen (P1 ya corregido):
     · W=rango/sin det → `'any'` (sin dirección macro → la estrategia 4H procede, no se congela el forward).
     · W direccional (alcista/bajista) pero 4H/D en contra → `'none'` (bloquear ambas: C01 prohíbe).
   - fallback `'any'` ante faltan velas/error. `'none'` lo descartan ambos bucles.
3. Bucles LONG/SHORT: si `ts > desde_ts` (señal nueva) y la dirección contradice `allowed_dir[par]`, se salta (`continue`). Si `ts <= desde_ts` (replay) NO se toca (es el registro). Gates: LONG skip si `allowed_dir in (None,'short','none')`; SHORT skip si `in (None,'long','none')`.
4. `getattr(EV,'SHORT_VALIDADAS',{})` (evita crash si no existe).

## P1 (corregido en esta versión)
El `no_operar` se confundía con W=rango: emitiaba señales cuando el 4H se oponía a un W direccional (C01 las prohíbe). Ahora se distingue por `_w_dir`: W dir + no_operar → `'none'` (bloquea). Verificado: casos D/J/O/P/R/S/T (W dir + 4H en contra) → LONG=0 SHORT=0; W=rango (C/I) → permitidos.

## P2 / P3 que quedan (para que Grok los verifique o priorice)
- **P2 — `idx` mezcla direcciones** (`:262`): un SHORT existente puede ser sobrescrito por un LONG (y el gate no lo bloquea porque `o is None` es falso). Pre-existente (en HEAD); el fix C01 lo convierte en puerta trasera. Fix: `idx_long` excluyendo SHORT, o tratar `dir=='SHORT'` como “no existe LONG”.
- **P2 — `SHORT_VALIDADAS` no existe** (se eliminó en `4e98837b`); sin el `getattr`, `actualizar` revienta con `AttributeError`. Hoy no se emite ningún SHORT (rama muerta; 13 SHORT replay de XRP son históricos). Decisión: restaurarlo o eliminar el loop muerto.
- **P3** — solo THETA queda gateado hoy (W=bajista→short); BTC/HBAR/ETC/ARB/XRP W=rango→`any`; SHY sin 1w/1d→`any`. Si C01 incluye “rango→no operar”, este fix no lo hace; si la intención es “no congelar forward cuando W=rango”, conviene dejarlo escrito. Latente: SHY es LONG-only.
- **P3** — fallback `any` ante faltan 1w/1d/error falla abierto (emite aunque det=short): loguearlo en `j['errores']` o fallar cerrado.
- **P3** — `else: _a=None` (fail-closed) es inalcanzable hoy; loguear si `determinar()` agrega salidas.
- El fix no audits las 12 forward existentes (las deja; hoy están alineadas, pero si alguna contradijera la jerarquía seguiría en el cohort forward).

## Qué verificás (read-only)
1. Que el gate solo salta señales nuevas (`ts > desde_ts`) y solo cuando contradice `allowed_dir`, sin tocar el replay (`ts <= desde_ts`) ni las ops existentes.
2. El mapeo (long/short/corrección→W / no_operar→ any-n-W-rango o none-W-dir) sea correcto y consistente con `core/jerarquia.py`.
3. Edge: `corrección` con W=rango (imposible — early return); falta 1w/1d; excepción; `SHORT_VALIDADAS` no definido.
4. Integridad del replay: 507 ops → 507, 495 replay con 0 cambios de contenido, 12 forward iguales, idempotente.
5. Reportá cada issue con `archivo:línea` + evidencia + reproducción + severidad. Si todo está bien: `VERDICTOK`.

## Formato
- `VERDICTOK` + bullets (con `archivo:línea`), o por issue: `archivo:línea` · descripción · evidencia · reproducción · severidad (P0/P1/P2).
