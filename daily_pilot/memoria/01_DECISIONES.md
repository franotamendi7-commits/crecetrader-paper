# 01 · DECISIONES TOMADAS (no re-decidir)

## Modalidad de trabajo — 29/11/2026

- **Solar descartado** por el usuario: se cae, no entiende contexto, Nous falla.
  Los backtests los hacemos **nosotros** con el prompt
  `PROMPT_SOLAR_QUANTFURY_CONTINUACION.md`.
- Hermes = análisis y decisiones. Flint = auditoría de lectura.
- Francisco autoriza cada paso; no mover cartera sin su OK.

## ESTÁNDAR DE RESULTADOS (OBLIGATORIO, 30/11)

- Capital de referencia: **$100**. Riesgo fijo: **0.17%**.
- **20% es ejemplo, NO requisito.** Entra todo par con profit > 0 aunque sea 0.45%.
- Se diversifican muchos activos; se filtran después.
- **NUNCA entra profit negativo.**
- Toda entrega: capital $100 · riesgo 0.17% · profit% anual · DD% · veredicto.
- **Separacion de roles (30/11)**: BACKTESTING decide si el par es real (p/null/WF).
  RISK MANAGER decide cuanto y en que orden: **menor DD → mayor WR → mayor profit → E**.
  "Mejor WR, menos DD, mas inversion" = GCG7 lleva la ficha principal.
  Esta logica aplica a TODOS los pares (cripto, ETF, divisas, futuros), no solo futuros.
- GCG7 pullback = mejor performance hasta ahora (n534, WR49.8%, E+0.534, profit+20.28%, DD3.74%)
  Y mejor robustez: p<0.05 en 20/20 semillas. Es el titular.
- P1 de Flint (p no reproducible) resuelto: comparó dos pipelines distintos
  (backtest_quantfury 20sem vs backtest_etfs3 2sem). Con el correcto reproduce
  p=0.000 exacto; con 20 seeds: GCG7 20/20, HGH7 20/20, DXZ6pull 19/20,
  BRNG7 18/20, DXZ6bos 13/20 (debil), ESZ6rev 5/20 (ruido, NO usar).
- NO migrar a VPS: no es recomendacion tecnica, era opcion heredada del prompt
  de Flint. Requiere autorizacion expresa. Seguimos local.
  Prompt Risk Manager: `PROMPT_RISK_MANAGER_20261130.md`.
- Si DD × riesgo > 100% del capital → sacar el par automáticamente.
  `DXZ6 pullback` (DD 142%) sacado el 30/11 pendiente de auditoría de Flint.

## Reglas duras

- **PAPER_ONLY**: ninguna corrida abre/cierra operaciones reales.
- Gate de backtest: `n>=20`, `p<0.05`, `test.n>=20`, `test.E>0`.
  Si no → `DECAY_TEST`, nunca `VALIDAR`. `test.n=0` con `E=0.0` es default, no evidencia.
- Riesgo scale-in: **2%** (no 1%, no 5%). Máximo 2% por operación salvo BTC/ETH.
- Apalancamiento Quantfury: **20x**. Cambia margen, no riesgo.
- Yahoo/Binance = fuente de velas. TradingView = solo confluencia
  (API no oficial, 429 persistente, sin login).
- Repo público limpio `crecetrader-paper`; secretos en `~/.hermes/.env`, nunca en repo.

## Alta de SHY (29/11)

- Elegida como **único** VALIDAR de 44 pruebas ETF tanda 3.
- Doble verificación: 15/20 semillas con p<0.05, 3 WF splits positivos.
- Entró con `rango_shy` (`detectar_rango`), **no** con la reversion `caida/rebote`.
- Riesgo 2%, salida **full** para que el journal calce con el backtest.
- Condición: si el split 80/20 (`test.E=+0.145`) se deteriora en forward → salir.

## Decisiones de otros pares (no reintentar)

- mean-reversion BTC/ETH: descartada (ruido, WF negativo).
- short espejo scale-in: descartado.
- Filtro Jue+Vie+Sáb: descartado (null correction dio RUIDO).
- Reversión semanal ARB/XRP: reserva, multi-seed 5/8 y 4/8 → no incorporar.
- INJ pullback: reserva (degradación 98% en test).
- DOGE scalein: descartado (p=0.17).
- SLV: ya validado en BOS en tanda 2, no recorrer salvo pedido explícito.

## Cambio de modelo Hermes (resuelto)

- Rate limit Nous 429 → default `upstage/solar-mini4:free`, fallback
  `stepfun/step-3.7-flash:free`. Después el usuario pidió volver a hy4 en
  esta sesión. El modelo default para sesiones nuevas sigue siendo solar.
