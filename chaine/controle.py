"""La vidéo FINIE est regardée avant l'envoi (fondateur, 06/12/2026 : « analyser les vidéos en direct avant de les poster »).

Deux contrôles, et seul le premier peut arrêter la publication :
1. MESURÉ par ffmpeg : un écran noir d'une seconde ou plus, une voix muette au milieu de la vidéo, une vidéo sans son. Essai du 06/12
   sur la vidéo de la Fête des Lumières abîmée exprès (3 s de noir, voix coupée à 15 s) : gemini-3.1-flash-lite n'a vu NI l'un NI
   l'autre, et il a signalé à la place un défaut que la vidéo intacte avait déjà. Un avis de modèle ne bloque donc rien.
2. L'AVIS de Gemini (accroche des 2 premières secondes, note, lisibilité, conseils) : il va au rapport du jour, pour le fondateur.

Gemini CLI n'est pas utilisé : il choisit lui même ses modèles, dont ceux de l'app, et passerait outre l'espacement des appels qui
protège la clé gratuite. La chaîne passe par sa propre fonction gemini() (gemini-3.1-flash-lite seulement : Gemma ne lit pas la vidéo)."""
import os, re, subprocess, tempfile
from commun import gemini, log

NOIR_MAXI = 1.0       # secondes d'image noire tolérées d'affilée
SILENCE_MAXI = 1.5    # secondes muettes tolérées entre deux phrases
FIN_MUETTE = 5.0      # la scène de fin (castor, appel à jouer) n'a pas de voix : un silence qui commence dans ces secondes est voulu


def mesurer(mp4):
    """Défauts mesurés, sans modèle : [{'type', 'instant', 'detail'}]."""
    sonde = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type', '-of', 'compact', mp4],
                           capture_output=True, text=True, check=True).stdout
    duree = float(re.search(r'duration=([\d.]+)', sonde).group(1))
    if 'codec_type=audio' not in sonde:
        return [{'type': 'sans_son', 'instant': '00:00', 'detail': 'la vidéo n’a aucune piste son'}]
    journal = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', mp4, '-vf', 'blackdetect=d=0.5:pix_th=0.10',
                              '-af', 'silencedetect=noise=-40dB:d=1.0', '-f', 'null', '-'], capture_output=True, text=True).stderr
    defauts = []
    for debut, fin in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', journal):
        if float(fin) - float(debut) >= NOIR_MAXI:
            defauts.append({'type': 'image_noire', 'instant': _mmss(debut), 'detail': f'{float(fin) - float(debut):.1f} s d’image noire'})
    debuts = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', journal)]
    fins = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', journal)]
    for k, debut in enumerate(debuts):
        fin = fins[k] if k < len(fins) else duree
        if fin - debut >= SILENCE_MAXI and debut < duree - FIN_MUETTE:
            defauts.append({'type': 'voix_muette', 'instant': _mmss(debut), 'detail': f'{fin - debut:.1f} s sans voix avant la fin'})
    return defauts


def _mmss(s):
    s = float(s)
    return f'{int(s // 60):02d}:{int(s % 60):02d}'


def copie_legere(mp4):
    """540 px, 15 images par seconde : Gemini échantillonne une image par seconde, inutile d'envoyer 12 Mo."""
    with tempfile.TemporaryDirectory() as d:
        sortie = os.path.join(d, 'leger.mp4')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', mp4, '-vf', 'scale=540:-2', '-r', '15', '-c:v', 'libx264', '-crf', '30',
                        '-preset', 'veryfast', '-c:a', 'aac', '-b:a', '64k', '-ac', '1', sortie], check=True)
        return open(sortie, 'rb').read()


def avis(mp4, textes_ecran, texte_lu, sujet):
    """L'avis de Gemini pour le rapport ; {'erreur': ...} s'il ne répond pas (la vidéo part quand même)."""
    try:
        r = gemini(f"""Tu regardes une vidéo verticale de Flit (une app de quiz) qui va être publiée sur TikTok et Instagram. Sujet : {sujet}.
Texte lu par la voix : {' '.join(texte_lu)}
Textes prévus à l'écran : {' | '.join(t for t in textes_ecran if t)}
1. "accroche" : ce que le spectateur voit et entend pendant les 2 premières secondes ; "note_accroche" : de 1 à 10, sa capacité à arrêter
quelqu'un qui fait défiler son fil.
2. "a_revoir" : les passages difficiles à lire ou à suivre (texte sur un fond chargé, texte trop long, trop rapide, mot mal écrit), chacun
avec son instant mm:ss. Rien d'inventé : une liste vide si tout se lit bien.
3. "conseils" : 3 conseils concrets au plus pour la prochaine vidéo.
JSON : {{"accroche": "...", "note_accroche": 0, "a_revoir": [{{"instant": "mm:ss", "detail": "..."}}], "conseils": ["..."]}}""",
                   video=copie_legere(mp4), temperature=0.1, essais=6)  # 6 essais : 10 min au plus
    except Exception as ex:
        log('avis de Gemini sur la vidéo impossible :', repr(ex)[:200])
        return {'erreur': repr(ex)[:200]}
    note = r.get('note_accroche')
    return {'accroche': str(r.get('accroche', ''))[:300], 'note_accroche': note if isinstance(note, int) and 1 <= note <= 10 else None,
            'a_revoir': [{'instant': str(x.get('instant', ''))[:8], 'detail': str(x.get('detail', ''))[:300]}
                         for x in (r.get('a_revoir') or [])[:5] if isinstance(x, dict)],
            'conseils': [str(c)[:300] for c in (r.get('conseils') or [])[:3]]}


def controler_video(mp4, textes_ecran, texte_lu, sujet):
    """{'bloquants': [défauts mesurés], 'avis': {...}} ; la publication s'arrête si 'bloquants' n'est pas vide."""
    bloquants = mesurer(mp4)
    resultat = {'bloquants': bloquants, 'avis': {} if bloquants else avis(mp4, textes_ecran, texte_lu, sujet)}
    log('contrôle de la vidéo :', resultat)
    return resultat
