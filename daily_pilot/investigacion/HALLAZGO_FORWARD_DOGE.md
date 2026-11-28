# HALLAZGO: señal forward DOGE inválida

Señal forward DOGEUSDT 2026-11-27 04:00 (BOS long):
- entrada guardada: 0.0582 | stop 0.0522 | target 0.0671 | R=0.0
- vela real en ese timestamp: close 0.0577 (no 0.0582)
- siguiente vela: high 0.05894 -> habia tocado target? no (0.0671)
- resultado_R=0.0 porque simular() no alcanzo a cerrar en max_bars

Causa probable: la señal se detecto con un snapshot de velas que luego
fue reescrito por la descarga incremental (la ultima vela se actualiza
hasta cerrar). El journal guardo la entrada de ese snapshot.

Decision: marcar como NO VALIDA para el historial forward. No se cuenta
en PF/DD reales. Queda documentada como hallazgo para el auditor.
