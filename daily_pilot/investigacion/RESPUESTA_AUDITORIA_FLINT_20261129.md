# RESPUESTA A AUDITORÍA FLINT — 29/11/2026

Auditoría evaluada con datos reales (regla: NO CREER. PROBAR).

## Hallazgos confirmados

### [P0] `.env` trackeado — CONFIRMADO → CORREGIDO
```
git ls-files → .env                      (antes)
git rm --cached .env → NO trackeado      (ahora)
.gitignore:23 → .env                     (ya estaba)
archivo local intacto (16 B)
```
Matización importante: el valor en HEAD y en el repo público es
`GEMINI_API_KEY=***`. Ya fue blanqueado en el commit `a435ac4`
antes de publicar. **No hubo fuga de secreto real.** El riesgo era
que el archivo pudiera volver a cargarse con un valor vivo.
No se hizo history rewrite: innecesario, el historial ya está blanqueado.

### [P1] Árbol sucio — CONFIRMADO → sync commiteado
Dashboard, `tracker_paper.json`, `tracker_bos.json` y `estado_hoy.json`
son regeneraciones de timers. No son cambios de código.

### [P1] DOGE sin `congelada=True` — CONFIRMADO → CORREGIDO
Se marcó retroactivamente la única operación `valida=False`
(`DOGEUSDT-1795752000000`) con `congelada=True` y motivo ampliado.
No se tocó ninguna otra operación (1266 backtests quedaron igual).

## Hallazgos refutados / matizados

### [P2] `resumen_video.json` no localizable — REFUTADO
Existe y es legible:
```
daily_pilot/analisis/resumen_video.json (2917 B)
video: DTdABF5Fggw
```
Flint buscó en otra ruta. `estado_hoy.json` también coincide
(`VID DTdABF5Fggw`, 1375 cues, sha256 OK).

### [P2] 4 pestañas no confirmado — PARCIALMENTE CONFIRMADO
El HTML (54732 B) contiene `Señales`, `Análisis`, `Historial`,
`Estadísticas`, pero no usa el atributo `data-tab` que Flint buscó.
Son pestañas reales con otra implementación de markup. No es un defecto.

### [P2] CHK1 — ver P1.

## Lo que Flint acertó y重要的是

Los chequeos 2, 3, 8, 9, 10 y 11 salieron OK y coinciden con
mis verificaciones independientes:
- `run_all.py` → 15 OK · 0 FALLO · FUENTES INTACTAS
- 8 plists + 8 jobs
- ETFs tanda 3 → 1 VALIDAR / 20 DECAY_TEST / 3 DESCARTAR / 20 MUESTRA_CORTA
- SHY → 15/20 semillas, 3 WF positivos
- TradingView → 9 pares con error de rate limit, sin datos inventados
- `metodo/`, FIRMA, `store.db`, webhook intactos

## Veredicto

Auditoría **aprobada con correcciones aplicadas**.
El bloqueador que marcó Flint (.env) ya no existe.

Pendiente para la próxima ronda:
- Confirmar que el espejo público `crecetrader-paper` refleje el
  `.env` fuera del índice en su próxima sync.
- Decidir el ingreso de SHY a cartera (Hermes + Francisco).

PAPER_ONLY intacto.
