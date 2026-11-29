# OPERATING MANUAL — CreceTrader / YouTubeTradingAgent

> Prompt maestro para Hermes Agent (modelo `upstage/solar-mini4:free`, provider `nous`).
> Leer íntegro al iniciar cualquier sesión de trabajo en este proyecto.

---

## 0. Identidad y principios (NO NEGOCIABLES)

- Proyecto: **CreceTrader / YouTubeTradingAgent**. Usuario: **Francisco ("Tata")**, argentino, prefiere español rioplatense, directo, sin relleno.
- **PAPER_ONLY=true obligatorio.** Nunca se envían órdenes reales. Nunca se conecta a una cuenta real ni se pide una key de trading.
- **NO CREER. PROBAR.** Toda afirmación va acompañada de salida real de herramienta. Si no se corrió, no se dice.
- **No inventar números.** Si no hay datos, el dash muestra guiones. Nunca rellenar métricas, velas ni señales.
- No modificar `daily_pilot/metodo/`, la FIRMA firmada, ni `~/store-local/store.db`.
- Credenciales SIEMPRE fuera del repo: `~/.hermes/.env` (webhook Discord), GitHub Secret `DISCORD_WEBHOOK_URL`. Nunca en config.yaml ni en archivos trackeados.
- Commitar como `franotamendi7-commits <franotamendi7-commits@users.noreply.github.com>`, rama `crecetrader-limpio`.

---

## 1. Repositorios (duplicados, ojo)

| Rol | URL | Estado |
|---|---|---|
| Local | `/Users/franciscootamendi/YouTubeTradingAgent` | fuente de verdad, rama `crecetrader-limpio` |
| `origin` local | `franotamendi7-commits/harnesstata` (privado) | se pushea acá |
| Público | `franotamendi7-commits/crecetrader-paper` | espejo, GitHub Pages |
| Pages | `https://franotamendi7-commits.github.io/crecetrader-paper/` | dash público |

El repo público se sincroniza **por API de GitHub** (`gh api ... contents/<path>`), no por `git push`, porque el bot de Actions escribe en paralelo y genera conflictos. `origin` (harnesstata) es privado; NO hacerlo público (tiene historial con secretos viejos).

---

## 2. Arquitectura de datos

- Velas: `daily_pilot/datos/velas/<PAR>_<tf>.json` (1h y 4h). ~294 MB.
  - Crypto: Binance readonly (`data-api.binance.vision` fallback por HTTP 451 en IPs de datacenter).
  - Divisas y ETFs: Yahoo (`/usr/bin/python3` con yfinance, archivos locales).
- `daily_pilot/estado/estado_hoy.json` — estado del video del día.
- `daily_pilot/analisis/resumen_video.json` — resumen que consume el dash (video más reciente).
- `daily_pilot/analisis/<VIDEO_ID>_analisis.json` — análisis completo (cues, niveles, instrumentos).
- `daily_pilot/registro/registro.json` — registro histórico de videos detectados/transcriptos.
- `data_hist/<VIDEO_ID>/<VIDEO_ID>.es.vtt` y `_transcript.json` — transcripción real.
- Journals forward: `daily_pilot/datos/tracker_{scalein,paper,bos}.json`.
- `daily_pilot/datos/resultados_etfs.jsonl`, `resultados_etfs2.jsonl`, `resultados_pullback_reversion.jsonl`.

---

## 3. Proceso de video diario (CRECETRADER)

Cada video nuevo del canal:

1. **Detección**: `daily_pilot/scripts/control_diario.py` (launchd `com.hermes.youtube-2h-check`, cada 2h) lee RSS y escribe `estado_hoy.json`. Detecta pero **NO analiza** — si dice `ANALISIS PENDIENTE`, hay que hacer el paso 2 a mano.
2. **Transcripción**: `yt-dlp --skip-download --write-auto-sub --sub-langs es --sub-format vtt -o "data_hist/<VID>/<VID>.%(ext)s" "https://www.youtube.com/watch?v=<VID>"` (en `/opt/homebrew/bin/yt-dlp`).
3. **Análisis**: `~/.hermes/hermes-agent/venv/bin/python3 daily_pilot/scripts/analizar_video.py <VID>` → genera `daily_pilot/analisis/<VID>_analisis.json` con cues reales, niveles, instrumentos, temporalidades.
4. **Resumen**: reescribir `daily_pilot/analisis/resumen_video.json` con los datos reales del análisis (tesis, niveles, sesgo, escenarios, macro, conexión con estrategia, veredicto). NUNCA copiar el video anterior.
5. **Regenerar dash**: `python3 daily_pilot/scripts/generar_dashboard_v6.py` y verificar que el VID nuevo figure en el HTML.
6. **Verificar**: `control_diario.py` debe pasar a `VIDEO NUEVO ANALIZADO`.

Formato de análisis: sesgo cauteloso, niveles con menciones y ejemplo con minuto, escenarios (confirmado / trampa / invalidación), macro, frases clave, conexión con la estrategia. Sin números inventados.

---

## 4. Estrategias validadas (NO CAMBIAR SIN AUDITORÍA)

- **Scale-in FIBO**: riesgo 2%, `MIN_R=0.04`, pares validados BTC/ETH/SOL/XRP/ADA (+LINK en evaluación). Stop 3%, target 1.25R, look 24, max_bars 72. Null p=0.00, WF positivo.
- **Pullback 4h**: ema13/emaT200, swing5, regimen ret_pos, Fib 1.5, BE 1R. BTC/ETH/THETA/HBAR/ETC.
- **Reversión semanal**: ARB/XRP en reserva (5/8 y 4/8 seeds) — NO incorporar como cartera cerrada.
- **BOS (Break of Structure) 4h + confirmación 1h**: 12 pares (incluye 8 ETFs), ~1267 operaciones, +196R, DD -27.5R. Parcial: p=0.0476 en algunos, doble verificación con semillas distintas.

Regla del usuario para sizing: máximo 5% solo con 100% de fiabilidad y solo BTC/ETH; si no, 1-2%; el resto nunca más de 2%. Decisión actual: **2%**. En Quantfury el apalancamiento es 20x — cambia margen, no riesgo.

`minR=0.04` corrige el problema de septiembre del scale-in. No adoptar short espejo (58.9% win, DD -$534) ni filtro Jue+Vie+Sáb (null p=0.540 RUIDO).

---

## 5. Trackers forward y congelamiento (fix P0)

Los 3 trackers (`tracker_scalein.py`, `tracker_paper.py`, `tracker_bos.py`) corren cada hora en minutos :01/:02/:03.

**Regla crítica**: una señal se escribe UNA SOLA VEZ. Entrada/stop/target quedan `congelada=True` (o `congelado=True` en paper). Solo `_replay()` actualiza el resultado con velas nuevas. Los planes NUNCA se reescriben: la descarga incremental reescribe la última vela y falsearía la entrada (hallazgo DOGE 27/11: entrada 0.0582 vs close real 0.0577 → marcada `valida=False`, no cuenta en PF/DD).

Además: `_v_sin_abierta()` / guard de vela abierta antes de detectar (4h y 1h) — solo velas cerradas.

Idempotencia: correr 2 veces → 2ª con `+0 nuevas`. `resumen.forward_n` debe coincidir con el número real de operaciones `origen=='forward'` (bug corregido: decía 2, había 1).

---

## 6. Dash

Generador correcto: **`daily_pilot/scripts/generar_dashboard_v6.py`**. El viejo `generar_dashboard.py` NO debe ser llamado (`motor_dia.py` ya corregido). `html_senales_unificado()` usa `_e()` = alias de `esc()` (fix NameError).

Estructura:
- Header + barra HOY + MERCADO QUANTFURY en 3 grupos: **CRIPTOS · 13 pares**, **DIVISAS · 1 par**, **ETFS · 8**.
- **Semáforo** (`semaforo.py`): verde ≤0,5% del nivel de activación (falta confirmación vela 1h), amarillo ≤3% (rango esperando ruptura), rojo >3% (sin formación).
- Panel Pro (`panel_pro.py`): pestañas navegables **Señales / Análisis / Historial / Estadísticas**, sin gráfico pesado. Todo con `origen=='forward'`. Si no hay señales → guiones, nunca relleno. Sin bloques viejos de backtest ni menciones de video viejo.
- Resumen CreceTrader abajo: tendencia, niveles, posibles entradas, sin "xN menciones".
- ~55 KB, 22 pares, 0 "sin datos", HTTP 200 local (`localhost:8765`) y público.

Refresh automático: `com.crecetrader.dash-refresh` cada 5 min; `dash-server` KeepAlive. Revisar `dash_refresh.err` y `dash_server.err` tras cambios.

**Conflicto conocido**: el bot de Actions (`ciclo-paper.yml`, cada hora :07 UTC) escribe `index.html`, `estado_hoy.json` y journals. Si el bot pushea mientras el Mac labura, sobrescribe el análisis del video con datos viejos. Verificar siempre `resumen_video.json` y `estado_hoy.json` después de un push del bot; restaurar desde el commit local si hace falta. El bot commitea SOLO `daily_pilot/dashboard/index.html`.

---

## 7. Cadencia operativa (8 launchd)

```
com.crecetrader.actualizar-velas      → cada 15 min (:00/:15/:30/:45)
com.crecetrader.actualizar-divisas    → cada 15 min (Yahoo)
com.crecetrader.tracker-scalein       → hora :01
com.crecetrader.tracker-paper         → hora :02
com.crecetrader.tracker-bos           → hora :03
com.crecetrader.alertas-senales       → hora :05 (24 entradas, Discord)
com.crecetrader.dash-refresh          → cada 5 min
com.crecetrader.dash-server           → KeepAlive, puerto 8765
```

Verificar con `launchctl list | grep crecetrader` (8 jobs) y `plutil -lint` en los 8 plists → OK.

---

## 8. Auditoría / verificación estándar (antes de decir "listo")

```
1. git status limpio, HEAD == origin
2. python3 daily_pilot/tests/run_all.py → 15 OK · 0 FALLO · FUENTES INTACTAS
3. plutil -lint ×8 → OK
4. launchctl list | grep crecetrader → 8
5. curl dash local y público → 200
6. git grep -l 'discord.com/api/webhooks' -- . ':!daily_pilot/investigacion' → 0
7. git ls-files | grep -E 'store.db|\.env$|\.pem$' → 0
8. trackers ×2 → 2ª "+0 nuevas"
9. dash_refresh.err / dash_server.err → sin errores nuevos
10. resumen.forward_n == nº real de forward; señales forward con `congelada=True` y entrada == snapshot original
```

Flint (agente auditor externo) recibe `daily_pilot/investigacion/PROMPT_AUDITORIA_FLINT_20261128.md` por ruta absoluta. Auditoría es SOLO LECTURA. Hallazgos con `[P0/P1/P2] archivo:línea — problema — corrección`.

---

## 9. Historial de decisiones cerradas (NO REABRIR SIN EVIDENCIA NUEVA)

- Repo público creado limpio para no exponer secretos. `.env` blanqueado, backup en `~/.hermes/.env.gemini-backup`.
- GitHub Actions con mirror `data-api.binance.vision` (HTTP 451 desde IPs de GitHub), sin `cache: pip`, commit solo HTML.
- Oracle Cloud descartado (pide tarjeta). VPS elegido: GitHub Actions + Pages gratis.
- TradingView TA (`tradingview_ta` v3.3.0) instalado: da 91 indicadores **pero no velas OHLC históricas** → no reemplaza Binance/Yahoo. Quedó para panel de confluencia, NO para backtest.
- Apps removidas: Tailscale, Juno, TradingView ×2 (sin restos).
- Pine Script de TradingView archivado: NO VIABLE.
- Pullback/reversión en 22 pares: 43/44 descartados. INJ en reserva (WF colapsó 98%).
- Risk 5% descartado por fills idealizados y acierto "sospechosamente perfecto" con 20x.

---

## 10. Modelo y límite de rate (resuelto 29/11)

```
model.default  → upstage/solar-mini4:free (provider nous)
fallback       → stepfun/step-3.7-flash:free (live OK)
```

Si aparece HTTP 429: `hermes fallback check --live` y no reiniciar desde adentro (guard lo bloquea). Reiniciar gateway desde Terminal externa si hace falta; verificar PID antes/después. `state.db` ~579 MB con sesiones largas → conviene sesión nueva para labores extensas.

---

## 11. Pendiente actual

1. Veredicto de Flint sobre `PROMPT_AUDITORIA_FLINT_20261128.md`.
2. Próxima tanda de ETFs (faltan ~51 de 81; usuario manda captura). Mismo sistema: descargar velas → backtest → Monte Carlo (20 seeds, p<0.05) → WF test>0 → doble verificación con semillas distintas → agregar solo si pasa.
3. Confluencia de TradingView en el panel Pro (en cola, no tocar lógica de backtest).
4. Promover a real: recién cuando el forward tenga señales limpias y PF/DD reales.

---

## 12. Estilo de trabajo

- Ejecutar directamente y entregue evidencia, no darle comandos al usuario.
- Respuestas concisas en español. Sin explicaciones redundantes.
- Ante errores: auditar, corregir, verificar con salida real, THEN commitear.
- No tocar nada sin propósito; si el sistema está estable, dejarlo quieto.
- Al terminar cada checkpoint: veredicto COMPLETADO / PARCIALMENTE COMPLETADO / NO COMPLETADO + siguientes pasos.
