# AUDITORÍA FINAL — CreceTrader PAPER_ONLY · 29/11/2026

**Repo:** `/Users/franciscootamendi/YouTubeTradingAgent`
**Rama:** `crecetrader-limpio` · HEAD real: verificar con `git rev-parse --short HEAD` (el bot de GitHub Actions puede haber agregado commits automáticos).
**Repo público espejo:** `franotamendi7-commits/crecetrader-paper`
**Modelo:** `upstage/solar-mini4:free` (provider nous) · fallback `stepfun/step-3.7-flash:free`.
**Regla:** SOLO LECTURA. No modificar nada. Reportar hallazgos `[P0/P1/P2] archivo:línea — problema — corrección propuesta`.

---

## SCOPE — todo lo que cambió desde la última auditoría

1. **Fix tasa límite Hermes**: sin fallback → cadena configurada, default cambiado a solar, verificado con smoke-test y `fallback check --live`. Reporte: `FIX_RATE_LIMIT_HERMES.md`.
2. **Prompt operativo**: `PROMPT_SOLAR_OPERATIVO.md` — manual completo de trabajo (repos, datos, video, estrategias, trackers, dash, cadencia, auditoría).
3. **Auditoría ETFs tanda 3 de Solar**: `resultados_etfs3.jsonl` (44 resultados). Hallazgo P0: 13 de 21 "VALIDAR" tenían `test.n=0` → E=0.0 por defecto, falsos. Ver `AUDITORIA_ETFS3_SOLAR.md`.
4. **Fix gate**: `backtest_etfs3.py` — agregado `DECAY_TEST` cuando `test.n<20` o `test.E<=0`. Re-corido: 1 VALIDAR / 20 DECAY_TEST / 3 DESCARTAR / 20 MUESTRA_CORTA.
5. **Doble verificación SHY reversion**: 20 semillas nuevas (15/20 p<0.05) + WF 3 splits todos positivos. Ver `VERIFICACION_SHY.md`. Elegible para cartera pero NO agregado todavía.
6. **Híbrido Yahoo + TradingView**: `confluencia_tv.py` preparado (solo lectura, PAPER_ONLY). TradingView devuelve HTTP 429 persistente → 0/9 pares, sin datos inventados. Ver `HIBRIDO_YAHOO_TRADINGVIEW.md`.
7. **Trackers P0 anterior**: señales congeladas, guards de vela cerrada, idempotencia. Commits 1846547, d463190, 0326ed2, 521cefc.
8. **Video 28/11**: `DTdABF5Fggw` analizado (1375 cues), estado corregido, dash actualizado. Commit bcd80e8. Conflicto con el bot AUTO resuelto.
9. **8 launchd** activos, horarios según manual.

---

## CHEQUEOS OBLIGATORIOS (salida real)

1. `git status` limpio y HEAD == origin.
2. `python3 daily_pilot/tests/run_all.py` → 15 OK · 0 FALLO · FUENTES INTACTAS.
3. `plutil -lint` en los 8 plists → OK · `launchctl list | grep crecetrader` → 8 jobs.
4. Browser: dash local (`localhost:8765`) y público → HTTP 200, 22 pares, 3 grupos, 4 pestañas, 0 "sin datos", PAPER_ONLY.
5. `git grep -l 'discord.com/api/webhooks' -- . ':!daily_pilot/investigacion'` → 0; `git ls-files | grep -E 'store.db|\.env$|\.pem$'` → 0.
6. Trackers ×2 → 2ª con `+0 nuevas`; `resumen.forward_n` == nº real de forward; señales forward con `congelada=True`.
7. `resumen_video.json` → VID `DTdABF5Fggw` (no el viejo); `estado_hoy.json` coherente.
8. **NUEVO**: `resultados_etfs3.jsonl` → veredictos válidos = 1 (SHY reversion), sin "VALIDAR" con `test.n=0`.
9. **NUEVO**: `VERIFICACION_SHY.md` → 15/20 semillas p<0.05, 3 WF splits positivos. Confirmar con datos reales.
10. **NUEVO**: `confluencia_tv.json` → si tiene pares, verificar que sean datos reales de TradingView; si dice error/rate limit, verificar que NO haya valores inventados.
11. Revisar que `metodo/`, FIRMA, `store.db` y webhook no fueron tocados.

---

## ENTREGABLE

- Lista de hallazgos `[P0/P1/P2]`.
- Salida real de los 11 chequeos.
- Veredicto: ¿listo para agregar SHY reversion a cartera y seguir con más pares, o hay que arreglar algo antes?
- **NO modificar nada.** Auditoría de lectura.
