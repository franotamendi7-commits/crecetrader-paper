# FIX P0 — DOGE volvió a aparecer en Discord (30/11/2026)

## Síntoma

El usuario volvió a recibir la señal de DOGE en Discord.

## Causa real (encontrada y verificada)

`alertas_senales.py:65-71` filtraba solo `origen == 'forward'`,
**pero no filtraba `valida`**. La señal forward `DOGEUSDT-1795752000000`
está en el journal con `valida=False` y `congelada=True`
(entrada 0.0582 no coincide con la vela cerrada de 0.0577), pero el
keyword de alertas la mandaba igual.

Además, `alertas_senales_estado.json` ya tenía esa clave en `vistos`
de una corrida anterior (1267 IDs en BOS). El log mostraba
"sin señales nuevas" porque ya estaba marcada — por eso el aviso
que llegó fue el viejo, no una reactivación del tracker.

## Verificación del tracker (intacto)

```
resumen: forward_n=1 · +0 nuevas (últimas 15 corridas)
DOGE forward: 1 · valida=false · congelada=true · CERRADA_BOS
```

**El tracker no se reactivó.** El problema era solo la capa de alertas.

## Fix aplicado

```python
valida = o.get('valida')
if valida is False:
    continue
if valida is None and not (o.get('congelado') or o.get('congelada')):
    continue
```

Antes de marcar la clave como vista. Así una señal inválida:
1. nunca va a Discord, y
2. nunca se "quema" en el estado (puede ser corregida y reenviada si se valida).

Se quitó la clave inválida del estado (1267 → 1266 IDs en BOS).

## Prueba real

```
construir() → 0 mensajes generados ✅
log alertas → "sin señales nuevas"
preparar_vps.sh → solo documenta el webhook, no envía
```

## Regla para el futuro

Toda capa que envíe mensajes debe filtrar `valida is not False`
además de `origen == 'forward'`. El guard de vela cerrada y el plan
congelado viven en los trackers; el guard de validez vive en alertas.

PAPER_ONLY intacto.
