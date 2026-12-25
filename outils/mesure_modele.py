"""Mesure d'un modèle de texte sur une machine GitHub : temps de lecture, temps d'écriture, et ce qu'il écrit. Usage : mesure_modele.py port"""
import json, re, sys, time, urllib.parse, urllib.request
P = sys.argv[1]
def wiki(l, t):
    u = f'https://{l}.wikipedia.org/w/api.php?' + urllib.parse.urlencode(dict(action='query', prop='extracts', explaintext=1, redirects=1, titles=t, format='json', formatversion=2))
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'documentary-research/1.0'}), timeout=60).read())['query']['pages'][0].get('extract', '')
src = '\n\n'.join(f'[{k + 1}] {t}\n' + wiki('fr', t)[:4200] for k, t in enumerate(('Jour de l\'an', 'Édit de Roussillon', '1er janvier')))
prompt = f"""{src}

Écris, d'après ces trois textes SEULEMENT, le texte lu d'une vidéo de 50 secondes en français : « Pourquoi l'année commence le 1er janvier ? ».
90 à 130 mots, phrases courtes, mots de tous les jours, dans l'ordre du temps, une idée par phrase, réponse complète en une phrase à la fin.
Pour chaque phrase, donne l'extrait recopié MOT POUR MOT du texte qui la prouve, et le numéro du texte.
JSON : {{"phrases": [{{"dit": "...", "extrait": "...", "texte": 1}}]}}"""
corps = {'messages': [{'role': 'user', 'content': prompt}], 'max_tokens': 2500, 'temperature': .4, 'chat_template_kwargs': {'enable_thinking': False}, 'response_format': {'type': 'json_object'}}
t = time.time()
r = json.loads(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{P}/v1/chat/completions', data=json.dumps(corps).encode(), headers={'Content-Type': 'application/json'}), timeout=3000).read())
print('DUREE', round(time.time() - t), 's', json.dumps(r.get('timings')))
txt = r['choices'][0]['message']['content']; print(txt)
net = lambda s: re.sub(r'\W+', ' ', s.lower()).strip()
try:
    d = json.loads(txt)['phrases']; print('MOTS', sum(len(p['dit'].split()) for p in d), 'EXTRAITS JUSTES', sum(net(p['extrait']) in net(src) for p in d), '/', len(d))
except Exception as x: print('JSON', x)
