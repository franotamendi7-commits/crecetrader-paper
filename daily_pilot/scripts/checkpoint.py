#!/usr/bin/env python3
"""Genera 00_ESTADO.md con datos REALES del sistema. No recuerda: verifica.

Usar al final de cada hito de trabajo y al iniciar una sesion nueva.
"""
from __future__ import annotations
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
MEM = BASE / 'daily_pilot' / 'memoria'
MEM.mkdir(parents=True, exist_ok=True)


def sh(cmd: str, default: str = 'NO VERIFICADO') -> str:
    try:
        r = subprocess.run(cmd, shell=True, cwd=BASE, capture_output=True,
                           text=True, timeout=90)
        out = (r.stdout or '').strip()
        return out if out else default
    except Exception:
        return default


def jload(rel: str) -> dict:
    try:
        return json.loads((BASE / rel).read_text())
    except Exception:
        return {}


head = sh('git rev-parse --short HEAD')
branch = sh('git rev-parse --abbrev-ref HEAD')
dirty = sh('git status --porcelain | wc -l')
suite = sh('/Users/franciscootamendi/.hermes/hermes-agent/venv/bin/python3 '
           'daily_pilot/tests/run_all.py 2>&1 | tail -1')
jobs = sh('launchctl list | grep -c com.crecetrader || true')
def http_pages() -> str:
    """Pages oscila 404/200 durante propagacion: 3 intentos, gana 200."""
    import time
    codes = []
    for _ in range(3):
        codes.append(sh("curl -s -o /dev/null -w '%{http_code}' "
                        "https://franciscootamendi7-commits.github.io/crecetrader-paper/",
                        'ERR'))
        if '200' in codes[-1]:
            return '200'
        time.sleep(2)
    return f"REVISAR ({'/'.join(codes)})"


env = sh("git ls-files | grep -E '(^|/)\\.env$' || echo 'NO trackeado'")
pages = http_pages()

cartera = jload('daily_pilot/datos/cartera_mixta.json')
pares = cartera.get('pares') or []
video = jload('daily_pilot/analisis/resumen_video.json')
estado = jload('daily_pilot/estado/estado_hoy.json')

fwd = {}
for f in ('tracker_paper', 'tracker_bos', 'tracker_scalein'):
    d = jload(f'daily_pilot/datos/{f}.json')
    fwd[f] = (d.get('resumen') or {}).get('forward_n', '?')

now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
L = [
    '# 00 · ESTADO REAL DEL SISTEMA',
    f'Generado: {now} por `checkpoint.py` — datos verificados, no recordados.',
    '',
    '## Repo',
    f'- HEAD: `{head}` · rama: `{branch}`',
    f'- archivos sin commitear: {dirty}',
    f'- `.env` en índice: {env}',
    f'- GitHub Pages HTTP: {pages}',
    '',
    '## Sistema',
    f'- suite: {suite}',
    f'- jobs launchd com.crecetrader: {jobs}',
    '',
    '## Cartera',
    f'- pares validados: {len(pares)}',
    '- ' + ', '.join(p.get('par', '?') for p in pares),
    '',
    '## Video vigente',
    f"- ID: {video.get('video_id', '?')} · {video.get('titulo', '')[:90]}",
    f"- estado diario: {estado.get('estado', '?')}",
    f"- cues: {estado.get('n_cues', '?')}",
    '',
    '## Trackers (forward real)',
]
for k, v in fwd.items():
    L.append(f'- {k}: forward_n={v}')
L += [
    '',
    '## Regla de recuperación',
    '- Este archivo se regenera, no se edita a mano.',
    '- Si tiene más de 24h: `python3 daily_pilot/scripts/checkpoint.py`',
    '- Para una conversación exacta: `session_search` con el ID de `INDICE.md`.',
    '- Leer siempre `00_ESTADO.md` + `02_PENDIENTES.md` antes de continuar.',
]
(MEM / '00_ESTADO.md').write_text('\n'.join(L) + '\n')
print(f'-> {MEM / "00_ESTADO.md"}')
