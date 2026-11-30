# 03 · HALLAZGOS YA CORREGIDOS (no repetir el debug)

| Fecha | Hallazgo | Fix |
|---|---|---|
| 29/11 | 13 de 21 `VALIDAR` tenían `test.n=0` → E=0.0 falso | Gate `DECAY_TEST` en `backtest_etfs3.py:200-209` |
| 29/11 | `.env` trackeado en repo | `git rm --cached .env` (valor ya blanqueado) |
| 29/11 | DOGE forward sin `congelada` | Marcada retroactivamente, 1 sola op |
| 29/11 | SHY journal E=0.706 vs backtest 1.234 | `_replay(salida='full')` para SHY |
| 29/11 | RSS no reflejó video del día | `web_search` + `yt-dlp` + `extract_transcript` |
| 28/11 | `NameError: _e` en dash | Definido alias `_e(x)=esc(x)` |
| 28/11 | `motor_dia.py` llamaba generador viejo | Cambiado a `generar_dashboard_v6.py` |
| 26/11 | 6 plists corruptos como JSON array | Regenerados en OpenStep por Flint |
| 26/11 | GitHub Actions 451 de Binance | Mirror `data-api.binance.vision` |
| 26/11 | Bot y Mac peleaban por journals | Actions solo commitea `index.html` |
| 25/11 | Filtro inválido `{'tramo_min':30}` | Corregido a `{'tramo_min30'}` |
| 25/11 | `AttributeError: float.get()` | Reemplazado por floats directos |
| 25/11 | BE activo desde entry | `stop=st`, `be_trigger=e+be_at*risk` |
| — | `PYTHONPATH` venv 3.14 contamina `/usr/bin/python3` | `env -u PYTHONPATH -u VIRTUAL_ENV` |
| — | TradingView `KeyError: 'RSI(14)'` | Claves reales: `RSI`, `RSI[1]`, `EMA10`, `close` |
| — | Browser `ModuleNotFoundError: hermes_tools` | Verificar pestañas leyendo HTML con Python |
| 30/11 | Checkpoint marcó Pages 404 durante workflow | Falso positivo transitorio: verificar de nuevo antes de actuar |
| 30/11 | DOGE reapareció en Discord | `alertas_senales.py` no filtraba `valida`; agregado guard + clave inválida removida del estado |

## Regla

Si un problema reaparece, buscar acá **antes** de debuggear de nuevo.
