"""Le modèle du robot des documentaires : Gemma 4 26B, calculé sur la machine GitHub elle même (llama.cpp), donc sans quota ni clé.
Mesuré le 25/12/2026 sur ubuntu-24.04 (4 cœurs, 16 Go) : 94 s de téléchargement, 33 jetons lus et 4 jetons écrits par seconde ; le même
modèle que celui de la chaîne chez Cloudflare. Écrire un documentaire lit 60 000 à 100 000 jetons : chez Cloudflare, ce serait tout le
plafond du jour, pris au carrousel et à la vidéo du dimanche. Cloudflare (commun.ia) reste le repli, si le serveur local ne répond pas."""
import base64, json, os, subprocess, time, urllib.request
import commun
from commun import log

URL = os.environ.get('FLIT_LLAMA', 'http://127.0.0.1:8080')
MESURES = {'appels': 0, 'secondes': 0.0, 'lus': 0, 'ecrits': 0}


def local():
    try: return urllib.request.urlopen(URL + '/health', timeout=4).status == 200
    except Exception: return False


def demander(prompt, schema=None, images=None, temperature=.4, sortie=2600, essais=2, cle_liste=None, brut=False):
    """Un objet JSON (ou le texte tel quel avec `brut` : moitié moins de jetons, donc deux fois plus vite). `schema` : le schéma JSON imposé pendant l'écriture (le modèle local ne peut pas en sortir)."""
    if not local():
        if os.environ.get('FLIT_LLAMA'): raise RuntimeError('le modèle local ne répond plus')
        if brut: return commun.ia(prompt + '\n\nRéponds en JSON : {"texte": "ces lignes, séparées par \\n"}', temperature=temperature, sortie=sortie)['texte']
        return commun.ia(prompt, images=images, temperature=temperature, cle_liste=cle_liste, sortie=sortie)
    contenu = [{'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + base64.b64encode(i).decode()}} for i in images or []] + [{'type': 'text', 'text': prompt}] if images else prompt
    corps = {'messages': [{'role': 'user', 'content': contenu}], 'max_tokens': sortie, 'temperature': temperature, 'chat_template_kwargs': {'enable_thinking': False}, 'cache_prompt': True,
             'response_format': {'type': 'json_schema', 'json_schema': {'name': 'r', 'strict': True, 'schema': schema}} if schema else {'type': 'json_object'}}
    if brut: corps.pop('response_format')
    for k in range(essais):
        t = time.time()
        r = json.loads(urllib.request.urlopen(urllib.request.Request(URL + '/v1/chat/completions', data=json.dumps(corps).encode(), headers={'Content-Type': 'application/json'}), timeout=2400).read())
        m = r.get('timings') or {}
        MESURES['appels'] += 1; MESURES['secondes'] += time.time() - t; MESURES['lus'] += m.get('prompt_n', 0); MESURES['ecrits'] += m.get('predicted_n', 0)
        texte = r['choices'][0]['message'].get('content') or ''
        log(f"  modèle : {time.time() - t:.0f} s, {m.get('prompt_n')} jetons lus, {m.get('predicted_n')} écrits ({m.get('prompt_per_second') or 0:.0f} et {m.get('predicted_per_second') or 0:.1f} par seconde)")
        if brut: return texte
        try:
            v = commun.lire_json(texte)
            return {cle_liste: v} if isinstance(v, list) and cle_liste else v
        except ValueError:
            log('  réponse illisible :', texte[:160]); corps['temperature'] = max(.1, temperature - .2); corps['max_tokens'] = sortie + 1200
    raise commun.Attendu('le modèle n’a pas rendu d’objet lisible')


def objet(**champs):
    """Un schéma JSON court : objet(a='texte', b=['texte'], c='entier')."""
    def s(v):
        if isinstance(v, dict): return v
        if isinstance(v, list): return {'type': 'array', 'items': s(v[0]), **(v[1] if len(v) > 1 else {})}
        if isinstance(v, tuple): return {'type': 'string', 'enum': list(v)}
        return {'type': {'texte': 'string', 'entier': 'integer', 'vrai': 'boolean'}[v]}
    return {'type': 'object', 'properties': {k: s(v) for k, v in champs.items()}, 'required': list(champs), 'additionalProperties': False}
