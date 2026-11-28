# AUDITORÍA GENERAL — CreceTrader PAPER_ONLY · 28/11/2026

**Repo:** `/Users/franciscootamendi/YouTubeTradingAgent`
**Rama:** `crecetrader-limpio` ·Auditar sobre HEAD actual (verificar con `git rev-parse --short HEAD`; el bot de GitHub Actions puede haber agregado commits automáticos).
**Repo público espejo:** `franotamendi7-commits/crecetrader-paper`
**Regla:** SOLO LECTURA. No modificar nada. Reportar hallazgos con `[P0/P1/P2] archivo:línea — problema — corrección propuesta`.

---

## SCOPE DE LA AUDITORÍA (todo lo que cambió desde la última)

### 1. Dash Pro (panel de señales estilo referencia, SIN gráfico)
- `daily_pilot/scripts/panel_pro.py` — nuevo módulo: sidebar activos, detalle de señal, plan de operación, validación/confluencia, multi-temporalidad, justificación, historial, estadísticas. Pestañas navegables con JS onclick. Todo con `origen == 'forward'`; si no hay señales, guiones (nunca relleno).
- `daily_pilot/scripts/generar_dashboard_v6.py` — integra panel_pro, mercado separado en 3 grupos (CRIPTOS/DIVISAS/ETFS), semáforo de cercanía a señal, `_e()` alias de `esc`, precio de divisas/ETF desde velas Yahoo locales.
- `daily_pilot/scripts/semaforo.py` — nuevo: mide distancia real del precio al nivel de activación de cada estrategia. verde ≤0,5% / amarillo ≤3% / rojo >3%.
- **BUG YA CORREGIDO**: `motor_dia.py` llamaba al generador viejo (`generar_dashboard.py`) y pisaba el HTML con 7 KB. Ahora llama a v6. `html_senales_unificado()` usaba `_e()` inexistente → NameError en dash-refresh cada 5 min. Verificar que ambos fixes sigan vigentes.
- **Verificar**: HTTP 200 local (`localhost:8765`) y público, ~54 KB, 22 pares, 3 grupos, 4 pestañas navegables con clic real, 0 "sin datos".

### 2. Divisas (12 pares Quantfury)
- `daily_pilot/scripts/divisas_yahoo.py` — descarga 12 divisas de Yahoo (`/usr/bin/python3`, tiene yfinance).
- `daily_pilot/scripts/actualizar_divisas.py` — incremental, launchd cada 15 min.
- `daily_pilot/investigacion/DIVISAS_12PARES.md` — 48 pruebas, solo USDBRL/BOS agregado (doble verificación, null negativo). USDMXN/USDNOK en reserva, AUDUSD descartado.

### 3. ETFs (29 testeados en dos tandas)
- `daily_pilot/investigacion/ETFS_PRIMEROS14.md` — 56 pruebas, 4 BOS agregados (BOVA11 COPX DIA ECH). FBTC sin datos.
- `daily_pilot/investigacion/ETFS_SEGUNDA_TANDA.md` — 60 pruebas, 4 BOS agregados (EWY GDX GLD SLV). EWT cayó en doble verificación. FXI/GLD pullback en reserva.
- `daily_pilot/datos/resultados_etfs.jsonl` y `resultados_etfs2.jsonl`.
- Cartera BOS quedó en **12 pares**, 1.266 operaciones, +196 R.

### 4. VPS / GitHub Actions / Pages (gratis, sin tarjeta)
- `.github/workflows/ciclo-paper.yml` — job horario `:07`: velas → 3 trackers → Discord → dash → suite → commit **solo HTML**.
- `.github/workflows/publicar-pages.yml` — publica `gh-pages` por push directo (sin artifact).
- `daily_pilot/scripts/actualizar_velas.py` y `descargar_velas.py` — fallback a `data-api.binance.vision` por HTTP 451 en IPs de datacenter.
- `daily_pilot/scripts/preparar_vps.sh` — paquete systemd.
- `AUDITORIA_VPS_20261126.md` — Oracle descartado (tarjeta), GitHub elegido.
- Webhook Discord como **GitHub Secret** `DISCORD_WEBHOOK_URL`. NUNCA en el repo.
- **Verificar**: `git grep discord.com/api/webhooks -- . ':!investigacion'` → 0; `.env` blanqueado; `store.db`, `metodo/`, FIRMA fuera del repo.

### 5. TradingView TA (instalado, NO integrado al backtest)
- `daily_pilot/investigacion/TRADINGVIEW_TA.md` — v3.3.0 instalado, probado BTC 1h/4h/1d. Devuelve 91 indicadores + recomendación, **NO velas OHLC históricas** → no reemplaza Binance/Yahoo. Quedó en cola para panel de confluencia.

### 6. HALLAZGO CRÍTICO — primera señal forward inválida
- `daily_pilot/investigacion/HALLAZGO_FORWARD_DOGE.md` — señal DOGE 27/11 04:00: entrada guardada 0,0582 vs close real 0,0577, `resultado_R=0`, CERRADA_BOS. Causa probable: se registró con la vela aún abierta y luego se reescribió.
- **Verificar**: `tracker_bos.py` / los 3 trackers — ¿se está guardando la señal antes del cierre de la vela? ¿Cómo se evita? ¿El guard de `tracker_scalein.py` (`if v1[-1]['ts']+3600*1000 > ahora: v1=v1[:-1]`) está en los otros 2 trackers?
- Esto es **P0**: sin arreglo, las próximas señales forward y los avisos a Discord serán dudosos.

### 7. LaunchAgents (8 activos)
`com.crecetrader.{actualizar-velas, actualizar-divisas, tracker-scalein, tracker-paper, tracker-bos, alertas-senales, dash-refresh, dash-server}`.
Verificar `plutil -lint` en los 8, horarios (:00/:15/:30/:45 velas, :01/:02/:03 trackers, :05 alertas, 300s dash-refresh, KeepAlive en dash-server), y `launchctl list | grep crecetrader`.

---

## CHEQUEOS OBLIGATORIOS (con salida real)

1. `git status` limpio y HEAD == origin.
2. `python3 daily_pilot/tests/run_all.py` → 15 OK · 0 FALLO · FUENTES INTACTAS.
3. `plutil -lint` en los 8 plists → OK.
4. Browser: dash local y público → HTTP 200, 22 pares, 3 grupos, 4 pestañas clickeables, 0 "sin datos", PAPER_ONLY.
5. `git grep -l 'discord.com/api/webhooks' -- . ':!daily_pilot/investigacion'` → 0.
6. `git ls-files | grep -E 'store.db|\.env$|\.pem$'` → verificar que no haya secretos.
7. Los 4 trackers corridos 2 veces → 2ª con `+0 nuevas` (idempotencia).
8. Revisar `dash_refresh.err` y `dash_server.err` → sin errores nuevos.
9. Confirmar que los números del panel Pro salen de `tracker_*.json` con `origen=='forward'`, no de backtest/replay.
10. Revisar el flujo de registro de señales forward en los 3 trackers y opinar sobre el hallazgo DOGE.

---

## ENTREGABLE

- Lista de hallazgos `[P0/P1/P2]`.
- Salida real de los 10 chequeos.
- Veredicto: ¿listo para seguir con más pares o hay que arreglar algo antes?
- **NO modificar nada.** Auditoría de lectura.
