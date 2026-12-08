# ESTADO DE SESIÓN — YouTubeTradingAgent (ruta `crecetrader-limpio`)

**Fecha:** 2026-12-06 (tarde) · **Branch:** `crecetrader-limpio` · **Ahead:** 12 · **Push:** NUNCA hecho (solo local)
**Por qué existe este archivo:** continuar después de reiniciar a Solar en esta misma conversación.
**Regla oro:** PAPER_ONLY. No commitear derivados (velas/trackers/index.html) sin OK. No push sin GO. Si algo no cierra, pará y reportá.

---

## 1. Estado del repo (verificado ahora)

- Ruta: `/Users/franciscootamendi/YouTubeTradingAgent`
- Rama: `crecetrader-limpio`, `origin/crecetrader-limpio` → **ahead 12**, sin push.
- Suite: `python3 daily_pilot/tests/run_all.py` → **16 OK · 0 FALLO · FUENTES INTACTAS** (válido después de todo).
- `registro.json`: **válido**, 120 videos, 51,370 B (se recuperó del `}` suelto).
- Remotes: `origin` → harnesstata.git (público) + push extra a crecetrader-paper.git; `origin-nuevo` → crecetrader-paper.git.
- Entornos: Python sistema 3.14.9, venv 3.11.16, CI 3.11. **sin pyyaml** en sistema.

### Commits esta sesión (los 12 ahead)
| Commit | Qué hace |
|---|---|
| `ec2e141b` | **fix(scalein)**: corrige `entrada==stop` (297 ops) → `round(...,8)` + fallback a `legs_detail[0][1]`. El último. |
| `c57ab6fa` | `chore(gitignore)`: velas históricas + `dashboard/index.html` ignorados (declarativo, aún sin des-trackear). |
| `e22cbc55` | `fix(ci)`: reordena el ciclo — **tests primero (fail-fast)** → velas → trackers → alertas → dash → commit. |
| `e9fef9d2` | `test(c01)`: caso M (CORRECCION + SHORT_VALIDADAS → LONG+SHORT) + serie CORRECCION. Suite 15/15. |
| `b769ccc5` | `test(run_all)`: valida JSON de 7 archivos (roto en excepción). |
| `506a4034` | `fix(scripts)`: escritura **atómica** (tmp + `Path.replace`) en 8 writers (registro×4, trackers×3, resumen_video). |
| `ef1cb242` | `fix(registro)`: recupera `registro.json` del `}` suelto (corte en char 51328, 120 videos intactos). |
| `2247a3e3` | C01 dashboard: muestra `tipo_operacion` + badge CORRECCIÓN 1.5% (v6 + panel_pro). |
| `41e8d984` | C01 test: corrección → LONG con 1.5% y stop propio. |
| `b595df6a` | C01 gate: corrección = tipo de operación propio (opción D). |
| `52448ba6` | feat(video): estado diario del pipeline (datos + dashboard). |
| `4e8a81bc` | C01 gate: corrección NO se emite (opción C). |

Antes de esto (5): `6afcc484`, `aa870fc3`, `abdc036b`, etc.

---

## 2. Fix de scale-in — HECHO (código commiteado, datos regen NO commiteado)

**Bug (2 causas, doble):**
1. `tracker_scalein.py:112` tenía `round(o.get('entry', o['stop']), 2)` → si el detector no traía `entry`, guardaba `entrada = stop`.
2. `round(..., 2)` colapsaba precios sub-cent (HBAR ~$0.03): `0.03337` y `0.0317481` ambos → `0.03`.

**Fix (commit `ec2e141b`):**
- `entrada/stop/target` → `round(..., 8)`.
- fallback → `o.get('entry') or o['legs_detail'][0][1]` (nunca `stop`).

**Datos regenerados** (journal completo recalculado desde cero, NO parcheado — 296/297 filas malas no tenían `legs_detail` para recuperar):
- Antes: 359 ops, 297 con `entrada==stop`, P&L replay **$4,974.89**, win 79.9%.
- Después: **285 ops, 0 malas**, P&L replay **$2,028.02**, win 74.4%.
- El $4,974 era **57% fantasma**: ADA+ETH+SOL aportaban +$2,859 (73 ops todas `entrada==stop`), y esos 3 pares **ya no están** en `PARES_VALIDADOS` (hoy 7: BTC/XRP/HBAR/LINK/AVAX/FIL/NEAR).
- Ejemplo corregido: `HBARUSDT-1587790800000` entrada 0.03337 / stop 0.0317481 / target 0.0343675, R 0.0825, +$73.27.

**⚠️ Working tree:** `daily_pilot/datos/tracker_scalein.json` = **versión 285-op (regen), SIN commitear**. HEAD sigue con el 359-op. Suite valida los 16/0.
- Copias durables en `~/backups-limpieza-20261206/`:
  - `tracker_scalein_OLD_359ops_backup.json` (el viejo bueno-359 con bugs)
  - `tracker_scalein_REGEN_285ops.json` (md5 5366fefd…, **idéntico** al working tree)
- Backup original de `/tmp` era `/tmp/tracker_scalein.live.backup..json` (doble punto) → ya copiado a `~/backups-limpieza-20261206/`.

**¿Commitear el tracker_scalein.json (285 ops)?** Es corrupción de datos, no derivado "de ejecución". Pero la regla dice "trackers sin OK". → **tu decisión** (recomendado commitear).

---

## 3. Purga del repo — HECHO en clon local /tmp (NO toca el remoto ni el working repo)

Instalé `git-filter-repo` y corrí la reescritura en un **clon espejo** en `/tmp` (el repo real queda intacto, sin push). Tamaños (`size-pack`):

| Paso | size-pack |
|---|---|
| Original | **595.96 MiB** |
| Purga 1: `*.db*`, `.venv`, `.env`, `*.wav/mp4/mov`, caches, `data_hist`, logs/err/pyc | **307.96 MiB** |
| Purga 2 (extra): `daily_pilot/datos/velas` + `**/resultados_busqueda_*.json` + `**/backtest_mc_*.json` | **109.54 MiB** |

**Verificado en el clon:** `store.db`, `.env`, `.venv`, wav/mp4 → **0 ocurrencias** en todo el historial. 555 commits + 8 ramas intactas.

**Clones reescritos listos (en /tmp):**
- `/tmp/ct-mirror.git` → purga 1 (308 MiB)
- `/tmp/ct2.git` → purga 2 sin velas/backtests (109 MiB)
- ⚠️ **/tmp es efímero**: si reinicia, se pierden. El repo real NO está reescrito (solo está limpio en estos clones). Reproducible con los comandos abajo.

**Comandos reproducibles** (para rehacer si /tmp se borra):
```bash
cd /tmp && rm -rf ct-mirror.git
git clone --mirror --no-local -q /Users/franciscootamendi/YouTubeTradingAgent ct-mirror.git
cd ct-mirror.git && export PATH="$HOME/Library/Python/3.9/bin:$PATH"
git filter-repo --force --invert-paths \
  --path-glob '*.db*' --path '.venv' --path-glob '**/__pycache__/**' --path-glob '*.pyc' \
  --path-glob '*.log' --path-glob '*.wav' --path-glob '*.mp4' --path-glob '*.mov' \
  --path-glob '*.bak-*' --path-glob '*_cache.json' --path-glob '*.err' \
  --path 'data_hist' --path '.env'
# segunda pasada (sin velas/backtests):
git clone --no-local -q ct-mirror.git ct2.git && cd ct2.git
git filter-repo --force --invert-paths \
  --path 'daily_pilot/datos/velas' \
  --path-glob '**/resultados_busqueda_*.json' \
  --path-glob '**/backtest_mc_*.json'
```

**El meollo / DECISIÓN TUYA (fork con números concretos):**
- **`git filter-repo` + force-push**: conserva 555 commits + 8 ramas → queda en **~110 MB** (no baja de ahí: `universities/`, `voice-ai-offline`, `video-diario`, `H-25-dashboard` arrastran historia propia + 555 commits). No llega a "<50 MB" solo con esto.
- **Repo nuevo** (1 commit limpio solo del código actual): **~5-15 MB**, sí baja a <50 MB, pero **pierde todo el historial** y hay que crear repo nuevo en GitHub + repoint remotes/CI.
- **Para bajar de 110 MB hay que sacar las velas de Git** (~290 MB del pack) → eso rompe el checkout del CI/trackers salvo que las velas vengan de **Git LFS / repo de datos / re-fetch de Binance**. Dependencia real, hay que resolverla antes.

**Para ejecutar el remoto (AÚ NO HECHO, requiere tu GO):** force-push de `ct2.git` (o creación de repo nuevo) + re-clone del bot. Hay que coordinar: 2 remotes, 8 ramas, el bot que hace merges.

---

## 4. Working tree — derivados modificados (NO commitear sin OK)

Están modificados y **sin commitear** (la pipeline los regenera). Si querés guardarlos, commiteá explícito; si no, se quedan como está:
`daily_pilot/dashboard/index.html`, `datos/dash_refresh.err`, `datos/tracker_{bos,paper,scalein}.json`, `datos/velas/*` (74 velas 1h + 4h + caches), `datos/estado/estado_hoy.json`, `registro/registro.json`.
- `daily_pilot/investigacion/AUDITORIA_FINAL_DIA_20261206.md` — **untracked**, el veredicto completo de la auditoría (4298 tokens del usuario resumido + el mío).

---

## 5. Siguiente paso — Dashboard (P1#6): "Hoy" en una sola fuente con frescura

**Problema confirmado:** 4 fuentes de fecha divergentes en el dashboard:
| Fuente | Archivo/ID | Estado |
|---|---|---|
| `informe_hoy` | `Py5hHZVsvBY` | fecha de ayer |
| `resumen_video` | `subONxt5iag` | fecha de ayer |
| `estado_hoy` | `P3sAcTVAgxA` | `SIN VIDEO NUEVO`, `ultima_revision=2026-12-01T04:25:18Z` (viejo) |
| `monitor_senales` | — | `2026-11-25 14:07 UTC` (muy viejo) |

**Plan (no ejecutado aún):** unificar "Hoy" en UNA fuente canónica + mostrar frescura (última actualización real / staleness). Antes de tocar, decidir la fuente canónica (¿`informe_hoy`? ¿`estado_hoy`?) y que `run_all`/dashboard den la misma fecha.

---

## 6. Cómo retomar (Solar)

1. Leé este archivo + `git log --oneline -15` y `git status` (confirmar ahead 12 + derivados sin commit).
2. **Decisión #3** (la más abierta): repo nuevo vs filter-repo (con push coordinado). El clon reescrito está en `/tmp/ct-mirror.git` (308) o `/tmp/ct2.git` (109); si /tmp se borró, rehacer con los comandos del §3.
3. Si seguís con scale-in: ¿commiteamos el tracker_scalein.json (285 ops)? Recomendado sí.
4. Después → **dashboard P1#6** (unificar "Hoy" + frescura).
5. Commitear en uno por cambio, **sin push** hasta que pase todo (suite 16/0).

---

## 7. Recordatorios / pendientes viejos
- **GEMINI_API_KEY**: NO rotar (tu decisión: "no tiene problema, dejála").
- CI: los runs fallaron por `AttributeError: SHORT_VALIDADAS` (ya arreglado en `52448ba6`); el reorder de `e22cbc55` no se ha visto correr en CI aún.
- Backtest 383 ops / 17 correcciones / 23.51R — sin script versionado que lo reproduzca (revisar antes de reportar como definitivo).
- Playbook v0.1 en `daily_pilot/metodo/` — pendiente validación tuya.