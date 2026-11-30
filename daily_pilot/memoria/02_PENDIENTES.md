# 02 · PENDIENTES (priorizado)

Actualizado: 30/11/2026. Revisar con `read_file` al iniciar.

## Futuros — HECHO (30/11)

- 14 contratos de la captura: **todos con velas reales** (Yahoo `XX=F` / `^INDICE`).
- 56 pruebas: 12 VALIDAR · 17 DECAY_TEST · 16 MUESTRA_CORTA · 11 DESCARTAR.
- Doble verificacion multi-split: **6 solidos** (BRNG7 pullback, DXZ6 bos+pullback,
  ESZ6 reversion, GCG7 pullback, HGH7 pullback) y 6 debiles.
- No agregados a cartera: pendiente auditoria Flint + decision de Francisco.
- **REGLA NUEVA 30/11**: estandar capital $100 / riesgo 0.17% / entra todo
  profit>0 (20% es ejemplo). DXZ6 pullback SACADO por DD 142%.
- **Risk Manager HECHO por Hermes**: `RISK_MANAGER_FUTUROS.md`.
  Score=profit/DD + robustez null + WR + E. Sizing=0.17/stop%.
  Asignación: GCG7 $35 · HGH7 $20 · ESZ6 $15 · BRNG7 $12 · DXZ6bos $10 · FCEZ6 $8 = $100.
  - Usuario autorizó PASAR MAS FUTUROS: mismo procedimiento, sin preguntar.
  - **PENDIENTE MENOR (git)**: historial divergido entre `harnesstata` (9f86e87a)
  y `crecetrader-paper` (8a275194) por doble pushurl + timeouts HTTP 408 de GitHub.
  El CONTENIDO está sincronizado por API (video + futuros en el link, HTTP 200).
  Alinear con un force-push puntual cuando GitHub responda. No bloquea nada.
- **UNIVERSO CURADO HECHO 30/11**: 79 acciones (top market cap + IA/semis +
  energía + financieras), 316 pruebas, 8 en cartera final (`acciones_cartera.json`):
  AAPL $19.7 · PSX $16.1 · VLO $15.8 · TSM $14.1 · MSFT $10.5 · TMO $9.3 · NOW $8.4 · CRWD $6.1.
  AAPL es la mejor (score 2.51, igual que en lote 1). Detalle: `ACCIONES_CURADAS.md`.
  Quedan ~1.817 acciones del listado original.
- **VIDEO VIGENTE 30/11**: `P3sAcTVAgxA` (PREPARANDO DICIEMBRE, rango 56.750-61.247).
  Dash regenerado con grupo FUTUROS · 8 pares. Generador v6 con `_futuros_cards()`.
- **FUTUROS CERRADO 30/11**: 27 contratos únicos, 8 en cartera final.
    `CIERRE_FUTUROS.md` + `datos/cartera_futuros_final.json/.html`.
    Cartera: GCG7 $27.3 · RTYZ6 $20.4 · HGH7 $18.6 · PLF7 $9.6 · BRNG7 $8.8 ·
    ZWH7bos $7.9 · RBF7 $4.1 · DXZ6bos $3.3 = $100 exactos.
    Fuera: ESZ6 (ruido), DXZ6 pullback (DD142%), ZWH7 pullback (duplicado), profit<0.
    **ACCIONES — EN CURSO**: "casi 2000" = 1.936 acciones en el listado (no capital).
    Se procesan POR LOTES con el mismo pipeline. Lote 1 (14 visibles de la captura)
    cerrado: 56 pruebas → 4 OK (AAPL, A, AALB). Detalle: `ACCIONES_LOTE1.md`.
    Lote 2 cerrado: 52 pruebas → 1 OK (ABN pullback +4.55%, DD 3.91%).
  AC ambiguo resuelto por pais (AC_MX Arca, AC_PA Accor); ABI SIN_VELAS.
  Acumulado acciones: AAPL, A, AALB, ABN = 4. Faltan ~1.908.
- **MAÑANA (1/12): 100 CAPTURAS JUNTAS.** Francisco las pasa y se procesan
  en UNA corrida con `scripts/procesar_capturas_batch.py`. Procedimiento:
  1) pegar tickers en `datos/capturas_100_tickers.txt` (TICKER=SIMBOLO_YAHOO,
     resolver sufijos de extranjeros antes); 2) correr con /usr/bin/python3;
  3) el batch verifica velas, corre 4 estrategias con gate, calcula profit%/DD%
     sobre $100 al 0.17%, deduplica 1 par=1 estrategia y escribe
     `resultados_batch.jsonl` + `batch_resumen.md`; 4) correr doble verificación
     (splits + 20 seeds) sobre los finales; 5) Risk Manager y asignación.
  PRUEBA REAL del batch: 28/28 velas, 42 profit>0, 22 pares finales en 105s.
- Flint respondio: P1 era falso positivo (dos pipelines), resuelto en
  `RESPUESTA_FLINT_FUTUROS_20261130.md`. GCG7 titular confirmado (20/20 seeds).
  ESZ6 reversion NO usar (5/20 = ruido). NO migrar VPS.
  Ver `01_DECISIONES.md` y `datos/profit_estandar_100usd.md`.
- Detalle: `BACKTEST_FUTUROS.md`. Hallazgo: gate de un solo split no basta.

## ~~P0 — FUTUROS~~ (cerrado, reemplazado por arriba)

- Francisco confirmo que los 11 ETFs SPDR de la captura eran los ultimos.
  Backtest completo: 44 pruebas, **0 VALIDAR** → capitulo ETF CERRADO.
  Detalle: `BACKTEST_ETFS_SPDR.md`.
- Siguiente: **futuros**. Francisco va a pasar los pares; verificar velas
  antes de correr. Si no hay velas reales → NO hacemos futuros, pasamos a acciones.
- **Verificacion preventiva 30/11 (YA HECHA, no repetir)**: Yahoo SI da velas
  reales de futuros con simbolos `XX=F`. ES=NQ=CL=GC=F probados:
  4h ~3.700 velas, 1h ~13.700, rango 2024-07-09..2026-11-29.
  Integridad OK: gaps 4h (3552) y 48h fin de semana (109),
  precios validos, solo 8-12 velas con volumen cero.
- No asumir que todos los simbolos funcionan: verificar par por par.

## Backtests de pares (resultado de Solar recuperado)

- **Novedades**: Solar dejó `8d0c0d40` con `backtest_quantfury.py` (222 líneas)
  y `resultados_quantfury.jsonl` (68 filas, 17 pares) antes de caer.
- Auditoría propia: 65 DESCARTAR · 2 DECAY_TEST · 1 MUESTRA_CORTA ·
  **0 VALIDAR** · 0 falsos (test.n=0) · gate aplicado correctamente.
- Conclusión: **ningún par nuevo pasó**. No agregar nada a cartera.
- Tarea restante: verificar con las capturas de Quantfury que Francisco pasó,
  y confirmar que no falte ningún par del listado.
- **Captura SPDR procesada**: 11 ETFs (XLB/XLC/XLE/XLF/XLI/XLK/XLP/XLRE/XLU/XLV/XLY),
  44 pruebas, 0 VALIDAR. Ya cerrado.
- Francisco va a pasar **capturas de Quantfury**: leerlas, normalizar tickers,
  clasificar `YA_VALIDADO / PENDIENTE / SIN_VELAS / NUEVO`.
- 17 pares pendientes con velas 1h+4h:
  AAVE, APT, ATOM, BCH, LTC, MANA, NEO, ONDO, OP, POL, RUNE, SAND, SNX, STX, TON, UNI, SUSDT.
- BNBUSDT: solo 4h → `SIN_VELAS`, no descargar (rate-limit Yahoo).
- Salida: `resultados_quantfury.jsonl` + log + tabla + conteo de veredictos.

## Pages — VERIFICADO OK

- El checkpoint del 30/11 marcó 404 durante la publicación: **falso positivo transitorio**.
- Verificado después: run 46312327562 `success`, HTTP **200**, repo público
  `HEAD 934463f1`. No hay acción pendiente.

## P1 — Sync de timers

- El bot de GitHub Actions commitea `index.html` automáticamente (`AUTO dash`).
- Antes de `push`: `fetch` + `pull --rebase`; verificar que no sobrescribió
  `resumen_video.json`. Si hay conflicto: `-X ours` + restaurar archivo del video.

## P2 — VPS

- Auditoría VPS concluida: viable / Oracle $0/mes.
- No migrar sin autorización expresa de Francisco.

## Seguimiento

- SHY: monitorear forward contra split 80/20 (`test.E +0.1453`).
- Trackers: `forward_n` real es paper 0 / bos 1 (DOGE inválida) / scalein 0.
  Cualquier señal nueva debe tener plan congelado y vela cerrada.
