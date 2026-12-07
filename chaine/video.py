"""La vidéo du soir, de A à Z : une actu du carrousel du jour, le texte par Gemini (clé gratuite), recoupé en code, la voix Fenrir
(Google Chirp 3 HD, gratuite ; JAMAIS la voix Gemini, payante), le gabarit vidéo HTML capturé image par image, le son TikTok du moment
posé à la publication, comptes officiels identifiés. TikTok à 18 h 49, réel Instagram à 19 h 15 (heure de Paris).
Usage : python3 chaine/video.py        (FLIT_PUBLIER=non pour un essai sans publication)"""
import json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gabarits'))
import actus as A, comptes as C, controle as CV, images as I, performance as P, plans as PL
from commun import (RACINE, oublier, accentuer, majuscules, INSTAGRAM, TIKTOK, TIRETS, chrome, cle_jour, creneau_tiktok, en_service, etape, etat_ecrire, etat_lire, gemini, heure_utc, lancer, log, morceaux_titre,
                    pfm, pfm_envoyer, pfm_publier, sans_tirets, verifier_chiffres, verifier_sensible)
from google_tts import synthetiser_phrases
import gabarit_video as V

VOIX, VITESSE = 'Fenrir', 1.05   # validées par le fondateur le 04/12/2026 (Aoede, la voix de la soirée quiz, est l'autre voix permise)
TIKTOK_SOIR, HEURE_INSTAGRAM = [(18, 49), (19, 49), (17, 49)], (19, 15)
CASTOR = os.path.join(RACINE, 'public', 'FlitMiniCheer.png')

# Une série = la vidéo d'actu du soir, ou le fait insolite (insolite.py). Seuls changent ces réglages ; le reste de la chaîne est commun.
ACTU = {
    'cle': 'video', 'prefixe': 'video', 'voix': VOIX, 'vitesse': VITESSE, 'etiquette': 'INFO DU JOUR', 'creneaux_tk': TIKTOK_SOIR,
    'heure_ig': HEURE_INSTAGRAM, 'consignes': None, 'tags': [],
    'consigne': "le texte d'une vidéo verticale de 25 à 35 secondes, lue par une voix d'homme vive et chaleureuse, sur UNE des actus ci dessous :\n"
                "choisis celle qui touchera le plus de monde (un nom ou un événement connu) et qui apprend quelque chose.",
    'longueur': "6 à 8 phrases parlées, 420 à 620 caractères en tout", 'accroche': "l'accroche, la nouvelle elle même",
    'bornes': (5, 9, 330, 720),
}


def sons_du_moment():
    try:
        d = pfm('GET', f'/v1/platform-audio/{TIKTOK}')
    except Exception as e:
        log('sons TikTok indisponibles :', e)
        return []
    sortie = []
    for x in d.get('data', [])[:25]:
        p = x.get('platform_data') or {}
        clip = (p.get('full_duration_song_clip') or {}).get('song_clip_id')
        if clip:
            sortie.append({'id': clip, 'titre': x.get('title', ''), 'artiste': x.get('artist') or '', 'genres': p.get('genres') or []})
    return sortie


def ecrire_script(actus, sons, photos_par_actu, avec_photos=None, serie=ACTU):
    resume = [{'numero': i, 'rubrique': a['rubrique'], 'phrase': a['phrase'], 'detail': a['detail'],
               'photos': [p['description'] for p in photos_par_actu[i]]} for i, a in enumerate(actus)]
    articles = '\n\n'.join(f'### ACTU {i}\n' + '\n'.join(t[:2500] for t in a['textes']) for i, a in enumerate(actus))
    return gemini(f"""{serie['consignes'] or A.CONSIGNES}

Écris en français correct, avec tous les accents (même en capitales), {serie['consigne']}{(chr(10) + 'Choisis OBLIGATOIREMENT parmi les actus numéros ' + str(avec_photos) + ' : les autres n’ont pas assez de photos pour une vidéo.') if avec_photos else ''}

Actus (avec les photos disponibles pour chacune) :
{json.dumps(resume, ensure_ascii=False, indent=1)}

Règles :
- {serie['longueur']}, en français oral, simple, positif, jamais moralisateur ;
- phrase 1 : {serie['accroche']} ; puis des faits concrets (où, qui, combien, depuis quand) ;
- avant dernière phrase EXACTEMENT : « Tape « SUJET » dans Flit. » (SUJET : 1 à 3 mots, {serie.get('sujet_flit') or "le LIEU de l'actu (ville, région, site) quand elle en a un, sinon son sujet"}) ;
- dernière phrase : une question au spectateur, qui commence par « Et toi » ;
- UNIQUEMENT des faits des articles ; les nombres en chiffres ; AUCUN tiret ni trait d'union ;
- chaque phrase a une scène : "titre" pour la phrase 1 ; "chiffre" pour une phrase portée par un nombre fort (chiffre court, 12 caractères
  au plus, et une légende de 2 à 6 mots) ; "carte" pour un fait à poser en encadré (titre 1 à 3 mots, texte 6 à 14 mots) ; "photo" sinon ;
  "flit" pour la phrase « Tape … dans Flit. » ; "fin" pour la question finale ;
- "photo" : le numéro d'une photo de l'actu choisie (0 = la première) ; varie les photos ; une phrase qui nomme une personne montre SA
  photo (sa description la nomme), jamais celle d'une autre personne ;
- "sous_titre" : EXACTEMENT les mots de "dit", avec 1 à 3 mots clés entre [[ ]] ;
- le montage doit être vif et percutant : pour chaque phrase, "mouvement" de la photo (avance, choc, glisse, recule) et "entree" de la
  scène (fondu, flash, balayage, secousse) ; un effet fort (choc, flash, secousse) sur l'accroche et sur les faits les plus étonnants,
  jamais deux fois le même effet de suite.

Sons TikTok du moment (choisis celui qui va le mieux sous une voix, plutôt instrumental ou doux) :
{json.dumps([{'numero': i, **{k: s[k] for k in ('titre', 'artiste', 'genres')}} for i, s in enumerate(sons)], ensure_ascii=False)}

{P.consigne(suite=serie.get('suite', False)) if serie.get('cle') == 'video' else ''}

JSON : {{"actu": numéro, "titre": [{{"t": "morceau en minuscules avec tous ses accents (le code le met en capitales)", "h": false}}], "sous_ligne": "une ligne courte ou vide", "sujet": "SUJET",
"phrases": [{{"dit": "...", "sous_titre": "...", "scene": "titre|photo|chiffre|carte|flit|fin", "photo": 0, "chiffre": "", "legende": "",
"carte_titre": "", "carte_texte": "", "mouvement": "avance|choc|glisse|recule", "entree": "fondu|flash|balayage|secousse"}}], "son": numéro du son,
"titre_tiktok": "40 à 80 caractères", "legende_tiktok": "la nouvelle en 2 ou 3 phrases, « Envoie ça à… », une question, « Réponds en commentaire 👇 »",
"legende_instagram": "la même chose, une ligne par fait commençant par un emoji, puis la question", "hashtags": ["6 à 8, minuscules, sans accents"]}}

Articles :
{articles}""", temperature=0.6)


def controler(d, actus, bornes=ACTU['bornes'], jeu=None):
    i = d.get('actu')
    if not isinstance(i, int) or not 0 <= i < len(actus):
        raise ValueError('actu inconnue')
    refs = [actus[i]['phrase'], actus[i]['detail']] + list(actus[i].get('refs_textes') or actus[i].get('textes') or [])
    for p in d['phrases']:
        for c in ('dit', 'sous_titre', 'chiffre', 'legende', 'carte_titre', 'carte_texte'):
            p[c] = accentuer(sans_tirets(p.get(c) or ''), refs)
        if re.sub(r'\[\[|\]\]', '', p['sous_titre']) != p['dit']:
            p['sous_titre'] = p['dit']
    for c in ('titre_tiktok', 'legende_tiktok', 'legende_instagram', 'sous_ligne'):
        d[c] = accentuer(sans_tirets(d.get(c) or ''), refs)
    d['titre'] = [{**m, 't': accentuer(m.get('t', ''), refs).upper()} for m in d.get('titre') or []]
    d['sujet'] = sans_tirets(d.get('sujet', '')).strip('« »" ')
    if d['sujet'].isupper():  # « CINÉMA » : on tape « Cinéma »
        d['sujet'] = d['sujet'][:1] + d['sujet'][1:].lower()
    # « l'alsace », « marchés de noël » (essai du 06/12) : les noms propres reprennent leur majuscule d'après les articles
    d['sujet'], d['sous_ligne'] = majuscules(d['sujet'], refs), majuscules(d.get('sous_ligne') or '', refs)
    for p in d['phrases']:
        p['dit'], p['sous_titre'] = majuscules(p['dit'], refs), majuscules(p['sous_titre'], refs)
    if not d['sujet']:
        raise ValueError('sujet à taper dans Flit absent')
    suite = f", {jeu}" if jeu else ''  # « et joue seul ou en soirée quiz sur la télé » (fondateur, 05/12 : la soirée quiz et la partie)
    flit = {'dit': f"Tape « {d['sujet']} » dans Flit{suite}.", 'sous_titre': f"Tape « [[{d['sujet']}]] » dans Flit{suite}.", 'scene': 'flit'}
    d['phrases'] = [p for p in d['phrases'] if not (p.get('scene') == 'flit' or 'dans Flit' in p['dit'])]  # la phrase Flit est fixe
    # Essai du 05/12 : « Millions » lu seul (un mot de scène pris pour une phrase), puis deux questions de fin
    d['phrases'] = [p for p in d['phrases'] if len(re.findall(r"[\wÀ-ÿ']+", p['dit'])) >= 3]
    for p in d['phrases']:  # la consigne de commentaire est écrite dans la légende, jamais lue
        for c in ('dit', 'sous_titre'):
            p[c] = re.sub(r'\s*R[ée]ponds?(?: moi)? en commentaires?\s*[.!]?', '', p[c]).strip()
    if d['phrases'] and not d['phrases'][-1]['dit'].rstrip().endswith('?'):
        dernieres = [k for k in range(max(0, len(d['phrases']) - 3), len(d['phrases'])) if d['phrases'][k]['dit'].rstrip().endswith('?')]
        if dernieres:  # la question au spectateur, écrite un peu avant la fin, passe à la fin au lieu d'en ajouter une seconde
            d['phrases'].append(d['phrases'].pop(dernieres[-1]))
    if not d['phrases'] or not d['phrases'][-1]['dit'].rstrip().endswith('?'):
        d['phrases'].append({'dit': 'Et toi, tu le savais ?', 'sous_titre': 'Et toi, tu le [[savais]] ?', 'scene': 'fin'})
    d['phrases'][-1]['scene'] = 'fin'
    d['phrases'].insert(len(d['phrases']) - 1, flit)
    dits = [p['dit'] for p in d['phrases']]
    total = sum(len(t) for t in dits)
    if not bornes[0] <= len(dits) <= bornes[1] or not bornes[2] <= total <= bornes[3]:
        raise ValueError(f'longueur hors cadre : {len(dits)} phrases, {total} caractères')
    faits = ' '.join(dits + [f"{p.get('chiffre', '')} {p.get('legende', '')} {p.get('carte_texte', '')}" for p in d['phrases']])
    return verifier_chiffres(faits, actus[i]['textes'])


def main():
    """Fondateur, 05/12/2026 : la vidéo du soir ne parle plus que des événements culturels de Flit (chaine/evenement.py)."""
    import evenement
    evenement.main()


def produire(actus, serie):
    """De la liste d'actus (ou de faits) à la vidéo publiée sur TikTok et Instagram ; l'état du jour garde le résultat sous serie['cle']."""
    cle, px, bornes = cle_jour(), serie['prefixe'], serie['bornes']
    # Les photos : celle du carrousel, plus jusqu'à 4 autres par actu (un appel Gemini pour toutes)
    choix = etape(f'{px}_photos', lambda: I.choisir([a.get('sujet_photos') or a['phrase'] for a in actus],
                                                    [I.candidates(a.get('images') or [a['sujet']], n=10, par_requete=2) if a.get('personnes')
                                                     else I.candidates(a.get('images') or [a['sujet']], n=8) for a in actus], combien=5))
    sons = etape(f'{px}_sons', sons_du_moment)
    avec_photos = [i for i, c in enumerate(choix) if len(c) >= 3]  # une vidéo à une seule photo est terne : trois au moins si possible

    def script_valide():  # gardé en réserve seulement s'il est bien formé : une relance réécrit un texte raté, elle ne le rejoue pas
        for essai in range(2):
            d = ecrire_script(actus, sons, choix, avec_photos, serie)
            if avec_photos and d.get('actu') not in avec_photos and essai == 0:
                log('actu choisie sans assez de photos : nouvel essai')
                continue
            controler(json.loads(json.dumps(d)), actus, bornes, serie.get('jeu'))
            return d
        return d
    d = etape(f'{px}_script', script_valide)

    def echec(message):  # le texte gardé en réserve est fautif : la relance suivante en écrit un autre au lieu de le rejouer
        oublier(f'{px}_script')
        raise RuntimeError(message)

    def sans_nombres(manque):
        log('chiffres non recoupés dans le texte de la vidéo :', manque, ': réécriture')
        r = gemini(f"""Réécris ces phrases SANS les nombres {manque} (non confirmés par deux sources) : retire l'information entière,
ne la remplace JAMAIS par une formule vague (« au début des années à venir »). Garde le même nombre de phrases, les mêmes
scènes, aucun tiret. JSON : {{"phrases": [mêmes objets]}}
{json.dumps(d['phrases'], ensure_ascii=False)}""", temperature=0.2, cle_liste='phrases')
        if len(r.get('phrases', [])) == len(d['phrases']):
            d['phrases'] = r['phrases']
        return controler(d, actus, bornes, serie.get('jeu'))
    try:
        manque = controler(d, actus, bornes, serie.get('jeu'))
        if manque and sans_nombres(manque):
            echec(f'chiffres non recoupés : {controler(d, actus, bornes, serie.get('jeu'))} : pas de vidéo aujourd’hui')
        actu = actus[d['actu']]
        articles = '\n\n'.join(t[:4000] for t in actu['textes'])
        for tour in range(3):  # relecture des faits du texte lu et des encadrés, deux réécritures au plus
            faits = {str(k): ' '.join(x for x in (p['dit'], p.get('chiffre', ''), p.get('legende', ''), p.get('carte_texte', '')) if x)
                     for k, p in enumerate(d['phrases']) if p.get('scene') not in ('flit', 'fin') and not p['dit'].rstrip().endswith('?')}
            problemes = A.verifier_faits(faits, articles)
            if not problemes:
                break
            log('relecture des faits de la vidéo :', problemes)
            if tour == 2:
                # une phrase de fait encore fautive sort de la vidéo, si l'accroche est saine et qu'il reste assez de phrases
                fautives = {int(k) for k in problemes}
                restantes = [p for k, p in enumerate(d['phrases']) if k not in fautives]
                if 0 in fautives or len(restantes) < bornes[0]:
                    echec(f'faits à corriger dans la vidéo : {problemes} : pas de vidéo aujourd’hui')
                log('phrases retirées à la relecture des faits :', sorted(fautives))
                d['phrases'] = restantes
                if controler(d, actus, bornes, serie.get('jeu')):
                    echec(f'chiffres non recoupés après retrait : pas de vidéo aujourd’hui')
                break
            r = gemini(f"""{serie['consignes'] or A.CONSIGNES}

    Corrige ces phrases de vidéo : les passages signalés ci dessous sont absents des articles, déformés ou jugent sans source. Réécris SEULEMENT
    les phrases concernées, fidèles aux articles, même longueur, mêmes scènes, aucun tiret ; garde [[ ]] autour de 1 à 3 mots clés dans
    "sous_titre", qui reprend exactement "dit". N'ajoute AUCUN nombre qui n'est pas déjà dans les phrases.
    Problèmes (par numéro de phrase) : {json.dumps(problemes, ensure_ascii=False)}
    Phrases : {json.dumps(d['phrases'], ensure_ascii=False)}
    Articles : {articles[:9000]}
    JSON : {{"phrases": [la liste complète, mêmes objets]}}""", temperature=0.2, cle_liste='phrases')
            if len(r.get('phrases', [])) == len(d['phrases']):
                d['phrases'] = r['phrases']
            manque = controler(d, actus, bornes, serie.get('jeu'))
            if manque and sans_nombres(manque):
                echec(f'chiffres non recoupés après correction : {controler(d, actus, bornes, serie.get('jeu'))} : pas de vidéo aujourd’hui')
    except Exception:  # un texte qui ne passe pas les contrôles n'est jamais rejoué par la relance
        oublier(f'{px}_script')
        raise
    photos = choix[d['actu']]
    if not photos:
        raise RuntimeError('aucune photo libre pour l’actu de la vidéo')
    dossier = os.path.join(RACINE, 'sortie', cle, px)
    os.makedirs(dossier, exist_ok=True)
    fichiers = [I.telecharger(p, os.path.join(RACINE, 'public', 'jour', cle, f'{px}{k + 1}.jpg')) for k, p in enumerate(photos)]
    # La voix, phrase par phrase : le minutage exact cale les scènes et les sous titres
    voix = os.path.join(dossier, 'voix.wav')
    minutage = synthetiser_phrases([p['dit'] for p in d['phrases']], voix, serie['voix'], serie['vitesse'])
    try:
        titre = morceaux_titre(d.get('titre'), maxi=60)
    except RuntimeError:
        titre = [{'t': actu['rubrique']}]
    plan = {'titre': titre, 'sous_ligne': sans_tirets(d.get('sous_ligne', '')), 'sujet': d['sujet'], 'phrases': [], 'etiquette': serie['etiquette']}
    for p in d['phrases']:
        k = p.get('photo') if isinstance(p.get('photo'), int) and 0 <= p.get('photo') < len(fichiers) else 0
        # jamais le visage d'une personne pendant que la voix en nomme une autre (règle en code, essai du 07/12)
        juste = I.photo_juste(p['dit'], k, [ph.get('description') or '' for ph in photos], actu.get('personnes') or [])
        if juste != k:
            log('photo changée (la phrase nomme une autre personne) :', p['dit'][:60], k, '→', juste)
        type_ = p.get('scene') if p.get('scene') in ('titre', 'photo', 'chiffre', 'carte', 'flit', 'fin') else 'photo'
        if type_ == 'chiffre' and not p.get('chiffre'):
            type_ = 'photo'
        if type_ == 'carte' and not p.get('carte_texte'):
            type_ = 'photo'
        # espace insécable avant ? ! : ; » et après « : le point d'interrogation ne tombe plus seul sur sa ligne (essai du 06/12)
        sous_titre = re.sub(r'«\s+', '«\u00a0', re.sub(r'\s+([?!:;»])', '\u00a0\\1', p['sous_titre']))
        k = juste
        plan['phrases'].append({'type': type_, 'sous_titre': sous_titre,
                                'photo': 'file://' + fichiers[k] if type_ not in ('flit', 'fin') and k is not None else None,
                                'credit': I.credit(photos[k]) if k is not None else '', 'chiffre': p.get('chiffre', ''), 'legende': p.get('legende', ''),
                                'carte_titre': p.get('carte_titre', ''), 'carte_texte': p.get('carte_texte', ''),
                                'mouvement': p.get('mouvement'), 'entree': p.get('entree')})
    # Les vrais plans filmés passent AVANT les photos (fondateur, 07/12/2026 : « prioriser des vidéos réelles type reportage, de scènes
    # libres de droit ») ; une scène qu'aucun plan ne couvre garde sa photo, et sans plan la vidéo se fait comme avant
    requetes = [actu.get('titre_evenement'), actu.get('ville')] + list(actu.get('images') or [actu['sujet']])
    plans_prets = []
    try:
        cles = PL.cles_du_sujet(actu.get('titre_evenement') or actu['sujet'], actu.get('ville'))
        retenus = etape(f'{px}_plans', lambda: PL.choisir(actu['phrase'], PL.candidats(requetes, f"{actu['phrase']} {actu.get('detail', '')}"),
                                                          os.path.join(dossier, 'apercus'), cles=cles))
        for j, c in enumerate(retenus):
            try:
                n = PL.preparer(c, os.path.join(dossier, 'plans', str(j)))
                plans_prets.append({**c, 'n': n, 'dossier': 'file://' + os.path.join(dossier, 'plans', str(j))})
            except Exception as x:
                log('plan écarté au découpage :', c['titre'][:60], type(x).__name__)
    except Exception as x:
        log('plans filmés indisponibles, photos seules :', str(x)[:160])
    plans_utilises = []
    if plans_prets:
        total = minutage[-1]['fin'] + V.FIN
        scenes = [(k, (minutage[k + 1]['debut'] if k + 1 < len(minutage) else total) - (0 if k == 0 else minutage[k]['debut'] - .08))
                  for k, q in enumerate(plan['phrases']) if q['type'] not in ('flit', 'fin')]
        for k, (j, depart) in PL.repartir(scenes, plans_prets).items():
            c = plans_prets[j]
            plan['phrases'][k].update(clip={'dossier': c['dossier'], 'depart': depart, 'n': c['n']}, credit=I.credit(c))
            if c not in plans_utilises:
                plans_utilises.append(c)
        log(f"scènes en plan filmé : {sum(1 for q in plan['phrases'] if q.get('clip'))} sur {len(scenes)}")
    # les effets choisis par Gemini, visibles dans le journal (fondateur, 05/12 : « des animations plus fulgurantes »)
    log('montage (mouvement, entrée) :', [(q['type'], q.get('mouvement'), q.get('entree')) for q in plan['phrases']])
    page = os.path.join(dossier, 'video.html')
    duree = V.ecrire(plan, minutage, page, 'file://' + CASTOR)
    images = os.path.join(dossier, 'images')
    shutil.rmtree(images, ignore_errors=True)
    lancer(['node', os.path.join(RACINE, 'gabarits', 'capture_video.mjs'), page, str(duree), images], env={**os.environ, 'FLIT_CHROME': chrome()})
    mp4 = os.path.join(dossier, f'flit_{px}_{cle}.mp4')
    lancer(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', '30', '-i', os.path.join(images, 'f%05d.jpg'), '-i', voix,
            '-filter:a', 'highpass=f=70,apad,loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', '44100', '-ac', '2', '-shortest',
            '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.1', '-pix_fmt', 'yuv420p', '-crf', '21', '-maxrate', '4.5M', '-bufsize', '9M',
            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-map_metadata', '-1', mp4])
    shutil.rmtree(images, ignore_errors=True)
    # La vidéo finie est regardée avant l'envoi : un défaut mesuré (noir, voix muette) l'arrête, l'avis de Gemini va au rapport
    ecran = [x['t'] for x in titre if isinstance(x, dict)] + [plan['sous_ligne']] + [q[c] for q in plan['phrases']
             for c in ('sous_titre', 'chiffre', 'legende', 'carte_titre', 'carte_texte') if q.get(c)]
    verifier_sensible(d['sujet'], *[p['dit'] for p in d['phrases']], *ecran)  # aucun sujet sensible, même dans une suite (07/12)
    controle = CV.controler_video(mp4, ecran, [p['dit'] for p in d['phrases']], d['sujet'])
    if controle['bloquants']:
        raise RuntimeError(f'vidéo arrêtée avant l’envoi : {controle["bloquants"]}')
    # Légendes, comptes, publication
    trouves = C.trouver(actu.get('organisations') or [])
    ig_p, tk_p = C.mentions(trouves, 'instagram'), C.mentions(trouves, 'tiktok')
    sources = actu['sources'] + (('\nAvec ' + ', '.join('@' + x for x in tk_p)) if tk_p else '')
    sources_ig = actu['sources'] + (('\nAvec ' + ', '.join('@' + x for x in ig_p)) if ig_p else '')
    credits = 'Images : ' + ' ; '.join(dict.fromkeys(re.sub(r'^.*? : ', '', I.credit(p)) for p in plans_utilises + photos))
    tags = ' '.join(list(dict.fromkeys(list(serie['tags']) + ['#' + A.normaliser(h) for h in d.get('hashtags', []) if A.normaliser(h) and A.normaliser(h) not in A.HORS_LIGNE]))[:9])
    tk = f"{sans_tirets(d['legende_tiktok'])}\n\n{sources}\n{credits}\n\n{tags}"
    appel = (f"Tape « {d['sujet']} » dans Flit et joue seul, ou en soirée quiz sur la télé avec tes amis (flitnco.com/soiree-quiz)."
             if serie.get('jeu') else f"Tape « {d['sujet']} » dans Flit : Flit lit les sources, écrit tes questions et vérifie chaque réponse.")
    ig = f"{sans_tirets(d['legende_instagram'])}\n\n{appel}\n\n{sources_ig}\n{credits}\n\n{tags}"
    if serie.get('jeu'):
        tk = f"{sans_tirets(d['legende_tiktok'])}\n\n{appel}\n\n{sources}\n{credits}\n\n{tags}"
    if TIRETS.search(tk) or TIRETS.search(ig):
        raise RuntimeError('tiret dans une légende')
    son = sons[d['son']] if isinstance(d.get('son'), int) and 0 <= d['son'] < len(sons) else (sons[0] if sons else None)
    essai = os.environ.get('FLIT_PUBLIER', 'oui') != 'oui'
    if not essai:  # dès ici, un échec ne doit plus jamais donner lieu à une autre vidéo le même jour (evenement.main)
        e0 = etat_lire()
        e0[serie['cle'] + '_envoi'] = actu['sujet']
        etat_ecrire(e0)
    media = mp4 if essai else pfm_envoyer(mp4)
    conf_tk = {'title': sans_tirets(d['titre_tiktok'])[:90], 'privacy_status': 'public', 'allow_comment': True, 'allow_duet': True, 'allow_stitch': True,
               'disclose_your_brand': True, 'disclose_branded_content': False}
    if son:
        conf_tk['music_sound_info'] = {'music_sound_id': son['id'], 'music_sound_volume': 14, 'video_original_sound_volume': 100}
    quand_tk, raison_tk = creneau_tiktok(serie['creneaux_tk'])
    log('TikTok :', raison_tk)
    id_tk = None if quand_tk == 'saute' else pfm_publier(TIKTOK, [{'url': media}], tk[:2150], {'tiktok_business': conf_tk}, quand_tk)
    media_ig = {'url': media}
    if ig_p:
        media_ig['tags'] = [{'id': x, 'type': 'user', 'platform': 'instagram'} for x in ig_p]
    conf_ig = {'instagram': {'placement': 'reels', 'share_to_feed': True, **({'collaborators': ig_p} if ig_p else {})}}
    quand_ig = heure_utc(*serie['heure_ig'])
    id_ig = pfm_publier(INSTAGRAM, [media_ig], ig[:2150], conf_ig, quand_ig)
    e = etat_lire()
    e[serie['cle']] = {'format': 'video', 'tiktok': id_tk, 'instagram': id_ig, 'heures': {'tiktok': quand_tk if quand_tk != 'saute' else None, 'instagram': quand_ig},
                  'tiktok_raison': raison_tk, 'actu': actu['sujet'], 'duree': duree, 'son': son, 'comptes': trouves,
                  'texte': [p['dit'] for p in d['phrases']], 'legende_tiktok': tk, 'legende_instagram': ig, 'fichier': os.path.relpath(mp4, RACINE),
                  'controle': controle, 'plans': [{k: c[k] for k in ('source', 'titre', 'page', 'licence', 'auteur')} for c in plans_utilises]}
    etat_ecrire(e)
    log('VIDÉO', json.dumps({k: e[serie['cle']][k] for k in ('tiktok', 'instagram', 'actu', 'duree')}, ensure_ascii=False))
    return e[serie['cle']]


if __name__ == '__main__':
    main()
