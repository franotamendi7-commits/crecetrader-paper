#!/usr/bin/env python3
"""Pipeline diario de video de CreceTrader -> E1 -> informe -> dashboard.

Una ejecucion = una cosa, idempotente y segura para cron:
  1. video mas reciente del canal (CreceTrader, diario)
  2. si ya esta procesado y los reportes apuntan a el -> "ya al dia", sale 0
  3. si falta: transcripcion (API/yt-dlp) -> importa a E1 (video+cues via
     migrate) -> analizar_video.py -> extraer_claims.py
  4. regenera analisis/resumen_video.json (resumen factual del transcript),
     datos/informe_hoy.json y el dashboard (generar_dashboard_v6.py)

PAPER_ONLY: solo evidencia/referencia del canal. No opera.
Si no hay video nuevo o el canal falla, NO rompe: sale 0 con mensaje.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
PILOT = BASE / 'daily_pilot'
ANAL = PILOT / 'analisis'
DATOS = PILOT / 'datos'
DATA_HIST = BASE / 'data_hist'
sys.path.insert(0, str(PILOT / 'knowledge'))
sys.path.insert(0, str(BASE / 'scripts'))
sys.path.insert(0, str(PILOT / 'core'))

CANAL = 'https://www.youtube.com/channel/UC4DOPLw9NRRBFW4wYjcWxiA/videos'
PAPER_ONLY = True


def _run(cmd, timeout=300):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except Exception as e:  # noqa: BLE001
        class _R:
            returncode, stdout, stderr = 1, '', str(e)
        return _R()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _yt_meta(vid: str) -> dict:
    r = _run(['yt-dlp', '--no-download', '--print',
              '%(title)s\t%(upload_date)s\t%(duration)s',
              f'https://www.youtube.com/watch?v={vid}'], timeout=90)
    if r.returncode != 0 or not r.stdout.strip():
        return {}
    try:
        title, ud, dur = (r.stdout.strip().split('\t') + [''] * 3)[:3]
    except ValueError:
        return {}
    published = ''
    if ud and len(ud) == 8:
        published = f'{ud[:4]}-{ud[4:6]}-{ud[6:]}T00:00:00+00:00'
    return {'video_id': vid, 'titulo': title or '', 'publicado': published,
            'duracion_min': round(int(dur) / 60, 1) if dur.isdigit() else None}


def latest_video() -> dict | None:
    r = _run(['yt-dlp', '--flat-playlist', '--print', '%(id)s', CANAL], timeout=180)
    ids = [l.strip() for l in r.stdout.splitlines() if l.strip() and not l.startswith('WARNING')]
    if not ids:
        return None
    vid = ids[0]
    return _yt_meta(vid) or {'video_id': vid}


def ensure_transcript(vid: str):
    """Usa la transcript local si existe; si no, baja por API (es) o yt-dlp."""
    local = DATA_HIST / vid / f'{vid}_transcript.json'
    if local.exists() and local.stat().st_size > 1000:
        return local
    d = DATA_HIST / vid
    d.mkdir(parents=True, exist_ok=True)
    lang = 'es'
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        t = None
        for lang in ['es', 'es-ES', 'en']:
            try:
                t = YouTubeTranscriptApi().fetch(vid, languages=[lang])
                break
            except Exception:  # noqa: BLE001
                continue
        if t is not None:
            segs = [{'start': float(s.start), 'end': float(s.end), 'text': s.text} for s in t.snippets]
            out = {'video_id': vid, 'segments': segs, 'cue_count': len(segs),
                   'duration_seconds': segs[-1]['end'] if segs else 0,
                   'fuente': f'youtube-transcript-api ({lang})'}
            _tmp = local.with_suffix('.json.tmp')
            _tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
            _tmp.replace(local)
            return local
    except Exception as e:  # noqa: BLE001
        print(f'  [transcript API fallo: {e}]', file=sys.stderr)
    r = _run(['yt-dlp', '--skip-download', '--write-auto-sub', '--sub-langs', 'es',
              '--sub-format', 'vtt', '-o', str(d / vid), f'https://www.youtube.com/watch?v={vid}'], timeout=900)
    if r.returncode != 0:
        print(f'  [yt-dlp subs fallo: {r.stderr[-200:]}]', file=sys.stderr)
        return None
    vtt = list(d.glob(f'{vid}.es.vtt')) or list(d.glob(f'{vid}.vtt'))
    if not vtt:
        return None
    try:
        from rss_priority_processor import extract_transcript
        return extract_transcript(vid, DATA_HIST)
    except Exception as e:  # noqa: BLE001
        print(f'  [extract_transcript fallo: {e}]', file=sys.stderr)
        return None


def _en_registro(vid: str, meta: dict, tp: Path) -> None:
    REG = PILOT / 'registro' / 'registro.json'
    reg = json.loads(REG.read_text(encoding='utf-8')) if REG.exists() else {'videos': {}}
    reg.setdefault('videos', {})[vid] = {
        'video_id': vid, 'title': meta.get('titulo', ''), 'published': meta.get('published', ''),
        'url': f'https://www.youtube.com/watch?v={vid}',
        'detectado': now_iso(), 'transcript': str(tp), 'estado': 'transcrito',
        'fuente': 'importacion_diaria',
    }
    _tmp = REG.with_suffix('.json.tmp')
    _tmp.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding='utf-8')
    _tmp.replace(REG)


def importar_a_e1(vid: str, tp: Path, meta: dict) -> bool:
    """Inserta SOLO este video+cues en E1 (sin tocar los 115 existentes)."""
    import store as S
    import migrate as M
    c = S.conectar()
    try:
        if c.execute('SELECT 1 FROM videos WHERE video_id=?', (vid,)).fetchone() is not None:
            return True
        d = json.loads(tp.read_text(encoding='utf-8'))
        segs = d.get('segments', [])
        tsha = S.sha256_file(tp)
        ch = S.sha256_str(json.dumps({'n': len(segs), 'tsha': tsha}, sort_keys=True))
        c.execute(
            'INSERT OR IGNORE INTO videos(video_id,title,published,url,detected_at,status,'
            'duration_seconds,source_path,source_sha256,transcript_path,transcript_sha256,'
            'frames_dir,analysis_path,analysis_sha256,source,content_hash,imported_at,updated_at) '
            'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (vid, meta.get('titulo', ''), meta.get('published', ''),
             f'https://www.youtube.com/watch?v={vid}', S.now_iso(), 'transcrito',
             d.get('duration_seconds'), str(tp), tsha, str(tp), tsha,
             None, None, None, 'diario', ch, S.now_iso(), S.now_iso()))
        M.importar_cues(c, {'transcripciones': [tp], 'vtt': [], 'analisis': []})
        c.commit()
        return True
    finally:
        c.close()


def analizar(vid: str) -> bool:
    ap = PILOT / 'scripts' / 'analizar_video.py'
    out = ANAL / f'{vid}_analisis.json'
    if out.exists():
        return True
    r = _run([sys.executable, str(ap), vid], timeout=300)
    return r.returncode == 0 and out.exists()


def extraer_claims() -> None:
    _run([sys.executable, str(PILOT / 'scripts' / 'extraer_claims.py')], timeout=600)


def _fmt_num(v: str):
    try:
        return int(float(v.replace('.', '').replace(',', '')))
    except ValueError:
        return None


def _tipo_nivel(precio: int, menciones: int) -> str:
    if menciones >= 8:
        return 'nivel clave'
    if menciones >= 4:
        return 'referencia'
    return 'nivel menor'


def _cita_alrededor(transcript_path: Path, precio: int) -> str:
    try:
        d = json.loads(transcript_path.read_text(encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return ''
    variantes = {f'{precio:,}', f'{precio:,}'.replace(',', '.'),
                 f'{precio // 1000}.{precio % 1000:03d}'}
    for s in d.get('segments', []):
        txt = s.get('text', '').replace(' ', '')
        if any(p.replace(' ', '') in txt for p in variantes):
            return s.get('text', '').strip()[:160]
    return ''


def generar_resumen(vid: str, meta: dict, tp: Path) -> bool:
    an_path = ANAL / f'{vid}_analisis.json'
    if not an_path.exists():
        return False
    a = json.loads(an_path.read_text(encoding='utf-8'))
    niveles = []
    for x in (a.get('niveles_explicitos_top') or [])[:10]:
        p = _fmt_num(x.get('valor', ''))
        if p is None:
            continue
        ej = (x.get('ejemplos') or [{}])[0].get('contexto', '')
        niveles.append({'precio': p, 'tipo': _tipo_nivel(p, x.get('menciones', 0)),
                        'detalle': f"{x.get('menciones', 0)} menciones. '{ej[:140]}'",
                        'menciones': x.get('menciones', 0)})
    if not niveles:
        return False
    precios = sorted({n['precio'] for n in niveles})
    lo, hi = min(precios), max(precios)
    inst = a.get('instrumentos') or {}
    tmp = a.get('temporalidades') or {}
    conc = a.get('conceptos') or {}
    top_inst = ', '.join(f'{k} {v}' for k, v in sorted(inst.items(), key=lambda z: -z[1])[:4]) or '-'
    top_tmp = ', '.join(f'{k} {v}' for k, v in sorted(tmp.items(), key=lambda z: -z[1])[:4]) or '-'
    top_conc = ', '.join(f'{k} ({v["menciones"]})' for k, v in sorted(
        conc.items(), key=lambda z: -z[1]['menciones'])[:5]) or '-'
    citas = []
    for n in niveles[:3]:
        c = _cita_alrededor(tp, n['precio'])
        if c and c not in citas:
            citas.append(c)
    resumen = {
        'video_id': vid,
        'titulo': meta.get('titulo', '') or f'Video {vid}',
        'url': f'https://www.youtube.com/watch?v={vid}',
        'publicado': meta.get('publicado', ''),
        'duracion_min': meta.get('duracion_min'),
        'fuente': (f'transcript real ({a.get("n_cues", "?")} cues) + '
                   f'analisis {vid}_analisis.json (textual, sin vision)'),
        'sesgo': (f'Referencia textual. Niveles citados: {lo:,} - {hi:,}. '
                  f'Lectura del texto, no prediccion. PAPER_ONLY.'),
        'tesis': (f'CreceTrader analiza el mercado. Instrumentos: {top_inst}. '
                  f'Timeframes: {top_tmp}. Conceptos: {top_conc}. '
                  f'Niveles mas citados: ' +
                  ', '.join(f"{n['precio']:,} ({n['menciones']})" for n in niveles[:5]) + '.'),
        'niveles': niveles,
        'escenarios': [
            {'nombre': 'Rango / consenso del video', 'probabilidad': 'referencia',
             'detalle': f'Zona entre {lo:,} y {hi:,} segun los niveles mencionados.'},
            {'nombre': 'Ruptura hacia arriba', 'probabilidad': 'vigilada',
             'detalle': f'Superar {hi:,} cambia el contexto.'},
            {'nombre': 'Ruptura hacia abajo', 'probabilidad': 'riesgo',
             'detalle': f'Ceder {lo:,} abre referencia bajista.'},
        ],
        'macro': [f'Instrumentos: {top_inst}.', f'Timeframes: {top_tmp}.', f'Conceptos: {top_conc}.'],
        'frases_clave': citas[:3],
        'conexion_estrategia': ('Referencia del video (textual). No cambia la cartera '
                                'automaticamente. PAPER_ONLY.'),
        'veredicto': 'Referencia del video - no es senal operativa automatizada. PAPER_ONLY.',
        'analizado_at': now_iso(),
        'procedencia': 'extraccion textual de la transcripcion (sin vision)',
    }
    ANAL.mkdir(parents=True, exist_ok=True)
    _tmp = ANAL / 'resumen_video.json.tmp'
    _tmp.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding='utf-8')
    _tmp.replace(ANAL / 'resumen_video.json')
    return True


def _ya_actualizado(vid: str) -> bool:
    try:
        import store as S
        c = S.conectar()
        en_db = c.execute('SELECT 1 FROM videos WHERE video_id=?', (vid,)).fetchone() is not None
        c.close()
        rv = json.loads((ANAL / 'resumen_video.json').read_text(encoding='utf-8')) if (ANAL / 'resumen_video.json').exists() else {}
        inf = json.loads((DATOS / 'informe_hoy.json').read_text(encoding='utf-8')) if (DATOS / 'informe_hoy.json').exists() else {}
        return en_db and rv.get('video_id') == vid and inf.get('video_id') == vid
    except Exception:  # noqa: BLE001
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', default='', help='video especifico (prueba)')
    ap.add_argument('--force', action='store_true', help='reprocesa aunque este al dia')
    a = ap.parse_args()

    if a.id:
        meta = _yt_meta(a.id) or {'video_id': a.id}
    else:
        meta = latest_video()
    if not meta or not meta.get('video_id'):
        print('no hay video nuevo / no se pudo obtener el canal (se mantiene el dashboard actual)')
        return 0
    vid = meta['video_id']
    print(f'video mas reciente: {vid} | {meta.get("titulo", "")[:70]}')

    if _ya_actualizado(vid) and not a.force:
        print('ya al dia (E1 + informe + dashboard apuntan a este video). Nada que hacer.')
        return 0

    tp = ensure_transcript(vid)
    if tp is None:
        print(f'ERROR: no hay transcripcion para {vid}; se mantiene el dashboard actual.')
        return 0
    try:
        n_cues = len(json.loads(tp.read_text(encoding='utf-8')).get('segments', []))
    except Exception:  # noqa: BLE001
        n_cues = '?'
    print(f'transcript: {tp} ({n_cues} cues)')

    if not importar_a_e1(vid, tp, meta):
        print(f'ERROR: no se pudo importar {vid} a E1.')
        return 1
    _en_registro(vid, meta, tp)
    if not analizar(vid):
        print(f'ERROR: analizar_video fallo para {vid}.')
        return 1
    extraer_claims()
    if not generar_resumen(vid, meta, tp):
        print(f'ERROR: no se pudo generar resumen para {vid}.')
        return 1
    _run([sys.executable, str(PILOT / 'scripts' / 'informe_dia.py')], timeout=300)
    _run([sys.executable, str(PILOT / 'scripts' / 'analisis_dia.py')], timeout=120)
    _run([sys.executable, str(PILOT / 'scripts' / 'generar_dashboard_v6.py')], timeout=300)

    inf = json.loads((DATOS / 'informe_hoy.json').read_text(encoding='utf-8')) if (DATOS / 'informe_hoy.json').exists() else {}
    ana_path = DATOS / 'analisis_dia.json'
    ana = json.loads(ana_path.read_text(encoding='utf-8')) if ana_path.exists() else {}
    print(f'OK: {vid} importado+analizado+claims. informe -> {inf.get("video_id")} '
          f'| niveles {len(inf.get("niveles_top") or [])} | precio_ref {inf.get("precio_referencia")}')
    print(f'análisis -> {ana.get("estado")} | fuente {ana.get("fuente")} | '
          f'niveles {ana.get("n_niveles")} | +{ana.get("arriba")}/-{ana.get("abajo")}')
    print('dashboard regenerado. PAPER_ONLY (referencia del canal, no operacion).')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f'ERROR inesperado (se mantiene el dashboard anterior): {e}', file=sys.stderr)
        sys.exit(0)
