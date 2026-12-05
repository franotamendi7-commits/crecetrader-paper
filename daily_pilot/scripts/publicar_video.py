#!/usr/bin/env python3
"""Publica el estado del pipeline (datos del video + runtime) en
crecetrader-paper:crecetrader-limpio (rama del bot). El bot regenera index.html
desde los datos y solo commitea el HTML -> no hay choque de archivos.
Best-effort: si falla el push, se loguea y se sale 0 (no rompe el diario).
NO toca data_hist/ (transcripciones, grandes) ni logs .err.
"""
from __future__ import annotations
import json, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REMOTE = 'https://github.com/franotamendi7-commits/crecetrader-paper.git'
BR = 'crecetrader-limpio'
ANAL = REPO / 'daily_pilot' / 'analisis'

def run(cmd):
    return subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)

def rutas() -> list[str]:
    f = ['daily_pilot/analisis/resumen_video.json', 'daily_pilot/datos/informe_hoy.json']
    try:
        vid = json.loads((ANAL / 'resumen_video.json').read_text(encoding='utf-8')).get('video_id')
        if vid: f.append(f'daily_pilot/analisis/{vid}_analisis.json')
    except Exception:
        pass
    f += ['daily_pilot/datos/velas', 'daily_pilot/datos/tracker_paper.json',
          'daily_pilot/datos/tracker_bos.json', 'daily_pilot/datos/tracker_scalein.json',
          'daily_pilot/datos/alertas_senales_estado.json', 'daily_pilot/registro/registro.json',
          'daily_pilot/dashboard/index.html']
    return [x for x in f if (REPO / x).exists()]

def main() -> int:
    rut = rutas()
    st = run(['git', 'status', '--porcelain', '--'] + rut)
    if not st.stdout.strip():
        print('publicar: estado ya al día en el remoto (sin cambios).'); return 0
    run(['git', 'add', '--'] + rut)
    c = run(['git', 'commit', '-q', '-m', 'feat(video): estado diario del pipeline (datos + dashboard)'])
    if c.returncode != 0:
        print('publicar: nada que commitear.', c.stderr[:200]); return 0
    # reconciliar con los commits del bot (index.html) — árbol limpio ya
    p = run(['git', 'pull', '--rebase', '--quiet', REMOTE, BR])
    if p.returncode != 0:
        # si chocó en index.html (el bot lo regenera), tomar el del bot
        run(['git', 'checkout', '--theirs', '--', 'daily_pilot/dashboard/index.html'])
        run(['git', 'add', '-A']); run(['git', 'rebase', '--continue'])
        if run(['git', 'pull', '--rebase', '--quiet', REMOTE, BR]).returncode != 0:
            print(f'publicar: pull falló, se sigue con push: {p.stderr[-200:]}')
    p = run(['git', 'push', '--quiet', REMOTE, f'HEAD:{BR}'])
    print('publicar: OK push' if p.returncode == 0 else f'publicar: FALLÓ push: {p.stderr[-200:]}')
    return 0 if p.returncode == 0 else 1

if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as e: print(f'publicar: error (dashboard local intacto): {e}'); sys.exit(0)
