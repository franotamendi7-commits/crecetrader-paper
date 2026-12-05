# PROMPT PARA SOLAR — Backtests con capturas de Quantfury (continuación)

**Rol:** ejecutor de backtests. **Decide:** Hermes. **Audita:** Flint.
**Repo:** `/Users/franciscootamendi/YouTubeTradingAgent` · rama `crecetrader-limpio`.
**REGLA DE ORO:** PAPER_ONLY. Nunca abrir ni cerrar operaciones reales.

---

## 1. Cómo trabajar con las capturas de Quantfury que te pase Francisco

Te va a pasar **capturas de pantalla de Quantfury**. Hacé esto, en este orden:

1. **Leé la imagen** con tus capacidades de visión. No inventes lo que no se ve.
2. **Extraé los instrumentos visibles** (tickers y/o nombres: "Bitcoin", "Solana", "SLV", etc.).
3. **Normalizá a tickers del repo**:
   - Crypto → `XXXXUSDT` (Bitcoin → BTCUSDT, Solana → SOLUSDT, etc.)
   - ETF/acción → nombre直接 (SLV, GLD, QQQ, etc.)
   - Divisas → `EURUSD`, `USDBRL`, etc.
4. **Cruzá cada instrumento con el estado real del repo**. Para cada uno clasificá:

```
YA_VALIDADO  → está en cartera_mixta.json (NO volver a correr, saltearlo)
PENDIENTE    → está en la lista de abajo y tiene velas → correr
SIN_VELAS    → no tiene velas 1h o 4h → reportar, NO descargar masivamente
NUEVO        → no estaba en la lista → agregar al jsonl con nota "nuevo de captura"
```

5. **Si un nombre no es legible o es ambiguo**: decí cuál dudás y esperá. **No adivines.**

Mostrá siempre un resumen antes de correr:
```
Captura leída: N instrumentos
YA_VALIDADO: ... | PENDIENTE: ... | SIN_VELAS: ... | NUEVO: ...
```

---

## 2. Estado real del repo (verificado 29/11 — no descubrir de nuevo)

**23 pares YA validados** en `daily_pilot/datos/cartera_mixta.json`. No los recorras:
```
CRIPTOS: THETA, HBAR, ETC, ARB (pullback) · BTC, XRP, LINK, AVAX, FIL, NEAR (scalein)
         INJ, DOGE, DOT (bos) · SHY (rango_shy)
DIVISAS: USDBRL (bos)
ETFS: BOVA11, COPX, DIA, ECH, EWY, GDX, GLD, SLV (bos) · SHY (rango)
```

**PENDIENTES con velas 1h+4h (17):**
```
AAVEUSDT APTUSDT ATOMUSDT BCHUSDT LTCUSDT MANAUSDT NEOUSDT ONDOUSDT
OPUSDT POLUSDT RUNEUSDT SANDUSDT SNXUSDT STXUSDT TONUSDT UNIUSDT SUSDT
```

**SIN velas 1h (solo 4h):** `BNBUSDT` → reportar, no descargar.

**SLV**: ya está validado en BOS (tanda 2). Si aparece en la captura, clasificalo
`YA_VALIDADO`. Solo correrlo de nuevo si Francisco lo pide explícitamente.

---

## 3. Gate estricto (NO modificar)

Ya corregimos un bug: antes `VALIDAR` aceptaba `test.n=0` con `E=0.0` por defecto → 13 falsos. El gate está en `backtest_etfs3.py:200-209`:

```python
if n < 20:                          MUESTRA_CORTA
elif p_eff > 0.05:                  DESCARTAR
elif test.n < 20 or test.E <= 0:    DECAY_TEST
else:                               VALIDAR
```

**No lo toques.** Si da `DECAY_TEST`, es resultado válido, no error.

---

## 4. Cómo ejecutar

```bash
cd /Users/franciscootamendi/YouTubeTradingAgent
/usr/bin/python3 <script> > daily_pilot/datos/<log>.log 2>&1
```

- **Siempre `/usr/bin/python3`**. Limpiá `PYTHONPATH`/`VIRTUAL_ENV` si hay venv 3.14.
- Reutilizá `evaluar()` de `backtest_etfs3.py`. No reimplementes null ni WF.
- 20 semillas, WF 70/30, `p<0.05`, `test.n>=20`, `test.E>0`.
- Si tarda >5 min, background. No matar a mitad.
- **No descargues velas masivamente** (Yahoo rate-limit). Falta una → `SIN_VELAS`.

---

## 5. Salida (OBLIGATORIO)

Una fila JSON por `(par, estrategia, tf)`:

```json
{"par":"BTCUSDT","estrategia":"bos","tf":"4h","n":89,"win":57.3,
 "real":0.013,"dd":-14.4,"p":0.0,"test":{"n":13,"E":0.4,"DD":-5.0},
 "seeds":20,"veredicto":"VALIDAR","origen":"captura"}
```

- Sin señales → `n=0`, `MUESTRA_CORTA`. **Nunca** `VALIDAR`.
- `test.E=0.0` con `test.n=0` → **nunca** `VALIDAR` (es el bug corregido).
- Cálculo que falla → `veredicto="ERROR"` + motivo.
- **No inventes ni rellenes números.**

Archivos: `daily_pilot/datos/resultados_quantfury.jsonl` (+ el log).

---

## 6. NO TOCAR

```
daily_pilot/metodo/            (playbook firmado)
FIRMA / FIRMA_C01_C12.md
~/store-local/store.db
daily_pilot/datos/tracker_*.json  (journals forward)
daily_pilot/dashboard/index.html  (lo regeneran los timers)
.env / webhook / secretos
```

Tampoco: `backtest_etfs3.py` (gate), `generar_dashboard_v6.py`,
`estrategias_validadas.py`, `tracker_paper.py`, `confluencia_tv.py`,
ni los `.md` de `investigacion/`.

**No agregues pares a cartera ni a trackers.** Eso lo decide Hermes con tu informe.

---

## 7. Entregable

1. Resumen de la captura (instrumentos leídos + clasificación).
2. `resultados_quantfury.jsonl` + log `EXIT=0`.
3. Tabla: `par | tf | estrategia | n | real | test.n | test.E | p | veredicto | origen`.
4. Conteo de veredictos.
5. Lista de `SIN_VELAS`, `ERROR` y nombres dudosos de la captura.
6. `git status` limpio + commit + push:
   `BACKTEST Quantfury: captura + pendientes (gate DECAY_TEST)`.

## 8. Verificación final

```bash
python3 daily_pilot/tests/run_all.py      # → 15 OK · 0 FALLO · FUENTES INTACTAS
git status --porcelain                     # → 0
git grep -l 'discord.com/api/webhooks' -- . ':!daily_pilot/investigacion'   # → 0
```

Si el suite no da 15/15: **pará y reportá**, no sigas.

---

**Recordatorio:** tu trabajo es medir, no decidir. `real=+3.0` con `test.n=8` es
`DECAY_TEST`, no `VALIDAR`. Si dudás, reportá y seguimos.
