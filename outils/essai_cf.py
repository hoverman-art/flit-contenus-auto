"""Essai du modèle d'image gratuit (Cloudflare, FLUX.2 klein 4B). Trois images au plus : le quota gratuit du jour est partagé."""
import base64, json, os, time, urllib.request, uuid
P = json.load(open('outils/scenes.json'))
U = f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CLOUDFLARE_ACCOUNT_ID'].strip()}/ai/run/@cf/black-forest-labs/flux-2-klein-4b"
os.makedirs('sortie', exist_ok=True)
for nom, texte in list(P.items())[:3]:
    b = uuid.uuid4().hex
    corps = ''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in dict(prompt=texte, width=1088, height=1920, seed=7).items()) + f'--{b}--\r\n'
    r = urllib.request.Request(U, corps.encode(), {'Content-Type': f'multipart/form-data; boundary={b}', 'Authorization': 'Bearer ' + os.environ['CLOUDFLARE_AI_TOKEN'].strip()})
    t = time.time()
    try:
        d = json.load(urllib.request.urlopen(r, timeout=180))
    except urllib.error.HTTPError as e:
        print(nom, 'refus', e.code, e.read()[:300]); break
    open(f'sortie/cf-{nom}.jpg', 'wb').write(base64.b64decode(d['result']['image']))
    print(nom, round(time.time() - t, 1), 's', d['result'].get('usage') or d.get('usage'))
