# FIX P0 — señales forward congeladas

28/11/2026 · PAPER_ONLY.

## Problema

Primera señal forward (DOGE 27/11 04:00): entrada guardada 0,0582 pero el
close real de la vela era 0,0577, resultado_R=0. Causa: los trackers
`idx[key].update()` **reescribían** señales ya guardadas cada hora, usando
un snapshot de velas que cambia con la descarga incremental (la última vela
se reescribe hasta cerrar).

## Fix aplicado

Los 3 trackers ahora escriben el plan de la señal **una sola vez**:
- `tracker_bos.py` — entrada/stop/target/resultado se calculan al crear; las
  señales existentes NO se tocan. Campo `congelada: True`.
- `tracker_scalein.py` — ídem. Campo `congelada: True`.
- `tracker_paper.py` — entrada/stop/target/sizing se escriben solo si no está
  `congelado`; `_replay()` sigue actualizando el resultado con velas nuevas
  (necesario para operaciones abiertas).

Los guards de vela abierta (`_v_sin_abierta`, `if v[-1]['ts']+tf > ahora`)
ya existían en los 3 y se mantienen.

## Verificación

- Prueba controlada: señal forward inyectada con entrada 1,1111 → 2 corridas
  del tracker → entrada sigue 1,1111 en ambas → **SIN REESCRITURA: True** ✅.
- Señal DOGE inválida marcada `valida: False` + motivo; no cuenta en PF/DD.
- Idempotencia: 3 trackers → `+0 nuevas` en la 2ª corrida ✅.
- Suite: 15 OK · 0 FALLO.

## Consecuencia

A partir de ahora, cada señal que llegue a Discord y al panel Pro tendrá el
precio que tenía cuando se detectó, aunque las velas se actualicen después.
El histórico forward es fiable para calcular PF/DD reales.
