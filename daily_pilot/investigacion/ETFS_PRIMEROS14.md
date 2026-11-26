# ETFS — primeros 14 de Quantfury testeados

2026-11-26 · PAPER_ONLY · Yahoo Finance (1h 730 días → 4h resample).
Mismo sistema: 4 estrategias × 20 seeds, null por permutación de signos,
walk-forward temporal 70/30, filtro n≥20 por muestra corta, doble verificación
con semillas distintas (+31337).

## tickers de la captura

ARGT ARKK BOIL BOTZ BOVA11 COPX DIA DRAM ECH EEM ETHE EWA EWG EWH
Los 14 existieron en Yahoo. DRAM solo tiene 1.155 velas 1h (ETF nuevo).

## Resultado: 56 pruebas

```
4 VALIDAN · 24 DESCARTAN · 28 MUESTRA_CORTA
```

Los 4 validados son **BOS 4h+1h** y aguantan doble verificación con null negativo:

| Par | n | win | real | DD | null 1º / 2º | p 1º / 2º | WF test |
|---|---:|---:|---:|---:|---|---|---|
| BOVA11 | 47 | 44,7% | +6,0R | −7,0R | −4,0 / −5,04 | 0,048 / 0,048 | +1,0R |
| COPX | 51 | 51,0% | +8,75R | −12,5R | −1,93 / −2,04 | 0,048 / 0,048 | +7,5R |
| DIA | 70 | 45,7% | +8,5R | −4,5R | −6,3 / −4,98 | 0,048 / 0,048 | +3,5R |
| ECH | 47 | 57,4% | +16,0R | −4,75R | −4,74 / −4,93 | 0,048 / 0,048 | +6,75R |

El resto: pullback/reversion/scale-in daban p≥0,19 o test negativo. Muchos ETFs
tienen estructuras too suaves para BOS o directamente n<20.

## Integración

- 4 ETFs agregados a BOS → cartera BOS a 8 pares, 1.072 operaciones, +111,75R.
- Dash: tercer bloque **ETFS · 4** junto a CRIPTOS (13) y DIVISAS (1).
- Datos en `datos/velas/{BOVA11,COPX,DIA,ECH}_{1h,4h}.json`.

## Honestidad

2 años de 1h vs 6-9 años de cripto: panorama, no comparable. Solo se incorporó
lo que gana y el null pierde en ambas corridas. Faltan 67 ETFs por mandar.
