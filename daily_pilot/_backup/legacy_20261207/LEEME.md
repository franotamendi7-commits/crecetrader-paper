# Snapshot legacy movido en Etapa 6 (2026-12-07)

Movido desde `dashboard/_backup_legacy_20261207/` para que no se sirva/duplicara en el
dashboard. No se borró nada: este directorio es la copia de seguridad verificada.

- `index_legacy.html` — 92.911 B — sha256 `f3fe446b24dd24fd9febd3ec22781a7fe6946bb2ceae5d244e64fa8744dd6873`
- `generar_dashboard_v6_legacy.py` — 46.816 B — sha256 `0c134736a2d0b4e5719356f4b596a94ede83a804b0d8bce27166d5c3c8ff34db`
- `panel_pro_legacy.py` — 15.085 B — sha256 `1379ba973e0916a01f1d2cc5915e12cc51e55b0f480c98347eb540746e7725ec` (idéntico a `scripts/panel_pro.py`)

Verificación de integridad: SHA-256 iguales en origen y destino antes de retirar el
directorio de `dashboard/`. El live sigue en `dashboard/index.html` (v6).