"""La voix des vidéos Flit : Google Cloud Text-to-Speech, voix Chirp 3 HD, dans son offre GRATUITE (1 million de caractères par
mois). Remplace gemini_tts.py : la voix Gemini est payante, le fondateur l'a retirée le 04/12/2026.

Usage : python3 -I google_tts.py script.txt sortie.wav [voix] [vitesse]
  voix    : nom court ou complet (fr-FR-Chirp3-HD-Fenrir). VALIDÉES par le fondateur le 04/12/2026 : Fenrir (par défaut, vitesse
            1.05) et Aoede (la voix de la soirée quiz, vitesse 1.0). Charon : trop grave.
  vitesse : 1.05 par défaut (0.25 à 2.0)
Le texte est dit PHRASE PAR PHRASE : chaque morceau donne sa durée exacte, écrite dans sortie.minutage.json
({debut, fin, phrase} en secondes). Les sous titres se calent dessus, sans Whisper. Les lignes qui commencent par « # » sont ignorées.
La clé est lue dans GOOGLE_TTS_CLE (secret du dépôt) ou ~/flit-google-tts-cle.txt, et n'est jamais affichée.
"""
import base64, json, os, re, subprocess, sys, tempfile, urllib.error, urllib.request

PAUSE = 0.15  # secondes de silence entre deux phrases


def voix_complete(nom):
    return nom if nom.startswith('fr-FR-') else f'fr-FR-Chirp3-HD-{nom}'


def dire(texte, voix, vitesse, cle):
    corps = {'input': {'text': texte}, 'voice': {'languageCode': 'fr-FR', 'name': voix},
             'audioConfig': {'audioEncoding': 'LINEAR16', 'sampleRateHertz': 24000, 'speakingRate': vitesse}}
    r = urllib.request.Request('https://texttospeech.googleapis.com/v1/text:synthesize', data=json.dumps(corps).encode(),
                               headers={'X-Goog-Api-Key': cle, 'Content-Type': 'application/json'})
    try:
        return base64.b64decode(json.loads(urllib.request.urlopen(r, timeout=60).read())['audioContent'])
    except urllib.error.HTTPError as e:
        sys.exit(f'refus de Google ({e.code}) : {e.read()[:300].decode(errors="replace")}')


def duree(f):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)


def morceaux_de_voix(f, d, seuil='-38dB', pause=0.12):
    """Les morceaux de voix d'une phrase entre deux pauses (une virgule, deux points) : [(début, fin)] en secondes depuis son début.
    Le montage cale dessus le moment où chaque mot est dit (gabarit_video.temps_des_mots)."""
    journal = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-af', f'silencedetect=noise={seuil}:d={pause}', '-f', 'null', '-'],
                             capture_output=True, text=True).stderr
    silences = [(float(a), float(b)) for a, b in zip(re.findall(r'silence_start: ([\d.]+)', journal), re.findall(r'silence_end: ([\d.]+)', journal))]
    if len(re.findall(r'silence_start', journal)) > len(silences):  # un silence qui court jusqu'à la fin du fichier
        silences.append((float(re.findall(r'silence_start: ([\d.]+)', journal)[-1]), d))
    segments, t = [], 0.0
    for a, b in silences:
        if a - t > 0.08:
            segments.append((round(t, 3), round(a, 3)))
        t = b
    if d - t > 0.08:
        segments.append((round(t, 3), round(d, 3)))
    return segments


def synthetiser(texte, sortie, voix='Fenrir', vitesse=1.05):
    lignes = ' '.join(l for l in texte.splitlines() if not l.lstrip().startswith('#'))
    return synthetiser_phrases([p.strip() for p in re.split(r'(?<=[.?!…])\s+', lignes) if p.strip()], sortie, voix, vitesse)


def synthetiser_phrases(phrases, sortie, voix='Fenrir', vitesse=1.05):
    cle = os.environ.get('GOOGLE_TTS_CLE', '').strip() or open(os.path.expanduser('~/flit-google-tts-cle.txt')).read().strip()
    voix = voix_complete(voix)
    tmp = tempfile.mkdtemp(prefix='flit-tts-')
    silence = os.path.join(tmp, 'silence.wav')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', str(PAUSE), silence], check=True)
    t, minutage, liste = 0.0, [], []
    for k, p in enumerate(phrases):
        f = os.path.join(tmp, f'p{k:03d}.wav')
        open(f, 'wb').write(dire(p, voix, vitesse, cle))
        d = duree(f)
        segments = [[round(t + a, 3), round(t + b, 3)] for a, b in morceaux_de_voix(f, d)]
        minutage.append({'debut': round(t, 3), 'fin': round(t + d, 3), 'phrase': p, 'segments': segments})
        liste += [f, silence]
        t += d + PAUSE
    with open(os.path.join(tmp, 'liste.txt'), 'w') as l:
        l.writelines(f"file '{f}'\n" for f in liste[:-1])
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', os.path.join(tmp, 'liste.txt'), '-ar', '24000', '-ac', '1', sortie], check=True)
    base = os.path.splitext(sortie)[0]
    json.dump({'voix': voix, 'vitesse': vitesse, 'caracteres': sum(len(p) for p in phrases), 'phrases': minutage},
              open(base + '.minutage.json', 'w'), ensure_ascii=False, indent=1)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    return minutage


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    m = synthetiser(open(sys.argv[1]).read(), sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'Fenrir', float(sys.argv[4]) if len(sys.argv) > 4 else 1.05)
    print(len(m), 'phrases,', round(m[-1]['fin'], 1), 's')
