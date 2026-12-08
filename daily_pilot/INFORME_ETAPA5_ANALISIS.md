# INFORME — Etapa 5: análisis automático (`resumen_video.json` + `informe_hoy.json`)

Fecha: 2026-12-07 · PAPER_ONLY · **sin lateral** · **sin probabilidades**

## 1. Estado: se implementó (no existía un Etapa 5 explícito)

El análisis solo vivía en `scripts/build_read_model.py::build_analysis()`. Tenía dos
defectos frente al requisito:

1. **Fallback incompleto.** Si `analisis/resumen_video.json` faltaba, el código tomaba
   `datos/informe_hoy.json` solo para `video_id/titulo/publicado`; los niveles venían de
   `rv.get('niveles') or []`, es decir, **no del informe**.
2. **Probabilidades.** Copiaba `alcista_pct`/`bajista_pct` y los escenarios con su campo
   `probabilidad`. El read model y el dashboard los embebían (`"probabilidad": "referencia"`,
   `"vigilada"`, `"riesgo"`), aunque la tarjeta no los dibujara.

Tampoco existía un artifact autónomo del análisis ni un test dedicado.

## 2. Archivos

| Archivo | Estado | Qué |
|---|---|---|
| `scripts/analisis_dia.py` | **nuevo** | Consumo + whitelist + fallback + CLI. Sin escritura de datos, sin precios, sin probabilidades. |
| `scripts/build_read_model.py` | modificado | `build_analysis()` delega en `analisis_dia.construir()` con lecturas tolerantes. |
| `scripts/video_diario.py` | modificado | Tras `informe_dia.py`, ejecuta `analisis_dia.py` y loguea estado/fuente/niveles. |
| `datos/analisis_dia.json` | generado | Análisis real del video vigente (10 niveles, +8/-1, sin prob/lateral). |
| `tests/test_analisis_dia.py` | **nuevo** | 10 tests: real, fallback ausente/corrupto, ambos ausentes, whitelist, integración. |
| `datos/dashboard_read_model.json` | regenerado | `.analysis` sanitizado (mismos conteos: 38/1/8/11, n=8, -1.38R). |
| `dashboard/index.html` | regenerado | Dashboard v6 (read model), sección Análisis con 10 niveles / 8-1 / 3 escenarios; **0 canvas**. |
| `dashboard/auditoria_velas.html` | regenerado | Embed del read model con `.analysis` limpio; sigue con canvas (es la página de auditoría). |

## 3. Cómo se consumen los dos JSON

```
pipeline diario (scripts/video_diario.py)
  ├─ informe_dia.py        → datos/informe_hoy.json        (niveles_top, propuesta)
  ├─ analisis_dia.py       → datos/analisis_dia.json        [nuevo, fallback incluido]
  └─ generar_dashboard_v6.py → dashboard/index.html         (sección "Análisis")

read model (scripts/build_read_model.py::build_analysis)
  ├─ analisis/resumen_video.json   ← primaria (niveles + contexto/menciones)
  └─ datos/informe_hoy.json        ← respaldo si el resumen falta/corrupto/no tiene niveles
       además aporta propuesta, instrumentos, temporalidades y referencia
  → datos/dashboard_read_model.json .analysis
     → dashboard v6 (Análisis) y auditoria_velas.html (embed)
```

Reglas de combinación:

- El resumen con niveles gana (10 niveles con `precio/tipo/menciones/detalle`).
- Sin resumen usable, el informe aporta `niveles_top` (9 en el dato real) y, como
  último respaldo, `mercado.VIDEO.niveles_originales`.
- Con ambos, el informe no reemplaza los niveles: aporta metadatos (`propuesta`,
  `instrumentos`, `temporalidades`) y la referencia si el resumen no la trae.
- Salida (whitelist): `estado`, `fuente`, `video_id`, `titulo`, `publicado`, `niveles`,
  `n_niveles`, `referencia`, `arriba`, `abajo`, `papel_only`, `nota`, `fallback`,
  `escenarios` (solo `nombre/detalle`), `propuesta`, `instrumentos`, `temporalidades`.
- No hay feed, no hay cálculo de precios: solo se lee y se presenta lo dicho.

## 4. Fallback — evidencia de ejecución

Comando: `python3 scripts/analisis_dia.py --resumen ... --informe ... --out ...`

| Caso | `estado` | `fuente` | niveles | ref | +/− | exit |
|---|---|---|---|---|---|---|
| JSON reales | `ok` | `analisis/resumen_video.json` | 10 | 44100 | +8/−1 | 0 |
| resumen ausente | `fallback_informe` | `datos/informe_hoy.json` | 9 | 44100 | +3/−5 | 0 |
| resumen corrupto (`{no json`) | `fallback_informe` | `datos/informe_hoy.json` | 9 | 44100 | +3/−5 | 0 |
| ambos ausentes | `sin video vigente` | `None` | 0 | None | None | 0 |
| informe corrupto (resumen válido) | `ok` | `analisis/resumen_video.json` | 10 | 44100 | +8/−1 | 0 |

Salida real:

```
Analisis: ok | fuente=analisis/resumen_video.json | niveles=10 | ref=44100 | +8/-1
Analisis: fallback_informe | fuente=datos/informe_hoy.json | niveles=9 | ref=44100 | +3/-5
Analisis: sin video vigente | sin datos que mostrar | fallback={'resumen_video': 'faltante', 'informe_hoy': 'faltante', 'uso': 'ninguno'}
```

El fallback **no inventa**: con el informe usa sus 9 niveles reales y sus menciones;
con ambos ausentes no escribe niveles, no calcula conteos y no lanza excepción (exit 0).

## 5. Sin lateral y sin probabilidad

- Salida por **whitelist**: nunca se copia una clave `probabilidad`/`prob`/`lateral`.
- `escenarios` se reconstruyen con solo `nombre`/`detalle`; se descartan las entradas
  que contengan "lateral". No se generan direcciones ni escenarios laterales.
- Se eliminaron `alcista_pct`/`bajista_pct` y cualquier `%` de probabilidad.
- Solo hay conteos descriptivos `arriba`/`abajo` sobre una `referencia` declarada
  (el nivel más citado del resumen o `precio_referencia` del informe). No es predicción.

Verificación:

```
grep -c '"probabilidad"' dashboard/index.html dashboard/auditoria_velas.html   → 0 / 0
grep -ci 'probab\|lateral' datos/analisis_dia.json                              → 0
read model .analysis: sin claves probab/lateral (verificado en JSON)
```

Única aparición de la palabra en el dashboard es el aviso
`estado del motor (sin probabilidad)` (descargo, no un valor). La escena
"Rango / consenso del video" es la zona descriptiva de los niveles citados
(entre 28,963 y 61,247), no una predicción de lateral; si se quiere quitar del
panel, es una línea en `_escenarios_resumen`.

## 6. Tests

| Suite | Resultado |
|---|---|
| `tests/test_ledger_contract.py` | **15/15** |
| `tests/test_auditoria_velas.py` | **8/8** (con `/tmp/velas_tamper_check` limpio) |
| `tests/test_read_model.py` | **7/7** (63 s) |
| `tests/test_analisis_dia.py` | **10/10** (nuevos) |
| `tests/run_all.py` (readonly) | 15 OK · 1 FALLO: `test_c01_correccion.py` 11/15 (caso M), **pre-existente y ajeno** (no importa análisis/read model; falla aislado) |
| `python3 scripts/build_read_model.py --verify` | **VERIFY OK** |

Notas de tests:

- `test_auditoria_velas` falla en repetición inmediata por `/tmp/velas_tamper_check`
  sin limpiar (FileExistsError); es higiene preexistente del test, no del código.
  Con `/tmp` limpio, 8/8 estable.
- El fallo de `test_c01` (M: corrección + SHORT_VALIDADAS espera LONG+SHORT y obtiene
  LONG) es independiente de Etapa 5; no lo toqué para no mezclar concerns.
- Los conteos del read model no cambiaron (38 monitoring / 1 señal / 8 histórico /
  11 cuarentena / n=8 / -1.38R): solo cambió la sección `analysis`.

## 7. Reproducir

```bash
cd /Users/franciscootamendi/YouTubeTradingAgent/daily_pilot
python3 scripts/analisis_dia.py                 # escribe datos/analisis_dia.json
python3 scripts/build_read_model.py             # regenera el read model (análisis incluido)
python3 scripts/generar_dashboard_v6.py         # dashboard v6 con la sección Análisis
python3 scripts/generar_auditoria_velas.py      # auditoría con el read model embebido
pytest tests/test_analisis_dia.py -q            # 10/10
```

## 8. No inventado / límites

- No se generaron precios, probabilidades ni escenarios laterales.
- El fallback usa únicamente datos de los dos JSON; con ambos ausentes, cero datos.
- No se modificaron `test_ledger_contract`, `test_auditoria_velas` ni `test_read_model`.
- El `dashboard/index.html` actual es v6 (read model). Si se prefiere el v5, se
  regenera con `generar_dashboard_v5.py`, pero esa versión no renderiza la sección
  `analysis` del read model. El cron `com.crecetrader.dash-refresh` regenera v6.