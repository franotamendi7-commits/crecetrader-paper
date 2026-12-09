# PROMPT — LINKUSDT (para mañana: continuar con el siguiente par)

Sos un investigador cuantitario en `~/YouTubeTradingAgent` (PAPER_ONLY=true). Objetivo: aplicar el MISMO protocolo riguroso que cerró BTC y DOGE (SIN EDGE) al par **LINKUSDT**. Buscá una estrategia VÁLIDA o declará SIN EDGE con evidencia. NO inventes, NO fuerces, NO rescates tipo "familia×20" ni Bonferroni simple. Usá el harness generalizado (el de BTC/DOGE) y la skill `pair-research-closure`.

## 1) Pre-registro (ANTES de buscar, congelado)
Definí y guardá `investigacion/PRE_REGISTRO_link.md`:
- Universo: 36 detectores curados (tendencia/reversión/breakout/estadístico/sesión/multi-TF + v2: Hurst/ADX/régimen/VWAP/LinReg/ATR-z/vol-osc/volbreak_atr/Supertrend/macro-EMA200) × 6 TFs (15m/1h/4h/6h/1d/1w) × geometría {1.5/3, 2/4, 2/6}.
- Umbrales de decisión y criterios de rechazo. Nada de cambiar el universo después de ver resultados.
- **Verificá los datos ANTES de buscar:** 15m completo (tope 200k → re-descargar ~260.296 velas, 18 gaps de iliquidez reales 2019); 1d sin gaps (re-descargar si quedó roto, ej. 3 velas); resto de TFs.

## 2) Búsqueda exhaustiva
Familias × TFs × parámetros + geometría. El objetivo es validar, no maximizar a costa de sobreajuste.

## 3) Validación honesta (clave — es lo que mató BTC y DOGE)
- **White Reality Check / max-null**: block-permutation (B≥300) sobre el MÁXIMO de las configs (no el mejor individual). Reportá `best_real`, `mediana(null-max)`, `p95(null-max)`, `P(max_null ≥ best_real)` en CLEAN (2/4 decisional) y FULL (todas las geometrías). NO Bonferroni simple, NO familia×20.
- **WF OOS anidado**: params congelados por fold, 4+ folds. Si la selección se hizo sobre los datos que reportás en fold → fuga = inválido.
- **Independencia**: verificá que los "confirmatorios" no sean el mismo test (TF solapado, lookbacks relacionados; reportá % de solapamiento de entradas).
- **Costo + muestra**: E neto con 0.30% ida-vuelta (0.10%/lado + 0.05% slippage); y trades/año. Si es fino (<20/año), decilo.

## 4) Regla de decisión
- Si `best_real < mediana(null-max)` o `P>0.05` → **SIN EDGE**, cerrá y reportá (como BTC/DOGE). Sin rescates.
- Si pasa max-null + WF OOS limpio + independiente + sobrevive costos → congelá spec y proponela a forward **PAPER_ONLY** (no real).

## 5) Implementación
Implementá/ejecutá en código. Si no tenés entorno, dame el código y NO reports lo no corrido.

## 6) Cierre (si es SIN EDGE) o forward (si es EDGE)
- SIN EDGE: actualizá `cartera_mixta.json` (LINK → `CERRADO · SIN EDGE` + bloque `auditoria` con CLEAN y FULL), regenerá read model (`python3 scripts/build_read_model.py`) y dashboard (`python3 scripts/generar_dashboard_v6.py`), commitea local (NO push) con evidencia (`investigacion/AUDITORIA_LINK_<fecha>.md`, `PRE_REGISTRO_link.md`, resultados), guardá backup, y actualizá Hermes (memoria + skill `pair-research-closure`).
- EDGE: pre-registra el spec congelado y proponelo a forward PAPER_ONLY (no operar).
- No empieces el par siguiente hasta cerrar/commitear este.

Reportá: configs, mejor E real, null-max (mediana/p95), P, WF por fold, independencia, costo, muestra, y veredicto EDGE/SIN EDGE con el número. PAPER_ONLY. No operas.