#!/usr/bin/env python3
"""B — ARCHIVAR huérfanos y dumps viejos de velas (mover a _backup, NUNCA borrar).

No toca los 23 pares activos (13 cripto + USDBRL + 9 ETFs), las divisas (FX),
los índices, ni nada fresco. Solo mueve:
  - huérfanos: FBTC, TONUSDT, FTMUSDT
  - cripto viejas (USDT, no activas, última vela < corte)
  - acciones/dumps (no activas, no FX, no índice, última vela < corte)

Uso:
  python3 scripts/archive_velas.py            # dry-run (listado)
  python3 scripts/archive_velas.py --apply    # mueve a datos/_backup_velas_<ts>/
"""
from __future__ import annotations
import argparse, datetime, json, re, shutil, sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
VELAS = BASE / 'daily_pilot' / 'datos' / 'velas'
CUT = int(datetime.datetime(2026, 12, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)

ACTIVE23 = {
    'BTCUSDT', 'XRPUSDT', 'HBARUSDT', 'LINKUSDT', 'AVAXUSDT', 'FILUSDT', 'NEARUSDT',
    'THETAUSDT', 'ETCUSDT', 'ARBUSDT', 'INJUSDT', 'DOGEUSDT', 'DOTUSDT', 'USDBRL',
    'BOVA11', 'COPX', 'DIA', 'ECH', 'EWY', 'GDX', 'GLD', 'SLV', 'SHY',
}
ORPHANS = {'FBTC', 'TONUSDT', 'FTMUSDT'}
INDEXES = {'QQQ', 'SPY', 'IWM', 'RUT', 'NDX', 'VIX', 'DIA', 'RTF', 'MID', 'RET', 'SPTR',
           'MDY', 'VXF', 'VSS', 'VTI', 'VT', 'SPLG', 'SCHX', 'VOO', 'IVV', 'IJH', 'IJR'}
FX_RE = re.compile(r'^(?:USD|EUR|GBP|JPY|AUD|CAD|CHF|CNY|HKD|MXN|NOK|ZAR|SEK|INR|BRL|TRY|SGD)[A-Z]{3}$'
                   r'|^[A-Z]{3}(?:USD|EUR|GBP|JPY|AUD|CAD|CHF|CNY|MXN|NOK|ZAR|SEK|INR|BRL|TRY|SGD)$')
TF = ('_1h', '_4h', '_1d', '_1w')


def _preserve_set() -> set:
    """Lo que el sistema usa y no debe archivarse: los 23 activos + TODOS los pares
    que aparecen en el chart del read model (el dashboard y --verify los referencian)."""
    s = set(ACTIVE23)
    try:
        rm = json.loads((BASE / 'daily_pilot' / 'datos' / 'dashboard_read_model.json').read_text())
        s |= set(rm.get('chart', {}).get('pairs', {}).keys())
    except Exception:
        pass
    return s


PRESERVE = _preserve_set()


def base_of(fn: str) -> str:
    s = fn[:-5] if fn.endswith('.json') else fn
    if s.endswith('_cache'):
        s = s[:-6]
    for t in TF:
        if s.endswith(t):
            s = s[:-len(t)]
            break
    return s


def files_of(base: str) -> list[Path]:
    return sorted(VELAS.glob(f'{base}_*.json')) + sorted(VELAS.glob(f'{base}.json'))


def last_ts(base: str) -> int:
    mx = 0
    for f in files_of(base):
        try:
            v = json.loads(f.read_text()).get('velas', [])
        except Exception:
            continue
        if v:
            mx = max(mx, max(x['ts'] for x in v))
    return mx


def classify(base: str) -> str:
    if base in PRESERVE:
        return 'conserve(activo/chart)'
    if base in ORPHANS:
        return 'archivar(huérfano)'
    if FX_RE.match(base):
        return 'conserve(FX)'
    if base in INDEXES:
        return 'conserve(índice)'
    if base.endswith('USDT'):
        return 'archivar(cripto vieja)' if last_ts(base) < CUT else 'conserve(cripto fresco)'
    if any(c.isdigit() for c in base):
        return 'conserve(futuros/contratos)'
    if last_ts(base) < CUT:
        return 'archivar(dump acción)'
    return 'conserve(fresco/no claro)'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()

    by_base: dict[str, list[Path]] = {}
    for f in VELAS.glob('*.json'):
        by_base.setdefault(base_of(f.name), []).append(f)

    accion = {}
    for base, files in sorted(by_base.items()):
        motivo = classify(base)
        accion.setdefault(motivo, []).append((base, files))

    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    total_mover = sum(len(f) for k, v in accion.items() for _, f in v if k.startswith('archivar'))
    print(f'pares base: {len(by_base)}   a mover: {total_mover} archivos en '
          f'{sum(1 for k in accion if k.startswith("archivar"))} pares')
    print(f'backup: datos/_backup_velas_{ts}/\n')
    for k in sorted(accion):
        if k.startswith('conserve'):
            continue
        print(f'=== {k}: {len(accion[k])} pares ===')
        for base, files in accion[k]:
            lt = last_ts(base)
            lts = datetime.datetime.fromtimestamp(lt / 1000, datetime.timezone.utc).strftime('%Y-%m-%d %H:%M') if lt else '0velas'
            print(f'  {base:16} {len(files):>2} file(s)  last={lts}')
            if a.apply:
                dst = BASE / 'daily_pilot' / 'datos' / f'_backup_velas_{ts}'
                dst.mkdir(parents=True, exist_ok=True)
                for f in files:
                    shutil.move(str(f), str(dst / f.name))

    # confirmar 23 intactos
    print('\n=== 23 activos (se conservan) ===')
    mal = 0
    for base in sorted(ACTIVE23):
        files = files_of(base)
        if not files:
            print(f'  FALTA {base}'); mal += 1
    print(f'  activos con archivos: {len(ACTIVE23) - mal}/{len(ACTIVE23)}' + ('  ⚠ FALTAN' if mal else '  ✔'))
    if a.apply:
        print(f'\nMovidos a datos/_backup_velas_{ts}/ (nada borrado). Restaurar: mover de vuelta a datos/velas/')
    else:
        print('\n(dry-run: no se movió nada. Usa --apply para mover.)')


if __name__ == '__main__':
    main()