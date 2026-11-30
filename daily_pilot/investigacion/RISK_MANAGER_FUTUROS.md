# RISK MANAGER — FALLO DE ASIGNACIÓN (30/11/2026)

**Rol**: decidir CUÁNTO y en QUÉ ORDEN. El backtesting ya decidió QUIÉN entra.
**Capital**: $100 · **riesgo fijo 0.17%** ($0.17 por operación) · 20x Quantfury.

## Lógica aplicada (para TODOS los pares, no solo futuros)

```
position_size = riesgo_usd / distancia_stop     ← $0.17 / stop%
apalancamiento 20x cambia MARGEN, no RIESGO
score = profit_anual / DD        ← cuánto gana por unidad de riesgo asumido
desempate: mayor WR, luego mayor E
stop más chico → más unidades → más exposición con el MISMO riesgo
```

Solo BTC puede llevar 5% en un trade con 100% de fiabilidad. Acá todos van 0.17%.

## Números reales por par (sizing sobre la última vela)

```
par      est        ops   R_tp  stop%   WR     E      profit%  DD%    score  und     nocional  margen20x
GCG7     pullback   534   2.00  1.15   49.8%  +0.534  +20.28  3.74   5.42   0.0040  $14.77   $0.74
HGH7     pullback   470   2.00  1.70   46.4%  +0.432  +14.44  3.91   3.69   1.795   $10.03   $0.50
DXZ6     bos        655   0.93  0.55   63.4%  +0.115   +5.36  7.92   0.68   0.297   $30.93   $1.55
BRNG7    pullback   262   2.00  2.39   39.3%  +0.198   +3.69  4.25   0.87   0.078   $7.12    $0.36
FCEZ6    pullback   191   2.00  0.99   39.8%  +0.199   +2.70  7.31   0.37   0.002   $17.10   $0.86
ESZ6     reversion  119   3.27  0.25   32.8%  +0.240   +2.03  2.04   1.00   0.009   $66.99   $3.35
```

## Ranking y asignación (suma $100)

```
#  par       est        capital  por qué
1  GCG7      pullback   $35      score 5.42 (mejor), 20/20 seeds, DD 3.74% → TITULAR
2  HGH7      pullback   $20      score 3.69, 20/20 seeds; condicionado (split 60/40 +0.013)
3  ESZ6      reversion  $15      DD mínimo 2.04%, score 1.00; condicionado (5/20 seeds = ruido)
4  BRNG7     pullback   $12      score 0.87, DD 4.25%, 18/20 seeds
5  DXZ6      bos        $10      WR 63.4% pero E bajo, 13/20 seeds → ficha chica
6  FCEZ6     pullback   $ 8      score 0.37 (peor), DD 7.31% → ficha mínima
                       ─────
                       $100
```

## Decisiones de exclusión

- **DXZ6 pullback**: fuera (DD 142% con 2%; decisión del dueño).
- **Profit negativo**: ninguno en la cartera. Regla cumplida.
- **HGH7 y ESZ6**: entran con ficha reducida por las fragilidades que marcó Flint.
  ESZ6 además tiene 5/20 seeds — el Risk Manager le da DD mínimo pero capital acotado.
- **GCG7 se lleva la ficha mayor** porque es el mejor por score, por seeds y por DD.
  Coincide con la intuición del dueño.

## Verificación de la fórmula

Ejemplo GCG7: stop 1.15% sobre precio → distancia. `0.17 / (precio × 0.0115) = 0.0040 unidades`.
Notional $14.77. Margen con 20x = $0.74. El riesgo sigue siendo $0.17, sin importar el apalancamiento.

## Conclusión sobre "¿paso más futuros?"

**SÍ, pasá los futuros que quieras.** El framework ya está armado y es reproducible:
descarga → integridad → backtest con gate → doble verificación → null multi-seed →
Risk Manager con sizing por stop y asignación por score. Solo agrego los que den
profit > 0 y no fundan la cuenta.

PAPER_ONLY. Sin comisiones ni roll de futuros.
