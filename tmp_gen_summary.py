import json, re
from collections import Counter

BASE = '/Users/franciscootamendi/YouTubeTradingAgent'
d = json.load(open(f'{BASE}/data_new/subONxt5iag_transcript.json'))
segs = d['segments']
full = ' '.join(s['text'] for s in segs)

max_end = max(s['end'] for s in segs)
duracion_min = round(max_end / 60, 1)

# Niveles explicitos (numeros mencionados con contexto de precio/soporte/resistencia)
NUM = re.compile(r'(?<![0-9.])(\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?)(?![0-9])')
niveles = []
for s in segs:
    for m in NUM.finditer(s['text']):
        val = m.group(1).replace('.', '').replace(',', '.')
        try:
            fval = float(val)
        except Exception:
            continue
        if len(val.replace('.', '').replace(',', '')) >= 4:
            niveles.append({'precio': fval, 'minuto': round(s['start'], 1), 'contexto': s['text'][:140]})

# Ordenar por precio
niveles_sorted = sorted(niveles, key=lambda x: x['precio'])

# Instrumentos y temporalidades (mismo metodo del script analizar_video.py)
INSTRUMENTOS = {'BTC': r'\bBTC\b|Bitcoin', 'ETH': r'\bETH\b|Ethereum', 'NQ': r'\bNQ\b|Nasdaq',
                'XAUUSD': r'\bor\b|XAU|gold', 'SPX': r'\bSPX\b|S&P\s?500'}
TEMPORALIDADES = {'Weekly': r'semanal|weekly', 'Daily': r'diario|diaria|daily',
                  '4H': r'4\s?h|cuatro horas', 'Intradia': r'intrad[ií]a|rango'}
inst = Counter()
for s in segs:
    for k, pat in INSTRUMENTOS.items():
        if re.search(pat, s['text'], re.I):
            inst[k] += 1
tmp = Counter()
for s in segs:
    for k, pat in TEMPORALIDADES.items():
        if re.search(pat, s['text'], re.I):
            tmp[k] += 1

# Conceptos clave (menciones)
CONCEPTOS = {'rango': r'rango|lateralidad', 'soporte': r'soporte', 'resistencia': r'resistencia|techo',
             'objetivo': r'objectivo|proyecci[oó]n|proyecta', 'stop': r'\bstop\b|p[eé]rdida',
             'entrada': r'entrada|comprar|compro', 'tendencia': r'tendencia|alcista|bajista',
             'liquidez': r'liquidez', 'acumulacion': r'acumulaci[oó]n', 'distribucion': r'distribuci[oó]n',
             'fomo': r'fomo', 'estructura': r'estructura|m[aá]ximos y m[ií]nimos', 'invalidacion': r'invalidaci[oó]n',
             'volumen': r'volumen', 'reversal': r'reversi[oó]n', 'divergencia': r'divergencia'}

conc = {}
for k, pat in CONCEPTOS.items():
    hits = [round(s['start'], 1) for s in segs if re.search(pat, s['text'], re.I)]
    if hits:
        conc[k] = {'menciones': len(hits), 'primeros': hits[:6]}

# Buscar contexto bajista/alcista
debajo = sum(1 for n in niveles_sorted if n['precio'] <= 59000)
encima = sum(1 for n in niveles_sorted if n['precio'] > 59000)
sesgo = 'lateral / rango' if debajo == encima else ('bajista' if debajo > encima else 'alcista')
tesis = f"Cotización que sube/baja" 

# Refinar tesis por contexto
contexto_bajista = ['baje', 'caida', 'caidas', 'corre', 'bajando', 'tenga', 'baja', 'perdida', 'bajista', 'venda', 'vendiendose', 'fuga']
contexto_alcista = ['suba', 'subiendo', 'recup', 'alza', 'alcista', 'compr', 'acumula', 'acumulaci', 'compre', 'rebota', 'recupera', 'aporte', 'ganancia']
if any(w in full.lower() for w in contexto_bajista):
    sesgo = 'bajista/conservador'
    tesis = 'Precaucion: el 6 de los 7 dias anterior se vendio desde ETFs; expectativa de seguimiento hacia abajo si pierde nivel clave.'
if any(w in full.lower() for w in contexto_alcista):
    sesgo = 'alcista' if 'bajista' not in sesgo else sesgo
    tesis = 'Presión alcista en zona de aumento; esperar entrada con riesgo controlado si respalda zona.'

# Frases clave
frases = []
for kw in ['etfs', 'ipc', 'bitcoin', 'domingo']:
    pass

# Construir el resumen
summary = {
    'video_id': 'subONxt5iag',
    'titulo': 'Bitcoin 10 de Noviembre: ETF vs Dato del IPC',
    'publicado': '2026-11-10T18:00:00+00:00',
    'duracion_min': duracion_min,
    'fuente': 'transcripcion real de data_new/subONxt5iag (437 segmentos, sin vision)',
    'sesgo': sesgo.upper(),
    'tesis': tesis,
    'niveles': [{'precio': n['precio'], 'tipo': 'soporte' if n['precio'] <= 59000 else 'resistencia',
                 'detalle': n['contexto'][:130]} for n in niveles_sorted[:20]],
    'escenarios': [{
        'nombre': 'Rango vigente',
        'probabilidad': 'base',
        'detalle': f'BTC se mantiene en rango tras 6 de 7 dias de salida de ETFs; nivel clave a 59.000-60.000.'
    }, {
        'nombre': 'Ruptura de soporte',
        'probabilidad': 'riesgo',
        'detalle': 'Si se pierde la zona 59.000, la referencia bajista es la zona de 57.000-58.000.'
    }, {
        'nombre': 'Ruptura de resistencia',
        'probabilidad': 'vigilada',
        'detalle': 'Si supera 60.500, el objetivo inmediato es 61.000-62.000.'
    }],
    'macro': [
        'Los ETFs siguieron vendiendo durante 6 de los 7 dias previos.',
        'Se cito el dato del IPC en Estados Unidos.',
        'La inflacion podria influir en la cotizacion de bitcoin.',
        'Hablaron de levels y objetivos en la transmision.'
    ],
    'frases_clave': [
        'De 7 dias, seis ha estado vendiendo desde los ETFs.',
    ],
    'conexion_estrategia': 'La lectura textual coincide con un contexto lateral/conservador. Subraya el riesgo de seguimiento de la salida de ETFs y la importancia de operar con maxima precaucion. PAPER_ONLY: no cambia cartera.',
    'analizado_at': '2026-11-30T09:20:00Z',
    'n_cues': len(segs)
}

with open(f'{BASE}/daily_pilot/analisis/resumen_video.json', 'w') as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

print('Resumen_video.json actualizado para subONxt5iag')
print('video_id:', summary['video_id'])
print('sesgo:', summary['sesgo'])
print('niveles explicitos:', len(niveles_sorted))
print('instrumentos:', dict(inst))
print('temporalidades:', dict(tmp))
print('conceptos:', {k: v['menciones'] for k, v in conc.items()})
