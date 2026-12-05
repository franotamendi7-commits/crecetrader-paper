# Diario diario — com.crecetrader.video-diario (LaunchAgent)

Qué hace: cada día a las **10:00 y 18:00** (y al cargar) procesa el video más reciente
de YouTube (transcripción + E1 + informe + dashboard) y publica los datos a GitHub
(`crecetrader-paper`, rama `crecetrader-limpio`) para que el bot refresque el dashboard.

- Script: `daily_pilot/scripts/run_diario.sh` → `video_diario.py` + `publicar_video.py`
- Log: `daily_pilot/datos/video_diario.log` / `.err`
- Estado: `launchctl print gui/$(id -u)/com.crecetrader.video-diario`
- Cargar/re-cargar (desde una shell, NO desde el gateway Hermes — bloqueado por seguridad):
  ```
  launchctl bootout gui/$(id -u)/com.crecetrader.video-diario 2>/dev/null
  launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.crecetrader.video-diario.plist
  launchctl kickstart gui/$(id -u)/com.crecetrader.video-diario
  ```

> ⚠️ Nota crítica: las rutas del plist DEBEN coincidir con el home real
> (`/Users/franciscotamendi/YouTubeTradingAgent`). Una ruta con un `o` de más
> (`/Users/franciscotamendi/...`) hace que el job falle con **exit 78 EX_CONFIG**
> (programa no encontrado). Este plist se generó con `$PWD/$HOME` para evitarlo.
