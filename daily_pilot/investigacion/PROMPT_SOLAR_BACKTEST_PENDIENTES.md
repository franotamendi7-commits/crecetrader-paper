# PROMPT TÉCNICO PARA SOLAR — Backtests de pares pendientes

**Quién sos:** ejecutor de backtests. **Quién decide:** Hermes (Francisco). **Quién audita:** Flint.
**Repo:** `/Users/franciscootamendi/YouTubeTradingAgent` · rama `crecetrader-limpio`.
**Regla de oro:** PAPER_ONLY. No abrir ni cerrar operaciones reales. Nunca.

---

## 1. Identidad y estado actual (no descubrir de nuevo)

- Estrategias validadas y en cartera: 22 pares en `daily_pilot/datos/universo_profit.json`.
- Tanda 3 de ETFs: 11 pares, 44 resultados en `daily_pilot/datos/resultados_etfs3.jsonl`.
- **Bug que ya corregí**: el veredicto `VALIDAR` antes aceptaba `test.n=0` con `E=0.0` por defecto → 13 falsos. El gate nuevo está en `backtest_etfs3.py:200-209`:

```python
if n < 20:                          MUESTRA_CORTA
elif p_eff > 0.05:                  DESCARTAR
elif test.n < 20 or test.E <= 0:    DECAY_TEST
else:                               VALIDAR
```

**NO modificar este gate.** Usarlo tal cual. Si el gate produce `DECAY_TEST`, es un resultado válido, no un error.

---

## 2. Alcance — qué correr

### Bloque A — SLV (pendiente del listado original)
- Velas ya descargadas: `daily_pilot/datos/velas/SLV_1h.json` y `SLV_4h.json`.
- Tanda 2 solo dio `MUESTRA_CORTA` en scalein; no fue evaluado con el gate nuevo.
- Correr las 4 estrategias (`bos`, `pullback`, `reversion`, `scalein`) en 4h y 1h.
- Salida: `daily_pilot/datos/resultados_slv.jsonl`.

### Bloque B — 18 pares crypto con velas 1h+4h sin estrategia validada
`AAVEUSDT, APTUSDT, ATOMUSDT, BCHUSDT, BNBUSDT, LTCUSDT, MANAUSDT, NEOUSDT, ONDOUSDT, OPUSDT, POLUSDT, RUNEUSDT, SANDUSDT, SNXUSDT, STXUSDT, TONUSDT, UNIUSDT, SUSDT`

- Usar las velas locales existentes (`daily_pilot/datos/velas/<PAR>_1h.json` y `_4h.json`).
- Correr las 4 estrategias con el mismo gate.
- Salida: `daily_pilot/datos/resultados_crypto_pendientes.jsonl`.

**Si algún par no tiene velas 1h o 4h: no descargar masivamente** (Yahoo rate-limit). Reportarlo como `SIN_VELAS` y seguir con el resto.

---

## 3. Cómo ejecutar

```bash
cd /Users/franciscootamendi/YouTubeTradingAgent
/usr/bin/python3 <script> > daily_pilot/datos/<log>.log 2>&1
```

- Usar **siempre `/usr/bin/python3`** (tiene yfinance, pandas y demás). Limpiar `PYTHONPATH` si hay contaminación de venv 3.14.
- Reusar la función `evaluar()` de `backtest_etfs3.py` — no reimplementar el null ni el WF.
- 20 semillas para el null, WF 70/30, `p<0.05`, `test.n>=20`, `test.E>0`.
- Correr en background si tarda más de 5 min; no matar a mitad.

---

## 4. Formato de salida (OBLIGATORIO)

Una fila JSON por `(par, estrategia, timeframe)` con:

```json
{"par":"SLV","estrategia":"bos","tf":"4h","n":89,"win":57.3,
 "real":0.013,"dd":-14.4,"p":0.0,"test":{"n":13,"E":0.4,"DD":-5.0},
 "seeds":20,"veredicto":"VALIDAR"}
```

Reglas:
- Si no hay señales: `n=0`, `veredicto="MUESTRA_CORTA"`, **nunca** `VALIDAR`.
- `test.E=0.0` con `test.n=0` es valor por defecto → **nunca** `VALIDAR` (es el bug que ya corregimos).
- No inventar ni rellenar números. Si un cálculo falla, `veredicto="ERROR"` y el motivo.

---

## 5. NO TOCAR

```
daily_pilot/metodo/          (playbook firmado)
FIRMA / firma                (documento firmado)
~/store-local/store.db       (store vivo)
daily_pilot/datos/tracker_*.json  (journals forward)
daily_pilot/dashboard/index.html  (lo regeneran los timers)
.cenv / webhook / secretos   (nunca en el repo)
.gitignore                   (tal cual)
```

Tampoco modificar: `backtest_etfs3.py` (gate), `generar_dashboard_v6.py`, `confluencia_tv.py`, `VERIFICACION_SHY.md`, `HIBRIDO_YAHOO_TRADINGVIEW.md`, `PROMPT_AUDITORIA_FINAL_20261129.md`.

**No agregar pares a cartera ni a trackers.** Eso lo decide Hermes después de ver tus resultados y la auditoría de Flint.

---

## 6. Entregable

1. Los 2 archivos `.jsonl` con todos los resultados.
2. Log de ejecución con `EXIT=0`.
3. Tabla resumen: `par | tf | estrategia | n | real | test.n | test.E | p | veredicto`.
4. Conteo de veredictos (`VALIDAR / DECAY_TEST / DESCARTAR / MUESTRA_CORTA / ERROR`).
5. Lista explícita de pares `SIN_VELAS` o con error.
6. `git status` limpio + commit + push a `crecetrader-limpio` con mensaje `BACKTEST SLV + crypto pendientes (gate DECAY_TEST)`.

---

## 7. Verificación final antes de reportar

```bash
python3 daily_pilot/tests/run_all.py     # → 15 OK · 0 FALLO · FUENTES INTACTAS
git status --porcelain                    # → 0
git grep -l 'discord.com/api/webhooks' -- . ':!daily_pilot/investigacion'   # → 0
```

Si suite no da 15/15: **parar y reportar**, no seguir.

---

**Recordatorio final:** tu trabajo es medir, no decidir. Si un par da `real=+3.0` pero `test.n=8`, es `DECAY_TEST`, no `VALIDAR`. Si dudás, reportalo y seguimos.
