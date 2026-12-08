"""Etapa 5 — análisis automático desde resumen_video.json + informe_hoy.json.

Cubre: fuente real, fallback cuando falta o está corrupto un JSON, ausencia de
ambos (sin inventar), whitelist (no copia probabilidades ni escenarios laterales)
y la integración en build_read_model.build_analysis().
"""
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import analisis_dia as A  # noqa: E402
import build_read_model as B  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
RESUMEN = RAIZ / 'daily_pilot' / 'analisis' / 'resumen_video.json'
INFORME = RAIZ / 'daily_pilot' / 'datos' / 'informe_hoy.json'


def _claves(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from _claves(v)
    elif isinstance(o, list):
        for v in o:
            yield from _claves(v)


def _texto(o):
    return json.dumps(o, ensure_ascii=False).lower()


def _reales():
    return (json.loads(RESUMEN.read_text(encoding='utf-8')),
            json.loads(INFORME.read_text(encoding='utf-8')))


def test_reales_sin_probabilidad_ni_lateral():
    r, i = _reales()
    a = A.construir(r, i)
    assert a['estado'] == 'ok'
    assert a['fuente'] == 'analisis/resumen_video.json'
    assert a['video_id'] == r['video_id']
    assert a['n_niveles'] == len(r['niveles']) == 10
    assert [n['precio'] for n in a['niveles']] == [n['precio'] for n in r['niveles']]
    assert a['referencia'] == 44100
    assert (a['arriba'], a['abajo']) == (8, 1)
    # whitelist: ni claves ni texto con probabilidades/lateral
    assert not any(k.lower().startswith(('prob', 'lateral')) for k in _claves(a))
    assert 'probab' not in _texto(a)
    assert 'lateral' not in _texto(a)
    # los escenarios se conservan sin su campo de probabilidad
    assert len(a['escenarios']) == 3
    assert all('probabilidad' not in e for e in a['escenarios'])


def test_resumen_faltante_usa_informe(tmp_path):
    i = json.loads(INFORME.read_text(encoding='utf-8'))
    a = A.construir(None, i)
    assert a['estado'] == 'fallback_informe'
    assert a['fuente'] == 'datos/informe_hoy.json'
    assert a['n_niveles'] == len(i['niveles_top'])
    assert a['niveles'][0]['precio'] == i['niveles_top'][0]['precio']
    assert a['fallback']['resumen_video'] == 'faltante'
    assert a['fallback']['uso'] == 'informe'


def test_resumen_corrupto_falla_sin_crashar(tmp_path):
    bad = tmp_path / 'resumen.json'
    bad.write_text('{esto no es json', encoding='utf-8')
    out = tmp_path / 'analisis.json'
    assert A.analizar(bad, INFORME, out, imprimir=False) == 0
    a = json.loads(out.read_text(encoding='utf-8'))
    assert a['estado'] == 'fallback_informe'
    assert a['fallback']['resumen_video'] == 'ilegible'
    assert a['n_niveles'] == len(json.loads(INFORME.read_text(encoding='utf-8'))['niveles_top'])


def test_ambas_faltan_no_inventa(tmp_path):
    out = tmp_path / 'analisis.json'
    assert A.analizar(tmp_path / 'no.json', tmp_path / 'tampoco.json', out,
                     imprimir=False) == 0
    a = json.loads(out.read_text(encoding='utf-8'))
    assert a['estado'] == 'sin video vigente'
    assert a['niveles'] == [] and a['n_niveles'] == 0
    assert a['arriba'] is None and a['abajo'] is None
    assert a['video_id'] is None
    assert a['fallback']['uso'] == 'ninguno'


def test_whitelist_ignora_probabilidades_y_lateral():
    r = {
        'video_id': 'X', 'titulo': 'T', 'publicado': '2026-01-01T00:00:00Z',
        'niveles': [
            {'precio': 100, 'tipo': 'nivel', 'detalle': 'a', 'menciones': 3,
             'probabilidad': '90%', 'prob': 0.9},
            {'precio': 90, 'tipo': 'nivel', 'detalle': 'b', 'menciones': 2,
             'lateral': True},
        ],
        'escenarios': [
            {'nombre': 'Ruptura arriba', 'probabilidad': '80%', 'detalle': 'd'},
            {'nombre': 'Lateral', 'probabilidad': '70%', 'detalle': 'd2'},
        ],
    }
    a = A.construir(r, None)
    assert a['niveles'] == [
        {'precio': 100, 'tipo': 'nivel', 'menciones': 3, 'detalle': 'a'},
        {'precio': 90, 'tipo': 'nivel', 'menciones': 2, 'detalle': 'b'},
    ]
    assert a['escenarios'] == [{'nombre': 'Ruptura arriba', 'detalle': 'd'}]
    assert not any(k.lower().startswith(('prob', 'lateral')) for k in _claves(a))


def test_informe_corrupto_usa_resumen():
    r, _ = A.leer_json(RESUMEN)
    a = A.construir(r, None, 'ok', 'ilegible')
    assert a['estado'] == 'ok'
    assert a['fallback']['informe_hoy'] == 'ilegible'
    assert a['n_niveles'] == len(r['niveles'])


def test_build_read_model_usa_analisis_dia():
    a = B.build_analysis()
    assert a['estado'] == 'ok'
    assert a['n_niveles'] == 10
    assert 'probab' not in _texto(a)
    assert 'lateral' not in _texto(a)


def test_build_read_model_fallback_sin_resumen(monkeypatch):
    real = A.leer_json

    def fake(ruta):
        if 'resumen_video.json' in str(ruta):
            return None, 'faltante'
        return real(ruta)

    monkeypatch.setattr(A, 'leer_json', fake)
    a = B.build_analysis()
    assert a['estado'] == 'fallback_informe'
    assert a['fuente'] == 'datos/informe_hoy.json'
    assert a['n_niveles'] > 0


def test_cli_real_check(tmp_path):
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / 'analisis_dia.py'), '--check'],
        capture_output=True, text=True, cwd=str(RAIZ),
    )
    assert r.returncode == 0, r.stderr
    assert 'Analisis: ok' in r.stdout
    assert 'niveles=10' in r.stdout


def test_cli_escribe_salida(tmp_path):
    out = tmp_path / 'analisis.json'
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / 'analisis_dia.py'), '--out', str(out)],
        capture_output=True, text=True, cwd=str(RAIZ),
    )
    assert r.returncode == 0, r.stderr
    a = json.loads(out.read_text(encoding='utf-8'))
    assert a['estado'] == 'ok' and a['n_niveles'] == 10
    assert not out.with_name('analisis.json.tmp').exists()