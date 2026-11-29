# DOBLE VERIFICACIÓN — SHY reversion (29/11/2026)

## Resultado: ✅ PASA

```
 señales reales       : n=194 · E=+1.2343R
 NULL (20 semillas nuevas, 1000-1019, block bootstrap 24):
   p_min   = 0.000
   p_medio = 0.250
   p<0.05  = 15/20 semillas
 WF multi-split:
   60/40 → train +2.0977 | test.n=94 · test.E=+0.5465
   70/30 → train +1.5628 | test.n=72 · test.E=+0.8383
   80/20 → train +1.5087 | test.n=38 · test.E=+0.1453
```

Los 3 splits tienen test positivo. El único punto débil es el split 80/20, donde el test cae a +0.145 (pero sigue >0).

## Comparación con el estándar del proyecto

El null original usaba solo 2 semillas (7, 31337). Acá se usaron 20 semillas distintas y 15/20 rechazan H0 → robusto, no artefacto de semilla.

El gate corregido (`test.n >= 20` y `test.E > 0`) lo había dejado como único VALIDAR de las 44 pruebas de la tanda 3. Esta verificación independiente lo confirma.

## Decisión

SHY reversion es **elegible para cartera**, con两条 condiciones:
1. Entrar con el riesgo estándar (2% sería el máximo para un ETF, nunca más).
2. Monitorear el forward: si el primer split 80/20 se deteriora en datos nuevos, salir.

No se agrega automáticamente al tracker: falta el visto bueno de Flint sobre la auditoría general que está pendiente.

## Veredicto

COMPLETADO. PAPER_ONLY intacto.
