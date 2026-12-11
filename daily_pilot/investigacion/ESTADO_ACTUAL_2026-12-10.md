# ESTADO ACTUAL — YouTubeTradingAgent / carry de funding
Fecha: 2026-12-10 (para continuidad tras actualización de Hermes).
Archivo LOCAL, NO commiteado, NO push. (Nada se commiteó ni se pusheó.)

## 1) Estrategia (lo que sí funciona)
- Carry de funding long/short (LS): compra 5 perps con funding MÁS BAJO (90d), short 5 con funding MÁS ALTO. Requiere shorts.
- Edge confirmado: carry puro neto > 0, 4/4 folds walk-forward, null P=0.000, positivo todos los años. Es RELATIVO (long low-funding / short high-funding) y la canasta cambia mensual.
- LONG-ONLY pierde funding (-0.27/mes) -> el edge EXIGE shorts.
- TOTAL (carry + precio): el precio domina y es bumpy; el edge robusto es el funding puro.
- SEALES DE ENTRADA (momentum 12-1, sweeps 12/6-1/3-1): SIN EDGE (11/11 pares, sweeps 0/12) -> descartados. NO implica que no haya pares tradeables: el carry usa pares perp liquidos y NO usa seales de entrada.

## 2) Capital minimo
- ~500 USDT (peor caso con BTC: minNotional 50). ~200 tipico sin BTC. ~5 teorico con ordenes micro.
- Capital = bruto (sin apalanc en el agente). Minimos Binance USD-M: 5 USDT normal, 20 (ETH/BCH/LINK/LTC/ETC), 50 (BTC).

## 3) Agente paper
- scripts/carry_agent.py — paper, rebalanceo mensual (LS k=5, senal funding 90d al cierre del mes previo, costos por turnover, acumula funding + precio, desglose long/short). Ejecucion simulada (sin dinero real). Sin apalanc (gross=1x).
- Correr: python scripts/carry_agent.py --start 2021-01 --end 2026-11 --capital 500
- Salida: datos/paper/monthly.csv (70 meses: 2021-02..2026-11).

## 4) Resultado paper (500 -> 535.83, +7.2% en ~6 anos)
- Suma: funding +157.28 | precio -111.10 | costos ~10.35 | neto +35.83.
- Por ano (NETO / FUNDING / LONG price / SHORT price):

  | Ano | Mercado | NETO | FUNDING | LONG | SHORT |
  |---|---|---|---|---|---|
  | 2021 | BULL (+60% BTC) | -132.30 | +18.06 | +615 | -764 |
  | 2022 | BEAR (-64%) | +29.25 | +31.01 | -183 | +182 |
  | 2023 | BULL (+156%) | +219.65 | +28.12 | +422 | -229 |
  | 2024 | BULL (+121%) | -62.71 | +31.17 | +216 | -308 |
  | 2025 | BEAR (-6%) | +167.76 | +22.62 | -132 | +279 |
  | 2026 | BEAR (-46%) | -185.82 | +26.31 | -209 | -1 |

- Funding por regimen: positivo TODOS los anos (+18 a +31); bull avg +25.78/ano, bear avg +26.65/ano -> el carry NO necesita bull; gana en ambos. El SHORT pierde en bull / gana en bear (precio). El neto depende de que lado domina. (2021 extremo: una moneda +293% en un mes.)

## 5) Plan de asignacion (acordado)
- 500 USDT en Earn (se queda en Earn, pasivo, sin riesgo de precio si stablecoin) + OTROS ~500 USDT para el funding en futuros (paper hasta autorizacion real).
- Ojo: Binance Earn != funding de futuros. Earn paga su rendimiento (pasivo); el funding de futuros requiere posiciones long/short y tiene riesgo de precio (no se puede aislar "solo funding" del perp).

## 6) Pendientes / siguientes
- Captura de pantalla del usuario NO llego (archivo inaccesible) -> pedir reenvio.
- Quantfury: no se conoce la plataforma ni que permite (¿futuros/perp? ¿pares?) -> preguntar para saber si los pares/short son posibles ahi.
- Tablero: HECHO — `daily_pilot/dashboard/tablero_carry.html` (autocontenido: KPIs, equidad SVG, anual con long/short, mensual 70 meses) + runner `scripts/run_carry.sh` (agent + render). Agente extendido para desglosar long/short por mes, VERIFICADO idéntico: final 535.83, funding +157.28, precio −111.10, costos 10.35, neto +35.83; LONG +729.11 / SHORT −840.22. Pendiente: live/Earn (requiere cuenta real + autorización).
- Ejecucion real: requiere cuenta/API keys reales + cuenta que permita short + autorizacion EXPLICITA del usuario. Hoy PAPER_ONLY=true.
- Commit/push: NO se hizo (nada commiteado/pusheado). Si se quiere, requiere autorizacion expresa.

## 7) Restricciones / estilo
- PAPER_ONLY=true obligatorio. No ejecutar trades reales. No commitear/pushear ni modificar dashboard/Hermes/OpenCode sin autorizacion expresa.
- "NO CREER. PROBAR." Todo neto de costs + OOS (max-null). Si falta dato, decirlo - no inventar.
- Espanol rioplatense, directo, conciso, sin jerga. Prefiere soluciones existentes. Delegar implementacion a OpenCode. Max ~60 min por agente.
- Ruta: /Users/franciscotamendi/YouTubeTradingAgent/daily_pilot/ (repo git, sin push). E1 canonico = ~/store-local/store.db.
