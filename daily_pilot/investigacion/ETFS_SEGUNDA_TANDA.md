# ETFS — segunda tanda (15 de la captura del 26/11)

Yahoo Finance, 1h 730 días → 4h. Mismo sistema: 4 estrategias × 20 seeds,
null por permutación de signos, WF 70/30, n≥20, doble verificación.

## Tickers

EWJ EWP EWQ EWT EWU EWW EWY EWZ EZA FBTC FXI GBTC GDX GLD SLV

**FBTC descartado**: Yahoo no devuelve velas 1h para ETFs de 2024 dentro de la
ventana de 730 días (0 velas). Sin datos = sin test.

## Resultado: 60 pruebas

```
7 VALIDAN · 24 DESCARTAN · 29 MUESTRA_CORTA
```

## Doble verificación (semillas +31337)

| Par | Estrategia | 1º p/null | 2º p/null | Decisión |
|---|---|---|---|---|
| EWT | BOS | 0,048 / −4,41 | **0,1905** / −1,09 | ❌ descartado |
| EWY | BOS | 0,048 / −1,31 | 0,048 / −2,01 | ✅ agregado |
| GDX | BOS | 0,048 / +0,99 | 0,048 / −0,51 | ✅ agregado |
| GLD | BOS | 0,048 / −2,36 | 0,048 / −1,58 | ✅ agregado |
| SLV | BOS | 0,048 / −1,09 | 0,048 / −0,40 | ✅ agregado |
| FXI | pullback | 0,048 / +10,0 | 0,048 / +8,49 | ⚠️ reserva (null positivo) |
| GLD | pullback | 0,048 / +42,8 | 0,048 / +35,5 | ⚠️ reserva (null positivo) |

## Integración

4 ETFs agregados a BOS → cartera BOS a **12 pares**, 1.266 operaciones,
52,6% win, +196,00R. Dash: **ETFS · 8**, sin "sin datos", 22 tarjetas con
precio y semáforo.

Los reservados (FXI/GLD pullback) tienen ventaja marginal: el null gana casi
lo mismo. No se incorporan hasta nueva verificación.
