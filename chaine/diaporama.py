"""Le Short YouTube d'un carrousel (fondateur, 15/12/2026 : « publier à chaque fois sur les 4 réseaux ») : les slides du carrousel montées en
vidéo verticale de 1080 x 1920, la voix Fenrir (Google Chirp 3 HD, gratuite) qui lit le titre de chaque slide, un fondu entre les slides.
YouTube refuse un Short sans son : la voix n'est pas facultative. Chaque slide dure la phrase qu'elle porte, 3,2 s au moins."""
import os, subprocess
from commun import sans_tirets
from google_tts import synthetiser_phrases

VOIX, VITESSE = 'Fenrir', 1.05   # validées par le fondateur le 04/12/2026
MINI = 3.2                       # secondes qu'une slide reste à l'écran au moins
FIN = 0.8                        # secondes de silence après la dernière phrase
FONDU = 0.25


def textes_lus(jour, habit):
    """Un texte par image du carrousel, dans l'ordre : le titre de la couverture, la phrase de chaque actu, l'invitation de la slide Flit."""
    titre = ' '.join(m['t'].strip() for m in habit['titre'] if m.get('t')).strip()
    textes = [titre[:1].upper() + titre[1:]] + [a['phrase'] for a in jour['actus']]
    textes.append(f"Tape « {habit['sujet_flit']} » dans Flit, et joue seul ou en soirée quiz avec tes amis.")
    return [sans_tirets(t) for t in textes]


def durees(minutage):
    """La durée de chaque slide : de sa phrase à la suivante (voix et pause), 3,2 s au moins ; la dernière garde un court silence."""
    d = []
    for k, m in enumerate(minutage):
        fin = minutage[k + 1]['debut'] if k + 1 < len(minutage) else m['fin'] + FIN
        d.append(max(MINI, fin - m['debut']))
    return d


def assembler(images, voix, minutage, sortie):
    """Images et voix en un seul passage ffmpeg. Chaque phrase est recoupée dans la voix puis posée à l'instant où SA slide apparaît :
    une slide gardée 3,2 s pour une phrase de 2 s ne décale pas les suivantes."""
    d = durees(minutage)
    n = len(images)
    debuts = [sum(d[:k]) for k in range(n)]
    entrees = []
    for img, dur in zip(images, d):
        entrees += ['-loop', '1', '-framerate', '30', '-t', f'{dur:.3f}', '-i', img]
    entrees += ['-i', voix]
    f = []
    for k in range(n):
        f.append(f'[{k}:v]split=2[a{k}][b{k}];[a{k}]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:5[bg{k}];'
                 f'[b{k}]scale=1080:-2[fg{k}];[bg{k}][fg{k}]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p,'
                 f'fade=t=in:st=0:d={FONDU},fade=t=out:st={d[k] - FONDU:.3f}:d={FONDU}[v{k}]')
    f.append(''.join(f'[v{k}]' for k in range(n)) + f'concat=n={n}:v=1:a=0[v]')
    f.append(f'[{n}:a]asplit={n}' + ''.join(f'[s{k}]' for k in range(n)))
    for k, m in enumerate(minutage):
        ms = int(debuts[k] * 1000)
        f.append(f"[s{k}]atrim=start={m['debut']:.3f}:end={m['fin']:.3f},asetpts=PTS-STARTPTS,adelay={ms}:all=1[x{k}]")
    f.append(''.join(f'[x{k}]' for k in range(n)) + f'amix=inputs={n}:normalize=0:duration=longest,apad,loudnorm=I=-14:TP=-1.5:LRA=9[a]')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *entrees, '-filter_complex', ';'.join(f), '-map', '[v]', '-map', '[a]', '-t', f'{sum(d):.3f}',
                    '-r', '30', '-c:v', 'libx264', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-crf', '21', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100',
                    '-ac', '2', '-movflags', '+faststart', '-map_metadata', '-1', sortie], check=True)
    return sortie


def construire(jour, habit, jpgs, dossier):
    """Le Short du carrousel : la voix, puis le montage. Rend le chemin du mp4."""
    textes = textes_lus(jour, habit)
    if len(textes) != len(jpgs):
        raise RuntimeError(f'{len(jpgs)} slides pour {len(textes)} textes : pas de Short')
    os.makedirs(dossier, exist_ok=True)
    voix = os.path.join(dossier, 'voix.wav')
    minutage = synthetiser_phrases(textes, voix, VOIX, VITESSE)
    return assembler(jpgs, voix, minutage, os.path.join(dossier, 'short.mp4'))
