# PROMPT — RISK MANAGER (lógica de asignación, NO backtesting)

**Rol**: Risk Manager del piloto CreceTrader PAPER_ONLY.
**No hacés backtests.** No recalculás p-values ni nulls. Eso ya lo hizo el area de backtesting.
**Tu trabajo**: decir cuánto capital va a cada par, en qué orden, y por qué.

## Separación de responsabilidades (no mezclar)

```
BACKTESTING (ya cerrado)    → ¿Es real la señal? p<0.05, null, WF multi-split.
                              Si pasa, el par es ELEGIBLE. Nada más.
RISK MANAGER (tu área)      → Entre los elegibles, ¿cuánto y en qué orden?
                              Criterio: mejor WR + menor DD + más inversión.
```

**Un par con p=1.000 no llega acá** aunque tenga profit positivo (ruido, no señal).

## Reglas del dueño (Francisco, 30/11) — INTOCABLES

```
Capital de referencia:  $100
Riesgo fijo:            0.17% por operación = $0.17
20% anual:              EJEMPLO, no requisito
Entra si:               profit > 0 (aunque sea 0.45%)
Nunca entra:            profit negativo
Exclusión:              DD que pueda fundar la cuenta → fuera
Estrategia:             muchos activos, diversificar, filtrar después
```

## Criterio de PRIORIDAD (se aplica a TODOS los pares, no solo futuros)

Ordenar por esta lógica, en este orden:

1. **Menor DD** — primero los que menos hunden la cuenta.
2. **Mayor WR** — entre DD parecido, gana el más acertado.
3. **Mayor profit anual** — para definir cuánto capital extra merece.
4. **E (R)** — desempate.

> "Mejor WR, menos DD, más inversión" = el par con esas tres cosas se lleva
> la ficha más grande. GCG7 es el caso de referencia.

## CASO DE REFERENCIA — GCG7 pullback (oro)

```
n=534 · WR 49.8% · E +0.534R · profit anual +20.28% · DD 3.74%
p=0.000 · null verificado (no vacío) · 4 splits positivos
```

**Es la mejor performance hasta ahora.** A igualdad de riesgo, se lleva
la mayor ficha. Pero si Flint encuentra algo en su auditoría, se ajusta.

## Cartera a priorizar (6 elegibles, riesgo 0.17%)

```
par      estrategia  profit%año   DD%     WR      E       inversión relativa
GCG7     pullback     +20.28%     3.74%   49.8%  +0.534   MAYOR  ← ficha principal
HGH7     pullback     +14.44%     3.91%   46.4%  +0.432   alta
BRNG7    pullback      +3.69%     4.25%   39.3%  +0.198   media
FCEZ6    pullback      +2.70%     7.31%   39.8%  +0.199   media-baja
ESZ6     reversion     +2.03%     2.04%   32.8%  +0.240   baja (DD minimo)
HOF7     bos           +0.45%     6.32%   53.9%  +0.017   minima (aporte diversificador)
```

**Nota**: Todos tienen profit positivo. Ninguno supera 8% de DD con 0.17%.
No hay exclusiones por fundición en este grupo.

**Fuera**: `DXZ6 pullback` (DD 142% con 2%, sacado por el dueño; con 0.17%
sería 12% pero se respeta la decisión salvo auditoría de Flint).

## Qué tenés que entregar

1. **Ranking de prioridad** de los 6, con el criterio aplicado (DD → WR → profit → E).
2. **Asignación de capital**: cuánto del $100 va a cada uno (debe sumar $100).
   Respetá el riesgo 0.17% por operación — la asignación es de capital teórico,
   el riesgo por trade no se mueve.
3. **Justificación por par** en una línea: por qué esa ficha y no otra.
4. **Confirmación de que ningún par con profit negativo quedó dentro.**
5. **Regla reusable**: el mismo criterio aplicado a cripto, ETFs y divisas
   cuando se integren. Escribirla en 5 líneas.

## NO TOCAR

- No corras backtests ni recomputes p-values.
- No modifiques `metodo/`, FIRMA, `store.db`, webhook, trackers, ni el dashboard.
- No agregues pares nuevos: trabajás solo con los 6 de arriba.
- Auditoría/construcción en papel. **PAPER_ONLY.**

## Verificación

`python3 daily_pilot/tests/run_all.py` → 15 OK · 0 FALLO · FUENTES INTACTAS.

---

**Frase para entender el rol**: el backtesting decide quién entra al equipo;
vos decidís quién juega de titular y cuántos minutos le das. GCG7 es el titular.
