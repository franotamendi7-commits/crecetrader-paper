#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Etapa 5 — análisis automático diario desde los dos JSON del video.

Fuentes (solo estas dos, en este orden):
  * daily_pilot/analisis/resumen_video.json  -> resumen textual del video
  * daily_pilot/datos/informe_hoy.json       -> informe diario (niveles_top, propuesta)

Salida: daily_pilot/datos/analisis_dia.json (escrita atómicamente) + resumen por stdout.

Reglas duras:
  * NO calcula precios: no hay feed ni motor; solo lee y presenta lo dicho.
  * NO predice lateral: no genera escenarios laterales ni direcciones; solo
    niveles citados y conteos (arriba/abajo) sobre una referencia declarada.
  * NO emite probabilidades: la salida es una whitelist de campos; nunca se copia
    ningún campo de probabilidad (ni numérico ni cualitativo) de las fuentes.
  * Fallback: si un JSON falta o está corrupto, se usa el otro; si faltan o
    fallan ambos, se emite un estado explícito 'sin video vigente' sin inventar.
  * No lanza excepción por datos: un error de lectura es un caso de fallback.

Uso:
  python3 scripts/analisis_dia.py            # analiza y escribe datos/analisis_dia.json
  python3 scripts/analisis_dia.py --check    # no escribe, solo muestra el resumen
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RESUMEN = BASE / 'analisis' / 'resumen_video.json'
INFORME = BASE / 'datos' / 'informe_hoy.json'
SALIDA = BASE / 'datos' / 'analisis_dia.json'

MAX_NIVELES = 12
MAX_DETALLE = 400
MOTIVOS = ('ok', 'faltante', 'ilegible', 'no_objeto')


def leer_json(ruta):
    """Lee un JSON objeto. Devuelve (objeto|None, motivo) con motivo en MOTIVOS.

    Nunca lanza: archivo ausente, ilegible, JSON inválido o raíz no-objeto son
    un motivo, no una excepción.
    """
    try:
        p = Path(ruta)
        if not p.exists() or not p.is_file():
            return None, 'faltante'
        obj = json.loads(p.read_text(encoding='utf-8'))
    except (OSError, ValueError, UnicodeError):
        return None, 'ilegible'
    if not isinstance(obj, dict):
        return None, 'no_objeto'
    return obj, 'ok'


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if f != f or f in (float('inf'), float('-inf')):
        return None
    return f


def _precio(v):
    f = _num(v)
    if f is None:
        return None
    return int(f) if f.is_integer() else round(f, 6)


def _niveles_resumen(d):
    """Niveles del resumen (whitelist: sin campos de probabilidad)."""
    out = []
    for n in (d.get('niveles') or [])[:MAX_NIVELES]:
        if not isinstance(n, dict):
            continue
        p = _precio(n.get('precio'))
        if p is None:
            continue
        menc = _num(n.get('menciones'))
        out.append({
            'precio': p,
            'tipo': str(n.get('tipo') or 'referencia')[:80],
            'menciones': int(menc) if menc is not None else None,
            'detalle': str(n.get('detalle') or '')[:MAX_DETALLE],
        })
    return out


def _niveles_informe(d):
    """Niveles del informe diario (niveles_top; respaldo: niveles_originales)."""
    out = []
    for n in (d.get('niveles_top') or [])[:MAX_NIVELES]:
        if not isinstance(n, dict):
            continue
        p = _precio(n.get('precio'))
        if p is None:
            continue
        menc = _num(n.get('menciones'))
        out.append({
            'precio': p,
            'tipo': 'nivel citado',
            'menciones': int(menc) if menc is not None else None,
            'detalle': f"{int(menc)} menciones" if menc is not None else '',
        })
    if out:
        return out
    mercado = d.get('mercado')
    originales = (mercado.get('VIDEO') or {}).get('niveles_originales') \
        if isinstance(mercado, dict) else None
    for p in originales or []:
        f = _precio(p)
        if f is not None:
            out.append({'precio': f, 'tipo': 'nivel citado', 'menciones': None,
                        'detalle': 'nivel dicho en el video'})
    return out


def _escenarios_resumen(d):
    """Escenarios del resumen sin probabilidad y sin escenarios de lateral."""
    out = []
    for e in (d.get('escenarios') or [])[:5]:
        if not isinstance(e, dict):
            continue
        nombre = str(e.get('nombre') or '').strip()
        detalle = str(e.get('detalle') or '').strip()
        if not nombre and not detalle:
            continue
        if 'lateral' in (nombre + ' ' + detalle).lower():
            continue
        out.append({'nombre': nombre[:160], 'detalle': detalle[:MAX_DETALLE]})
    return out


def _referencia(resumen, informe, niveles):
    """Referencia declarada; no se inventa. Si el resumen no la trae, el primer
    nivel (el más citado) y, solo si no hay niveles, la del informe."""
    if isinstance(resumen, dict):
        p = _num(resumen.get('precio_referencia') or resumen.get('referencia'))
        if p is not None:
            return p
    if niveles:
        return niveles[0]['precio']
    if isinstance(informe, dict):
        return _num(informe.get('precio_referencia'))
    return None


def _lista(v, limite=12):
    if not isinstance(v, list):
        return []
    return [str(x) for x in v if str(x).strip()][:limite]


def construir(resumen=None, informe=None, motivo_resumen='ok', motivo_informe='ok'):
    """Devuelve el análisis diario a partir de las dos fuentes (dict|None).

    Es pura y determinista: no escribe, no consulta nada. Si no hay niveles en
    ninguna fuente, no inventa ninguno.
    """
    if resumen is None and motivo_resumen == 'ok':
        motivo_resumen = 'faltante'
    if informe is None and motivo_informe == 'ok':
        motivo_informe = 'faltante'
    motivo_resumen = motivo_resumen if motivo_resumen in MOTIVOS else 'ilegible'
    motivo_informe = motivo_informe if motivo_informe in MOTIVOS else 'ilegible'

    niveles_r = _niveles_resumen(resumen) if isinstance(resumen, dict) else []
    niveles_i = _niveles_informe(informe) if isinstance(informe, dict) else []

    if niveles_r:
        niveles = niveles_r
        fuente = 'analisis/resumen_video.json'
        escenarios = _escenarios_resumen(resumen)
        estado = 'ok'
        m_r = 'ok'
        m_i = 'ok' if isinstance(informe, dict) and informe else motivo_informe
    elif niveles_i:
        niveles = niveles_i
        fuente = 'datos/informe_hoy.json'
        escenarios = []
        estado = 'fallback_informe'
        m_r = 'ok_sin_niveles' if isinstance(resumen, dict) else motivo_resumen
        m_i = 'ok'
    else:
        niveles, fuente, escenarios = [], None, []
        estado = 'sin video vigente'
        m_r = 'ok_sin_niveles' if isinstance(resumen, dict) else motivo_resumen
        m_i = 'ok_sin_niveles' if isinstance(informe, dict) else motivo_informe

    ref = _referencia(resumen, informe, niveles)
    if ref is not None and niveles:
        arriba = sum(1 for n in niveles if n['precio'] > ref)
        abajo = sum(1 for n in niveles if n['precio'] < ref)
    else:
        arriba = abajo = None

    prop = {}
    if isinstance(informe, dict) and isinstance(informe.get('propuesta'), dict):
        p = informe['propuesta']
        prop = {
            'estado': str(p.get('estado') or '')[:80],
            'resumen': str(p.get('resumen') or '')[:MAX_DETALLE],
        }
        prop = {k: v for k, v in prop.items() if v}

    out = {
        'estado': estado,
        'fuente': fuente,
        'video_id': (resumen or {}).get('video_id') or (informe or {}).get('video_id'),
        'titulo': (resumen or {}).get('titulo') or (informe or {}).get('titulo'),
        'publicado': (resumen or {}).get('publicado') or (informe or {}).get('publicado'),
        'niveles': niveles,
        'n_niveles': len(niveles),
        'referencia': ref,
        'arriba': arriba,
        'abajo': abajo,
        'papel_only': True,
        'nota': 'Lectura del video; no es predicción.',
        'fallback': {
            'resumen_video': m_r,
            'informe_hoy': m_i,
            'uso': 'resumen' if fuente == 'analisis/resumen_video.json'
                   else ('informe' if fuente else 'ninguno'),
        },
    }
    if escenarios:
        out['escenarios'] = escenarios
    if prop:
        out['propuesta'] = prop
    inst = _lista(informe.get('instrumentos')) if isinstance(informe, dict) else []
    tmp = _lista(informe.get('temporalidades')) if isinstance(informe, dict) else []
    if inst:
        out['instrumentos'] = inst
    if tmp:
        out['temporalidades'] = tmp
    return out


def _escribir(ruta, obj):
    p = Path(ruta)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + '.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(p)


def _imprimir(a):
    if a['estado'] == 'sin video vigente':
        print(f"Analisis: {a['estado']} | sin datos que mostrar | "
              f"fallback={a['fallback']}")
        return
    print(f"Analisis: {a['estado']} | fuente={a['fuente']} | "
          f"niveles={a['n_niveles']} | ref={a['referencia']} | "
          f"+{a['arriba']}/-{a['abajo']}")


def analizar(resumen_path=RESUMEN, informe_path=INFORME, salida=SALIDA, imprimir=True):
    """Lee las dos fuentes, construye el análisis y (opcionalmente) lo escribe.

    Devuelve 0 salvo que no se pueda escribir la salida; los fallos de datos
    siempre devuelven 0 (fallback explícito, no crashea).
    """
    r, m_r = leer_json(resumen_path)
    i, m_i = leer_json(informe_path)
    a = construir(r, i, m_r, m_i)
    if salida is not None:
        try:
            _escribir(salida, a)
        except OSError as e:
            print(f'ERROR: no se pudo escribir {salida}: {e}', file=sys.stderr)
            return 1
    if imprimir:
        _imprimir(a)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='Etapa 5: análisis diario desde resumen_video.json + informe_hoy.json '
                    '(sin lateral, sin probabilidades)')
    ap.add_argument('--resumen', default=str(RESUMEN))
    ap.add_argument('--informe', default=str(INFORME))
    ap.add_argument('--out', default=str(SALIDA))
    ap.add_argument('--check', action='store_true', help='no escribe, solo muestra el resumen')
    a = ap.parse_args(argv)
    return analizar(a.resumen, a.informe, None if a.check else a.out, imprimir=True)


if __name__ == '__main__':
    raise SystemExit(main())