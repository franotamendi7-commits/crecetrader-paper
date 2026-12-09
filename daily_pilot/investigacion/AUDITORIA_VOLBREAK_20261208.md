# Auditoría `volbreak_atr` — RESULTADO FINAL: NO HAY EDGE (BTCUSDT)

Fecha: 2026-12-08. Código: `scripts/audit_volbreak.py`, `scripts/_run_audit_null.py`.
Todos los números son de corridas reales (B sims de permutación de bloques).

## Veredicto
**No hay edge en BTCUSDT.** El candidato `volbreak_atr` NO supera la corrección honesta
por búsqueda múltiple (null del máximo / White Reality Check). No se monta en PAPER.

## 1. Null del máximo estadístico (la prueba decisiva)
Universo = 35 detectores v2 × 3 frames (4h/6h/12h) × geometrías.

| universo | configs | B | mejor E real | cfg | null-max mediana | null-max p95 | P(max_null ≥ real) | veredicto |
|---|---|---|---|---|---|---|---|---|
| **2/4 limpio** | 105 | 80 | **+60.5** | reg_mom50>0.08 4h | **+127.5** | +268.2 | **0.89** | NO EDGE |
| **todas las geoms** | 315 | 40 | **+567.6** | macro_mom20>0.03 4h 3/9 | **+805.2** | +1159.2 | **0.85** | NO EDGE |

Lectura: el mejor E real queda **por debajo de la MEDIANA** de lo que produce la
permutación de bloques tomando el máximo de las mismas configs. Es decir, buscar en este
espacio da E de esa magnitud **por azar**. p=0.85–0.89 (muy por encima de 0.05).

Nota crítica: el mejor E real **NO es el volbreak** — es reg_mom (2/4) / macro_mom (3/9).
El +93 del volbreak que había reportado ni siquiera es lo más alto del universo.

## 2. Por qué el null individual (p=0.001) engañaba
La permutación de bloques **preserva la estructura local** (tendencias por bloque, clustering
de volatilidad). Esa estructura es justamente la que genera el E de las estrategias de
tendencia/breakout. Por eso real y permutado dan E altos → el test individual no distingue
señal de estructura. El null del máximo (best-of-N) sí lo hace.

## 3. La geometría ancha es una trampa
Con target 3:1 (3%/9%) y horizonte 30 velas, la varianza del E explota: real +567, pero el
null-max llega a +1598. El "target más ancho = más E" del barrido era artefacto de la
asimetría drift/volatilidad de BTC, no skill de señal. A 2:1 (2/4) el mejor real baja a +60.5.

## 4. Otras auditorías (correctas pero insuficientes solas)
- **Concentración:** top-5 = 15% del E; E sin top-5 = +78.9R → no es outlier puro. ✅
- **Independencia:** 120 vs 55 (Jaccard 0.66); 6h vs 4h (85% solapado) → **NO eran 3
  confirmaciones**, era 1 señal en variantes correlacionadas. ❌
- **WF OOS anidado (sin fuga):** spec elegida en train, congelada, test held-out →
  4/4 folds positivos, pooled +80.6R. ✅ Pero esto NO salva el best-of-N: un WF en los
  mismos datos no corrige haber elegido la regla entre 300+.

## Conclusión
BTCUSDT: **sin edge tras búsqueda exhaustiva (v1 248 + v2 245 + geometría) y corrección
honesta (null del máximo).** Coincide con la auditoría previa del usuario. Se pasa al
siguiente par por regla (XRP ya cerrado sin edge → DOGE).

Lección de método (a registrar en la skill):
> El null block-bootstrap que re-detecta NO valida estrategias de tendencia/breakout en BTC
> porque preserva la estructura local que genera su E. Para "el mejor de N" hay que usar el
> **null del máximo estadístico** (White Reality Check) sobre el universo buscado. Si el
> mejor E real no supera la mediana del null-max, no hay edge.
