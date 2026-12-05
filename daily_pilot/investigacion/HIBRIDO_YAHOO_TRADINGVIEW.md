# HÍBRIDO Yahoo + TradingView — estado 29/11/2026

## Qué se auditó

Backtest ETFs tanda 3 de Solar (`resultados_etfs3.jsonl`, 44 resultados).
**Hallazgo P0**: 13 de 21 "VALIDAR" tenían `test.n=0` → E=0.0 por defecto, no resultado real.

## Fix aplicado al gate (`backtest_etfs3.py`)

```python
if n < 20:                          MUESTRA_CORTA
elif p_eff > 0.05:                  DESCARTAR
elif test.n < 20 or test.E <= 0:    DECAY_TEST   ← NUEVO
else:                               VALIDAR
```

Re-corrió con el gate corregido:

```
ANTES: 21 VALIDAR / 3 DESCARTAR / 20 MUESTRA_CORTA
DESPUÉS: 1 VALIDAR / 20 DECAY_TEST / 3 DESCARTAR / 20 MUESTRA_CORTA
```

El único que pasa: **SHY reversion** (real +1.234, test.n=72, test.E=+0.838). Coincide con la auditoría manual. SPY reversion queda fuera (test.n=8 < 20). Los 6 pullbacks con test negativo → DECAY_TEST, tal como sospechaba el usuario.

Detalle: `daily_pilot/investigacion/AUDITORIA_ETFS3_SOLAR.md`.

## Híbrido TradingView

**Yahoo sigue siendo la fuente de velas** para backtest (Binance para crypto). TradingView solo para confluencia en vivo.

Se creó `daily_pilot/scripts/confluencia_tv.py`:
- Usa `/usr/bin/python3` (tiene `tradingview_ta` v3.3.0).
- Limpia `PYTHONPATH`/`VIRTUAL_ENV` heredados (contaminaban con un venv 3.14).
- 1 consulta por par (1h), reintento + pausa de 15 s para respetar rate limit.
- Escribe `daily_pilot/datos/confluencia_tv.json` con RECOMENDACIÓN / RSI / EMA10 / EMA200 / close.
- **Nunca abre ni cierra operaciones** (PAPER_ONLY).

### Bloqueo real

TradingView devuelve **HTTP 429 persistente** aun con 15 s entre consultas:

```
confluencia: 0/9 pares
prueba directa → 429
```

API no oficial, sin login → cuota muy baja. El panel de confluencia queda **preparado pero sin datos** hasta que:
- se use login de TradingView (requiere cuenta del usuario), o
- se baje la frecuencia a 1 consulta por hora con backoff mayor.

No se inventan valores para el panel: si no hay datos, muestra error.

## Veredicto

- Backtest de Solar: **corregido** (gate estricto).
- Híbrido: **infraestructura lista, fuente bloqueada por 429**. Yahoo/Binance siguen intactos; suite 15/15.

## Prioridad sugerida (4 temas del usuario)

1. **Gate de cutoff** ✅ HECHO (DECAY_TEST).
2. **Doble verificación de SHY reversion** (semillas distintas + 1h si se puede) — pendiente.
3. **SLV**: ya tiene veredicto previo de la tanda 2 (`SLV bos` VALIDAR), no hace falta roster.
4. **Confluencia TradingView**: preparada, bloqueada por 429 — requiere decisión del usuario.
