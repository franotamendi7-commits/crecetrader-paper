import json
from hermes_tools import terminal

cmd = r"""
cd ~/YouTubeTradingAgent
echo "=== resumen del video (resumen_video.json) ==="
python3 -c "
import json
d=json.load(open('daily_pilot/analisis/resumen_video.json'))
print('video_id:', d.get('video_id'))
print('titulo:', d.get('titulo'))
print('duracion_min:', d.get('duracion_min'))
print('sesgo:', d.get('sesgo'))
print('tesis:', d.get('tesis'))
print('niveles explicitos:', len(d.get('niveles', [])))
"
echo ""
echo "=== panel de video en el dash (local) ==="
grep -c "subONxt5iag" daily_pilot/dashboard/index.html
echo ""
echo "=== estado de los trackers ==="
python3 -c "
import json
print('PAPER:', json.load(open('daily_pilot/datos/tracker_paper.json')).get('resumen'))
print('SCALEIN:', json.load(open('daily_pilot/datos/tracker_scalein.json')).get('resumen'))
print('BOS:', json.load(open('daily_pilot/datos/tracker_bos.json')).get('resumen'))
"
echo ""
echo "=== status del repo (commit/HASH) ==="
git log -1 --format="%h %s"
echo ""
echo "=== status de git (cambios no committeados) ==="
git status --short | head -20
"""
r = terminal(command=cmd, timeout=120)
print(r['output'])
