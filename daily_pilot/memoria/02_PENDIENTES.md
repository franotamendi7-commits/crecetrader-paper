# 02 · PENDIENTES (priorizado)

Actualizado: 30/11/2026. Revisar con `read_file` al iniciar.

## P0 — Backtests de pares (resultado de Solar recuperado)

- **Novedades**: Solar dejó `8d0c0d40` con `backtest_quantfury.py` (222 líneas)
  y `resultados_quantfury.jsonl` (68 filas, 17 pares) antes de caer.
- Auditoría propia: 65 DESCARTAR · 2 DECAY_TEST · 1 MUESTRA_CORTA ·
  **0 VALIDAR** · 0 falsos (test.n=0) · gate aplicado correctamente.
- Conclusión: **ningún par nuevo pasó**. No agregar nada a cartera.
- Tarea restante: verificar con las capturas de Quantfury que Francisco pasó,
  y confirmar que no falte ningún par del listado.
- Francisco va a pasar **capturas de Quantfury**: leerlas, normalizar tickers,
  clasificar `YA_VALIDADO / PENDIENTE / SIN_VELAS / NUEVO`.
- 17 pares pendientes con velas 1h+4h:
  AAVE, APT, ATOM, BCH, LTC, MANA, NEO, ONDO, OP, POL, RUNE, SAND, SNX, STX, TON, UNI, SUSDT.
- BNBUSDT: solo 4h → `SIN_VELAS`, no descargar (rate-limit Yahoo).
- Salida: `resultados_quantfury.jsonl` + log + tabla + conteo de veredictos.

## Pages — VERIFICADO OK

- El checkpoint del 30/11 marcó 404 durante la publicación: **falso positivo transitorio**.
- Verificado después: run 46312327562 `success`, HTTP **200**, repo público
  `HEAD 934463f1`. No hay acción pendiente.

## P1 — Sync de timers

- El bot de GitHub Actions commitea `index.html` automáticamente (`AUTO dash`).
- Antes de `push`: `fetch` + `pull --rebase`; verificar que no sobrescribió
  `resumen_video.json`. Si hay conflicto: `-X ours` + restaurar archivo del video.

## P2 — VPS

- Auditoría VPS concluida: viable / Oracle $0/mes.
- No migrar sin autorización expresa de Francisco.

## Seguimiento

- SHY: monitorear forward contra split 80/20 (`test.E +0.1453`).
- Trackers: `forward_n` real es paper 0 / bos 1 (DOGE inválida) / scalein 0.
  Cualquier señal nueva debe tener plan congelado y vela cerrada.
