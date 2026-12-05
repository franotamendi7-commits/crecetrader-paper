import json

# Read transcript of new video
d = json.load(open('/Users/franciscootamendi/YouTubeTradingAgent/data_new/subONxt5iag_transcript.json'))
segs = d['segments']
full = ' '.join(s['text'] for s in segs)
print('LENGTH CHARS:', len(full))
print('--- first 1400 chars ---')
print(full[:1400])
print('--- last 600 chars ---')
print(full[-600:])
print('--- duracion (s / min) ---')
max_end = max(s['end'] for s in seggs)
print(max_end, 's = %.1f min' % (max_end/60))
