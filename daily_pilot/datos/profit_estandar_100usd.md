# ESTÁNDAR DE RESULTADOS — $100 / 20% anual

Capital de referencia: **$100**. Objetivo: **+20% anual (+$20/año)**.
Autorizar solo si profit positivo. Mostrar DD siempre.

## Fórmula

```
profit% anual = E_R × (trades / 2.39 años) × riesgo% × 100
DD%           = |DD_R| × riesgo% × 100
```

## REGLA DE EXCLUSIÓN

Si `DD% > 100%` con el riesgo propuesto → **SACAR EL PAR**.
Ningún par que pueda fundar la cuenta entra a cartera.

## Aplicación a futuros (12 VALIDAR, 30/11)

```
par       estrat     profit%@1%  DD%@1%  riesgo para DD<=20%  profit@ese riesgo  estado
GCG7      pullback     +119.3%    22.0%        0.17%              +20.0%         KEEP
HGH7      pullback      +85.0%    23.0%        0.24%              +20.0%         KEEP
ESZ6      reversion     +11.9%    12.0%        1.67%              +19.9%         KEEP
BRNG7     pullback      +21.7%    25.0%        0.80%              +17.4%         KEEP
HOF7      bos            +2.6%    37.2%        0.54%               +1.4%         KEEP (debil)
DXZ6      bos           +31.5%    46.6%        0.43%              +13.5%         DEBIL
DXZ6      pullback      +69.8%    71.0%        0.28%              +19.7%         SACADO (DD 142% @2%)
FCEZ6     pullback      +15.9%    43.0%        0.47%               +7.4%         DEBIL
GCG7      bos           +58.5%    51.4%        0.34%              +20.0%         DEBIL (multi-split)
BRNG7     bos            -0.3%    41.1%          —                  —            DESCARTAR (profit<0)
CLF7      bos            -0.7%    29.7%          —                  —            DESCARTAR (profit<0)
FDAXZ6    pullback       -7.5%    54.0%          —                  —            DESCARTAR (profit<0)
```

Nota: profit% y DD% de la tabla son con riesgo 1% sobre $100.
La columna "riesgo para DD<=20%" es el riesgo máximo admisible para no fundar la cuenta.

PAPER_ONLY. Sin comisiones, slippage ni rolls de futuros.
