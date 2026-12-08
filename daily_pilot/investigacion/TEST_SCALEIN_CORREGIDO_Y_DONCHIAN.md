# Test corregido + nueva estrategia (read-only, trae resultados)

Fecha: 2026-12-07. Objetivo: hacer reales los backtests y probar una estrategia nueva, sin pisar los datos originales.

---

## 1 · Scale-in corregido → sin edge (0/30)

Se corrigió el look-ahead de `test_robusto.py` (filtro por `R_entrada`, no por `R` realizado) en
`scripts/test_scalein_corregido.py`, escribiendo a `resultados_scalein_corregido.jsonl` (el original queda intacto).

**Resultado: los 30 pares cripto → DESCARTAR.** Sin excepción.

Evidencia clave (BTC): con el filtro correcto n pasa de 103 → **123**, win cae de 96% → **79.7% con 25 perdedoras**, y el retorno real `$966` **no supera** el null (`null_max $1351`) → `p=0.19`.

Conclusión: el "100% win / 0 DD" de los 7 pares scale-in era 100% artefacto del filtro por resultado.

---

## 2 · Nueva estrategia: Donchian breakout (trend-following) → RUIDO

`scripts/test_donchian.py`: entrada al romper máximo/mínimo de 55 velas (4h), stop 2×ATR(14),
salida por canal de 20 velas (trailing). Único edge que NO estaba cubierto (deja correr ganadores, sin target fijo).

Contra el **null de sign-permutación** (el que usa todo el repo) daba 8 "VALIDAR"
(ADA +89R, BCH +67R, ETH +111R, NEAR +32R, RUNE +63R, SOL +77R, STX +21R, XRP +131R), todos p=0.048.

**Pero** contra el **null circular** (desplaza todo el OHLC, preserva la estructura de tendencia —
el null honesto para momentum) **los 8 colapsan a RUIDO**:

| Par | real_R | p (null circular) | veredicto |
|---|---|---|---|
| XRP | 130.97 | 0.143 | RUIDO |
| RUNE | 63.88 | 0.191 | RUIDO |
| BCH | 67.24 | 0.333 | RUIDO |
| SOL | 77.51 | 0.429 | RUIDO |
| STX | 21.32 | 0.429 | RUIDO |
| ADA | 89.44 | 0.524 | RUIDO |
| ETH | 111.57 | 0.571 | RUIDO |
| NEAR | 32.54 | 0.810 | RUIDO |

El mejor (XRP, p=0.14) ni se acerca a p<0.05. El "edge" de momentum es la tendencia base de las
cripto en 4h, no una ventaja del algoritmo.

---

## 3 · Hallazgo metodológico [P0 de método]

**El null de sign-permutación es inapropiado para estrategias de momentum/breakout/trend.**
Permutar signos de los retornos **destruye las tendencias**, que es exactamente lo que explota un
trend-follower. Por eso TODO pisa p=0.048 (el piso 1/21) de forma espuria: el null es demasiado
fácil de batir.

Esto afecta a:
- `test_bos.py` (BOS es breakout → momentum)
- `test_robusto.py` (scale-in, además con look-ahead)
- el propio `test_donchian.py` nuevo

Es válido SOLO para mean-reversion (pullback/reversion), donde permutar signos sí conserva la
distribución que la estrategia quiere explotar.

**Consecuencia:** la "validación" de INJ/DOGE/DOT (BOS) que pasó el null de signos está en duda
y hay que re-checkearla con null circular (corriendo en `test_bos_stricto.py`).

---

## 4 · BOS contra null circular → también RUIDO

`scripts/test_bos_stricto.py` re-checkea los 3 "VALIDAR" del BOS (INJ/DOGE/DOT) con el null circular:

| Par | real_R | p (null circular) | veredicto |
|---|---|---|---|
| INJ long | 24.75 | 0.810 | RUIDO |
| DOGE long | 19.50 | 0.381 | RUIDO |
| DOT long | 9.25 | 0.810 | RUIDO |

Ninguno sobrevive. El "edge" BOS era la tendencia base de la muestra, no algo reproducible.

---

## Veredicto final

Bajo un null apropiado para la estrategia (circular, preserva tendencia), **ninguno de los edges
cripto validados es real**:

- Scale-in (7 pares): artefacto de look-ahead.
- BOS (3 pares): pasaba el null de signos, que es inválido para breakout → RUIDO.
- Donchian (nuevo, 8 candidatos): RUIDO.

**El null de sign-permutación del repo da confianza falsa para toda estrategia de momentum.**
Hay que decidir si el estándar pasa a null circular (o por-estrategia) y re-baselinar todo.

## Estado

- Scale-in: **muerto** (look-ahead, reproducible).
- Donchian (nueva): **sin edge** contra null honesto.
- BOS: **RUIDO** contra null circular.
- Deliverables: `test_scalein_corregido.py`, `test_donchian.py`, `test_donchian_stricto.py`,
  `test_bos_stricto.py`; resultados en `resultados_scalein_corregido.jsonl` y `resultados_donchian.jsonl`.
  No se tocó ningún dato/script original del pipeline (solo se agregaron scripts `test_*` nuevos).

- Pendiente decisión de Francisco: ¿adopto null circular como estándar y re-baselino
  `cartera_mixta.json` + los 5 JSONL?
