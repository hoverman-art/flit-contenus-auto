"""La vidéo montée, de A à Z, sur le modèle de la vidéo de la Lune (02/12/2026) : le jeudi l'info du jour (une découverte recoupée par
deux médias), le dimanche l'événement culturel de Flit (evenement.py). Le texte par Gemma 3 (Cloudflare Workers AI), recoupé en code,
la voix Fenrir (Google Chirp 3 HD, gratuite ; JAMAIS la voix Gemini, payante), le gabarit vidéo HTML (sous titres mot à mot, habillages
sur le mot dit) capturé image par image, le son TikTok du moment posé à la publication, comptes officiels identifiés. TikTok à 18 h 49,
réel Instagram à 19 h 15 (heure de Paris).
Quand rien de tout cela n'est possible, une vidéo de la RÉSERVE sort à la place (reserve.py ; fondateur, 24/12/2026) : voir main.
Usage : python3 chaine/video.py        (FLIT_PUBLIER=non pour un essai sans publication ; FLIT_FORMAT=video_reserve pour la réserve)"""
import datetime, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gabarits'))
import actus as A, comptes as C, controle as CV, images as I, linkedin as L, performance as P, plans as PL, reserve as R, youtube as Y
from passage import SansNouvelEssai, passage
from commun import (Attendu, RACINE, posts_depuis, quota_epuise, oublier, parti, reseau_voulu, reseaux_voulus, accentuer, en_texte, majuscules, INSTAGRAM, TIKTOK, TIRETS, tenter, au_programme, chrome, cle_jour, creneau_tiktok, en_service, etape, etat_ecrire, etat_lire, historique_ajouter, ia, heure_utc, lancer, log, morceaux_titre,
                    pfm, pfm_envoyer, pfm_publier, prevu, sans_tirets, verifier_chiffres, verifier_sensible, mots_inconnus)
from google_tts import synthetiser_phrases
import commun
import gabarit_video as V

VOIX, VITESSE = 'Fenrir', 1.05   # validées par le fondateur le 04/12/2026 (Aoede, la voix de la soirée quiz, est l'autre voix permise)
# Un seul post le jour prévu, TikTok à 18 h 49 : la vidéo de la Lune (02/12, 770 vues, le meilleur post du compte) est partie à 18 h 49
TIKTOK_SOIR, HEURE_INSTAGRAM = [(18, 49), (19, 49), (20, 49)], (19, 15)
CASTOR = os.path.join(RACINE, 'public', 'FlitMiniCheer.png')

# Le montage, sur le modèle de la vidéo de la Lune (V13). Fondateur, 08/12/2026 : « poster des vidéos montage aussi bien que l'exemple
# sur la Lune qui a fait 28 j'aime ». La forme est commune ; chaque série donne son arc (ACTU['arc'], evenement.SERIE['arc']).
MONTAGE = """La vidéo est un MONTAGE rythmé, sur le modèle de notre meilleure vidéo (les tunnels sous la Lune, 770 vues et 29 j'aime) :
UNE seule histoire racontée comme un mini reportage. Chaque phrase apporte UN fait nouveau, courte (6 à 18 mots), et des HABILLAGES
surgissent à l'écran sur le mot qui les nomme. Le texte de la Lune, phrase par phrase, pour le ton et le rythme (pas pour le sujet) :
« L'info du jour : sous la Lune, il y aurait des tunnels. » ; « Des vrais, plus larges qu'un kilomètre, cachés sous 100 mètres de roche. » ;
« Deux chercheurs de l'université de l'Illinois ont repris les mesures de deux sondes de la NASA, Ebb et Flow. » ; « Elles ont
cartographié la gravité de la Lune : là où le sol est creux, elle faiblit, à peine. » ; « Et ils ont trouvé 4 de ces creux. » ;
« Ce seraient d'anciens tunnels de lave, et c'est une super nouvelle. » ; « À l'intérieur, de futurs astronautes seraient à l'abri des
radiations, des météorites et des écarts de température. » ; « Pour l'instant, ce sont des candidats : il faudra un radar pour
confirmer. » ; « L'étude vient de paraître dans la revue Icarus. »

L'arc de CETTE vidéo, phrase par phrase :
{arc}
puis la phrase « Tape … dans Flit » et la question « Et toi… ».

Les habillages ("habillages" de chaque phrase : 0 à 2, AUCUN sur la phrase 1, la phrase Flit ni la question) :
- "geant" : un chiffre géant ; "texte" 8 caractères au plus (« +1 KM », « 100 M », « 1852 », « X3 ») et "sous" 2 à 4 mots (« de large ») ;
- "carte" : un encadré ; "titre" 1 à 4 mots (qui, quelle étude, le principe, l'origine) et "texte" 4 à 10 mots ;
- "pastilles" : 2 à 4 noms qui tombent l'un après l'autre (personnes, lieux, œuvres, objets que la phrase nomme) ; "items" : [{{"texte":
  22 caractères au plus, "mot": le mot de la phrase qui le fait tomber}}] ;
- "coches" : 2 ou 3 atouts cochés l'un après l'autre ; "items" : [{{"texte": 28 caractères au plus, "mot": ...}}] ;
- "tampon" : 1 à 3 mots en capitales qui résument un fait (« 4 CANDIDATS », « UNE PREMIÈRE », « RECORD BATTU ») ;
{france}"mot" : le mot EXACT de la phrase sur lequel l'habillage surgit, au moment où la voix le dit.
Au moins 5 habillages dans la vidéo, d'au moins 3 types différents. Un habillage ne dit QUE ce que dit sa phrase (les mêmes nombres).
Jamais de publicité : aucune phrase sur une marque, un produit, une collection ou un vêtement à vendre.
La photo de fond : "photo" (numéro) ; pour couper sur une autre photo au milieu d'une phrase, sur un mot : "photo2" (numéro) et
"photo2_mot" (deux fois au plus dans la vidéo, quand la phrase passe d'une chose à une autre)."""

FRANCE_OUI = ("- \"carte_france\" : une carte de France où une épingle se plante sur le lieu, UNE fois, sur la phrase qui nomme la ville "
              "{ville} ; \"texte\" : le nom de la ville, \"mot\" : ce nom dans la phrase ;\n")

# Une série = la vidéo d'actu du jeudi, ou l'événement culturel du dimanche (evenement.py). Seuls changent ces réglages.
ACTU = {
    'cle': 'video', 'prefixe': 'video', 'voix': VOIX, 'vitesse': VITESSE, 'etiquette': 'INFO DU JOUR', 'creneaux_tk': TIKTOK_SOIR,
    'heure_ig': HEURE_INSTAGRAM, 'consignes': None, 'tags': [],
    'consigne': "le texte d'une vidéo verticale de 35 à 50 secondes, lue par une voix d'homme vive et chaleureuse, sur UNE des actus ci "
                "dessous : choisis la DÉCOUVERTE, le record ou l'exploit qui étonnera le plus de monde (comme les tunnels sous la Lune), "
                "qui apprend quelque chose et qu'on peut montrer en photos.",
    'longueur': "9 à 11 phrases parlées (la phrase Flit et la question comprises), 480 à 800 caractères en tout",
    'accroche': "l'accroche, 14 mots au plus, qui commence par « L'info du jour : » et intrigue",
    'arc': "1. l'accroche, 14 mots au plus, qui commence par « L'info du jour : » et intrigue (le mystère, pas encore l'explication) ;\n"
           "2. la relance concrète, portée par un ou deux chiffres qui frappent ;\n"
           "3. et 4. qui (chercheurs, équipe, artiste, ville) et comment (avec quoi, depuis quand) ;\n"
           "5. le résultat, ce qu'on a trouvé ou réussi ;\n"
           "6. pourquoi c'est une bonne nouvelle, ou ce que ça change, avec ses atouts (de quoi faire des coches) ;\n"
           "7. la nuance honnête (ce qui reste à confirmer, une limite), si les textes en donnent une ;\n"
           "8. la source : le média, la revue ou l'institution qui l'annonce.",
    'bornes': (7, 12, 420, 880),
}
# La vidéo de la réserve : même voix, mêmes heures, mais ni l'étiquette, ni les mots de l'actualité (le texte est dans reserve/*.json)
RESERVE = {
    'cle': 'video', 'prefixe': 'video_reserve', 'voix': VOIX, 'vitesse': VITESSE, 'creneaux_tk': TIKTOK_SOIR, 'heure_ig': HEURE_INSTAGRAM, 'tags': [],
    'actu': False,
    'appel': "Tape « {sujet} » dans Flit (iPhone et Android) et joue seul, ou en soirée quiz sur la télé avec tes amis (flitnco.com/soiree-quiz).",
}
# Avant cette heure, un passage raté laisse sa chance à la vidéo du jour (les passages reviennent toutes les heures) ; après, la réserve prend sa
# place. TikTok part à 18 h 49 et LinkedIn à 17 h 30 ; les passages de GitHub arrivent toutes les 20 à 75 minutes l'après midi (17, 20 et
# 24/12/2026) et le montage dure une dizaine de minutes : à partir de 14 h, trois à cinq passages peuvent encore tenir l'heure.
HEURE_RESERVE = (14, 0)
# Après cette heure, une vidéo du jour déjà ratée aujourd'hui ne se retente plus : le temps du passage va à la réserve.
HEURE_RESERVE_SEULE = (16, 30)
TYPES_SCENE = ('titre', 'photo', 'flit', 'fin')
LIMITES = {'geant': {'texte': 9, 'sous': 30}, 'carte': {'titre': 32, 'texte': 72}, 'tampon': {'texte': 18}, 'carte_france': {'texte': 22}}
LIMITES_ITEMS = {'pastilles': (2, 4, 24), 'coches': (2, 3, 30)}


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


def lieu_en_france(a):
    """(lat, lon, ville) de l'actu quand son lieu tombe sur la carte de France du gabarit, sinon None."""
    if a.get('ville') and V.point_sur_la_france(a.get('lat'), a.get('lon')):
        return float(a['lat']), float(a['lon']), a['ville']
    return None


def ecrire_script(actus, sons, photos_par_actu, avec_photos=None, serie=ACTU):
    resume = [{'numero': i, 'rubrique': a['rubrique'], 'phrase': a['phrase'], 'detail': a['detail'], 'ville': (lieu_en_france(a) or (0, 0, None))[2],
               'photos': [p['description'] for p in photos_par_actu[i]]} for i, a in enumerate(actus)]
    articles = '\n\n'.join(f'### ACTU {i}\n' + '\n'.join(t[:2500] for t in a['textes']) for i, a in enumerate(actus))
    villes = [lieu_en_france(a)[2] for a in actus if lieu_en_france(a)]
    france = FRANCE_OUI.format(ville='« ' + ' » ou « '.join(villes) + ' » (champ "ville" de l\'actu)') if villes else ''
    montage = MONTAGE.format(arc=serie['arc'], france=france)
    return ia(f"""{serie['consignes'] or A.CONSIGNES}

Écris en français correct, avec tous les accents (même en capitales), {serie['consigne']}{(chr(10) + 'Choisis OBLIGATOIREMENT parmi les actus numéros ' + str(avec_photos) + ' : les autres n’ont pas assez de photos pour une vidéo.') if avec_photos else ''}

Actus (avec les photos disponibles pour chacune) :
{json.dumps(resume, ensure_ascii=False, indent=1)}

{montage}

Règles :
- {serie['longueur']}, en français oral, simple, positif, jamais moralisateur ;
- phrase 1 : {serie['accroche']} ;
- avant dernière phrase EXACTEMENT : « Tape « SUJET » dans Flit. » (SUJET : 1 à 3 mots, {serie.get('sujet_flit') or "le LIEU de l'actu (ville, région, site) quand elle en a un, sinon son sujet"}) ;
- dernière phrase : une question au spectateur, qui commence par « Et toi » ;
- UNIQUEMENT des faits des articles ; les nombres en chiffres ; AUCUN tiret ni trait d'union ;
- "scene" : "titre" pour la phrase 1, "flit" pour la phrase « Tape … dans Flit. », "fin" pour la question, "photo" pour toutes les autres ;
- "photo" : le numéro d'une photo de l'actu choisie (0 = la première) ; change de photo à chaque phrase quand c'est possible ; une phrase
  qui nomme une personne montre SA photo (sa description la nomme), jamais celle d'une autre personne ;
- "sous_titre" : EXACTEMENT les mots de "dit", avec 1 à 3 mots clés entre [[ ]] ;
- "mouvement" de la photo (avance, choc, glisse, recule) et "entree" de la scène (fondu, flash, balayage, secousse) : un effet fort
  (choc, flash, secousse) sur l'accroche et sur les faits les plus étonnants, jamais deux fois le même effet de suite.

Sons TikTok du moment (choisis celui qui va le mieux sous une voix, plutôt instrumental ou doux) :
{json.dumps([{'numero': i, **{k: s[k] for k in ('titre', 'artiste', 'genres')}} for i, s in enumerate(sons)], ensure_ascii=False)}

{P.consigne(suite=serie.get('suite', False)) if serie.get('cle') == 'video' else ''}

JSON : {{"actu": numéro, "titre": [{{"t": "morceau en minuscules avec tous ses accents (le code le met en capitales)", "h": false}}], "sous_ligne": "une ligne courte ou vide", "sujet": "SUJET",
"phrases": [{{"dit": "...", "sous_titre": "...", "scene": "titre|photo|flit|fin", "photo": 0, "photo2": null, "photo2_mot": "",
"mouvement": "avance|choc|glisse|recule", "entree": "fondu|flash|balayage|secousse",
"habillages": [{{"type": "geant|carte|pastilles|coches|tampon{'|carte_france' if villes else ''}", "mot": "...", "texte": "...", "sous": "", "titre": "", "items": []}}]}}],
"son": numéro du son, "titre_tiktok": "40 à 80 caractères",
"legende_tiktok": "la nouvelle en 2 ou 3 phrases, « Envoie ça à… », une question, « Réponds en commentaire 👇 »",
"legende_instagram": "la même chose, une ligne par fait commençant par un emoji, puis la question", "hashtags": ["6 à 8, minuscules, sans accents"]}}

Articles :
{articles}""", temperature=0.6)


def _texte_court(t, refs, maxi):
    t = accentuer(sans_tirets(en_texte(t)).strip(), refs)
    return t if t and len(t) <= maxi else ''


def habillages_propres(p, refs, france=None):
    """Les habillages d'une phrase, remis dans le cadre du gabarit : types connus, textes courts et sans tiret, deux au plus, aucun sur
    l'accroche, la phrase Flit ni la question. Un habillage hors cadre est retiré, jamais tronqué (un texte coupé dirait autre chose).
    L'ancienne forme (scène « chiffre » ou « carte » d'avant le 08/12) devient un habillage."""
    hs = list(p.get('habillages') or []) if isinstance(p.get('habillages'), list) else []
    if p.get('chiffre'):
        hs.insert(0, {'type': 'geant', 'texte': p['chiffre'], 'sous': p.get('legende', '')})
    if p.get('carte_texte'):
        hs.insert(0, {'type': 'carte', 'titre': p.get('carte_titre', ''), 'texte': p['carte_texte']})
    for c in ('chiffre', 'legende', 'carte_titre', 'carte_texte'):
        p.pop(c, None)
    if p.get('scene') in ('titre', 'flit', 'fin'):
        return []
    sortie = []
    for h in hs:
        if not isinstance(h, dict) or h.get('type') not in V.HABILLAGES:
            continue
        t = h['type']
        propre = {'type': t, 'mot': sans_tirets(en_texte(h.get('mot'))).strip()}
        if t in LIMITES_ITEMS:
            mini, maxi, long = LIMITES_ITEMS[t]
            items = []
            for it in h.get('items') or []:
                it = it if isinstance(it, dict) else {'texte': it}
                texte = _texte_court(it.get('texte'), refs, long)
                if texte:
                    items.append({'texte': texte, 'mot': sans_tirets(en_texte(it.get('mot')) or texte).strip()})
            if not mini <= len(items) <= maxi:
                continue
            propre['items'] = items
        else:
            for c, maxi in LIMITES[t].items():
                propre[c] = _texte_court(h.get(c), refs, maxi)
            if not propre['texte']:
                continue
            if t == 'tampon':
                propre['texte'] = propre['texte'].upper()
            if t == 'carte_france':
                if not france:
                    continue
                propre.update(lat=france[0], lon=france[1], texte=france[2] if len(france[2]) <= 22 else propre['texte'])
        if any(x['type'] == t and t != 'geant' for x in sortie) or (t == 'carte_france' and any(x['type'] == 'carte' for x in sortie)):
            continue  # deux encadrés de même nature se recouvriraient
        sortie.append(propre)
    return sortie[:2]


# « Et Inoxtag lance aussi sa marque de vêtements Skaine ! » (essai GitHub du 08/12) : une phrase de promotion sort de la vidéo. Le verbe
# « marquer » (« ce tunnel marque une première ») n'est pas visé.
PROMO = re.compile(r"\b(?:sa|son|leur|une|nouvelle) (?:propre )?marque\b|\bmarque de\b|\bvêtements?\b|\bcollection (?:de|capsule)\b|"
                   r"\bboutiques?\b|\ben vente\b|\bprécommande|\bcode promo\b|\bpartenariat\b|\bsponsor", re.I)


def _sans_accents(t):
    import unicodedata
    t = unicodedata.normalize('NFKD', re.sub(r"[’'`]", ' ', str(t))).encode('ascii', 'ignore').decode().lower()  # « l’Agence » : deux mots
    return ' ' + re.sub(r'[^a-z0-9]+', ' ', t).strip() + ' '


def organisations_citees(orgs, textes):
    """Les organisations que la vidéo NOMME : seules elles sont invitées en collaboratrices (essai GitHub du 08/12 : The North Face,
    jamais citée, l'aurait été)."""
    lu = _sans_accents(' '.join(t for t in textes if isinstance(t, str)))
    return [o for o in orgs if isinstance(o, str) and o.strip() and _sans_accents(o) in lu]


NOMBRE_DIT = re.compile(r"(?<![\w,.])(\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+(?:,\d+)?)"
                        r"(?:\s*(%|km|kilomètres?|mètres?|millions?|milliards?|tonnes?|degrés|euros?|€)(?![\w]))?", re.I)
UNITES_COURTES = {'%': '%', 'km': 'KM', 'kilomètre': 'KM', 'kilomètres': 'KM', 'mètre': 'M', 'mètres': 'M', '€': '€', 'euro': '€', 'euros': '€'}
MOTS_TAMPON = (('record', 'RECORD'), ('première', 'PREMIÈRE'), ('premier', 'PREMIÈRE'), ('premiers', 'PREMIÈRE'), ('premières', 'PREMIÈRE'),
               ('inédit', 'INÉDIT'), ('inédite', 'INÉDIT'), ('historique', 'HISTORIQUE'))
NOM_PROPRE = re.compile(r"[A-ZÀ-Ý][\wà-ÿ’']+(?:\s+(?:de |du |des |d’|d')?[A-ZÀ-Ý][\wà-ÿ’']+)*")


def _appoints(dit):
    """Les habillages qu'une phrase peut porter d'après ce qu'elle DIT, sans modèle : son premier nombre (chiffre géant), un mot de
    record (tampon), deux noms propres au moins (pastilles). Chacun respecte les limites du gabarit."""
    sortie = []
    m = NOMBRE_DIT.search(dit)
    if m:
        nombre, unite = m.group(1), (m.group(2) or '')
        court = UNITES_COURTES.get(unite.lower())
        texte = f'{nombre} {court}' if court else nombre
        apres = re.split(r'[,.;:!?]', dit[m.end():], maxsplit=1)[0].split()
        sous = ' '.join(([unite] if unite and not court else []) + apres[:3]).strip()
        while len(sous) > LIMITES['geant']['sous'] and ' ' in sous:
            sous = sous.rsplit(' ', 1)[0]
        if len(texte) <= LIMITES['geant']['texte'] and len(sous) <= LIMITES['geant']['sous']:
            sortie.append({'type': 'geant', 'texte': texte, 'sous': sous, 'mot': nombre.split()[0]})
    for mot in re.findall(r"[\wÀ-ÿ']+", dit):
        tampon = dict(MOTS_TAMPON).get(mot.lower())
        if tampon:
            sortie.append({'type': 'tampon', 'texte': tampon, 'mot': mot})
            break
    noms = []
    for n in NOM_PROPRE.finditer(dit):
        nom = n.group(0)
        if n.start() == 0:  # la majuscule du début de phrase n'en fait pas un nom
            nom = nom.split(' ', 1)[1] if ' ' in nom else ''
        if nom and nom != 'Flit' and len(nom) <= LIMITES_ITEMS['pastilles'][2] and nom not in noms:
            noms.append(nom)
    if len(noms) >= LIMITES_ITEMS['pastilles'][0]:
        noms = noms[:LIMITES_ITEMS['pastilles'][1]]
        sortie.append({'type': 'pastilles', 'mot': noms[0].split()[0], 'items': [{'texte': x, 'mot': x.split()[0]} for x in noms]})
    return sortie


def habillages_d_appoint(d):
    """SEA-LION pose peu d'habillages (essai GitHub du 08/12 : 3 sur 9 phrases, la Lune en avait 12) : chaque phrase de fait qui n'en a
    aucun en reçoit un, tiré de ce qu'elle dit, du type le moins vu jusque là. Ceux du modèle ne sont jamais touchés."""
    vus = {}
    for p in d['phrases']:
        for h in p.get('habillages') or []:
            vus[h['type']] = vus.get(h['type'], 0) + 1
    ordre = ('geant', 'tampon', 'pastilles')
    for p in d['phrases']:
        if p.get('habillages') or p.get('scene') != 'photo' or p['dit'].rstrip().endswith('?'):
            continue
        options = _appoints(p['dit'])
        if options:
            h = min(options, key=lambda x: (vus.get(x['type'], 0), ordre.index(x['type'])))
            p['habillages'] = [h]
            vus[h['type']] = vus.get(h['type'], 0) + 1
    return d


def montage_pauvre(d):
    """Un message si la vidéo a trop peu d'habillages pour un montage (la Lune en avait 12, de 5 types), sinon None."""
    hs = [h for p in d['phrases'] for h in p.get('habillages') or []]
    types = {h['type'] for h in hs}
    if len(hs) < 4 or len(types) < 3:
        return f'montage trop pauvre : {len(hs)} habillages, {len(types)} types'
    return None


def textes_des_habillages(p):
    return [x for h in p.get('habillages') or [] for x in [h.get('texte', ''), h.get('sous', ''), h.get('titre', '')]
            + [it['texte'] for it in h.get('items') or []] if x]


def controler(d, actus, bornes=ACTU['bornes'], jeu=None):
    i = d.get('actu')
    if not isinstance(i, int) or not 0 <= i < len(actus):
        raise ValueError('actu inconnue')
    refs = [actus[i]['phrase'], actus[i]['detail']] + list(actus[i].get('refs_textes') or actus[i].get('textes') or [])
    france = lieu_en_france(actus[i])
    # SEA-LION rend parfois une liste là où le schéma veut un texte (essai GitHub du 08/12) : formes remises avant tout contrôle
    d['phrases'] = [p for p in d.get('phrases') or [] if isinstance(p, dict)]
    titre = d.get('titre')
    titre = [titre] if isinstance(titre, (str, dict)) else (titre if isinstance(titre, list) else [])
    d['titre'] = [m if isinstance(m, dict) else {'t': en_texte(m), 'h': False} for m in titre]
    d['titre'] = [{**m, 't': en_texte(m.get('t'))} for m in d['titre'] if en_texte(m.get('t')).strip()]
    tags = d.get('hashtags')
    d['hashtags'] = [x.strip('# ') for x in (tags.replace(',', ' ').split() if isinstance(tags, str) else tags if isinstance(tags, list) else [])
                     if isinstance(x, str) and x.strip('# ')]
    for p in d['phrases']:
        for c in ('dit', 'sous_titre'):
            p[c] = accentuer(sans_tirets(p.get(c) or ''), refs)
        if re.sub(r'\[\[|\]\]', '', p['sous_titre']) != p['dit']:
            p['sous_titre'] = p['dit']
        if p.get('scene') not in TYPES_SCENE:
            p['scene'] = 'photo'
        p['photo2_mot'] = sans_tirets(en_texte(p.get('photo2_mot')))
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
    d['phrases'] = [p for p in d['phrases'] if not PROMO.search(p['dit'])]  # Flit ne fait la publicité d'aucune marque (essai du 08/12)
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
    d['phrases'][0]['scene'] = 'titre'
    for p in d['phrases'][1:-1]:
        if p['scene'] == 'titre':
            p['scene'] = 'photo'
    d['phrases'].insert(len(d['phrases']) - 1, flit)
    for p in d['phrases']:
        p['habillages'] = habillages_propres(p, refs, france)
    if france and not any(h['type'] == 'carte_france' for p in d['phrases'] for h in p['habillages']):
        # le lieu sur la carte de France (Flit est un quiz de culture territoriale), sur la phrase qui nomme la ville, s'il y en a une
        for p in d['phrases']:
            if p['scene'] == 'photo' and len(p['habillages']) < 2 and not any(h['type'] == 'carte' for h in p['habillages']) \
                    and V.norm(france[2]) and V.norm(france[2]) in V.norm(p['dit']):
                p['habillages'].append({'type': 'carte_france', 'mot': france[2], 'texte': france[2] if len(france[2]) <= 22 else '',
                                        'lat': france[0], 'lon': france[1]})
                break
    dits = [p['dit'] for p in d['phrases']]
    total = sum(len(t) for t in dits)
    if not bornes[0] <= len(dits) <= bornes[1] or not bornes[2] <= total <= bornes[3]:
        raise ValueError(f'longueur hors cadre : {len(dits)} phrases, {total} caractères')
    faits = ' '.join(dits + [' '.join(textes_des_habillages(p)) for p in d['phrases']])
    return verifier_chiffres(faits, actus[i]['textes'])


# Le jeudi 17/12/2026, dix sept passages sans vidéo : une date lue sur la seule fiche de Flit faisait abandonner toute la vidéo, deux phrases
# retirées à la relecture faisaient LEVER le contrôle de longueur (7 phrases, 397 caractères), et chaque échec avait payé ses appels au
# modèle jusqu'au plafond des Neurons. Une phrase douteuse sort de la vidéo, jamais toute la vidéo ; une vidéo raccourcie reste publiable.
MINI_RACCOURCIE = (5, 300)  # phrases (Flit et la question comprises) et caractères lus au moins, après un retrait : 25 s de voix environ


def bornes_souples(bornes):
    return (min(bornes[0], MINI_RACCOURCIE[0]), bornes[1], min(bornes[2], MINI_RACCOURCIE[1]), bornes[3])


def phrases_douteuses(d, actus):
    """Les phrases dont un nombre ou une date n'est pas recoupé par deux sources (règle pure, celle de verifier_chiffres, phrase à phrase)."""
    textes = actus[d['actu']]['textes']
    return {k for k, p in enumerate(d['phrases']) if p.get('scene') not in ('flit', 'fin')
            and verifier_chiffres(' '.join([p['dit']] + textes_des_habillages(p)), textes)}


def retirer_phrases(d, fautives, actus, bornes, jeu=None):
    """Retire les phrases `fautives` de la vidéo. Rend None si la vidéo reste publiable (accroche saine, 5 phrases et 300 caractères au
    moins, tous ses chiffres recoupés), sinon la raison ; `d` n'est alors pas touché."""
    if not fautives:
        return None
    if 0 in fautives:
        return 'l’accroche est fautive'
    essai = json.loads(json.dumps(d))
    essai['phrases'] = [p for k, p in enumerate(essai['phrases']) if k not in fautives]
    try:
        manque = controler(essai, actus, bornes_souples(bornes), jeu)
    except ValueError as x:
        return str(x)
    if manque:
        return f'chiffres non recoupés : {manque}'
    log('phrases retirées de la vidéo :', sorted(fautives), '; il reste', len(essai['phrases']), 'phrases')
    d.clear()
    d.update(essai)
    return None


def legendes_recoupees(d, textes):
    """Les légendes et le titre passent le recoupement des chiffres de la voix (18/12/2026 : « 100 000 », retiré du texte lu faute d'une
    seconde source, restait dans les légendes TikTok et Instagram). Une phrase de légende qui porte un nombre non recoupé est retirée ;
    un titre fautif est remplacé par l'accroche lue."""
    for c in ('legende_tiktok', 'legende_instagram'):
        morceaux = re.split(r'((?<=[.!?])[ \t]+|\n)', d.get(c) or '')
        garde = []
        for k in range(0, len(morceaux), 2):
            phrase, sep = morceaux[k], (morceaux[k + 1] if k + 1 < len(morceaux) else '')
            if phrase.strip() and verifier_chiffres(phrase, textes):
                log(f'{c} : phrase retirée (chiffre non recoupé) :', phrase[:80])
                continue
            garde.append(phrase + sep)
        d[c] = re.sub(r'\n{3,}', '\n\n', ''.join(garde)).strip()
    if verifier_chiffres(d.get('titre_tiktok') or '', textes):
        t = re.sub(r"^L'info du jour : |^En ce moment : ", '', d['phrases'][0]['dit']).rstrip('. ')
        while len(t) > 80 and ' ' in t:
            t = t.rsplit(' ', 1)[0]
        log('titre TikTok remplacé (chiffre non recoupé) :', d.get('titre_tiktok'), '→', t)
        d['titre_tiktok'] = t[:1].upper() + t[1:]
    return d


def _phrases_de(texte):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', texte or '') if len(re.findall(r"[\wÀ-ÿ']+", s)) >= 3]


def _proche(a, b):
    """Deux phrases qui disent la même chose (le détail d'une actu reprend souvent sa phrase d'accroche)."""
    ma, mb = set(_sans_accents(a).split()), set(_sans_accents(b).split())
    return bool(ma and mb) and len(ma & mb) / min(len(ma), len(mb)) >= 0.6


ARTICLES_DEBUT = re.compile(r"^(Le|La|Les|Un|Une|Des|Du|Au|Aux|Ce|Cette|Ces|L'|L’)(?=[\s'’])")


def texte_de_secours(actus, avec_photos, choix, serie):
    """La vidéo quand le modèle ne peut pas écrire son texte (Neurons épuisés, texte refusé deux fois) : l'actu DÉJÀ rédigée et recoupée
    (sa phrase, puis son détail), lue telle quelle, sans appel au modèle pour l'écrire, puis relue une fois contre les articles. Les
    habillages sont posés en code (habillages_d_appoint). Lève une erreur nommée « texte de secours » si même ce texte est impossible."""
    i = avec_photos[0] if avec_photos else next((k for k, c in enumerate(choix) if c), 0)
    a = actus[i]
    tete = "L'info du jour : " if serie.get('etiquette') == 'INFO DU JOUR' else 'En ce moment : '
    accroche = a['phrase'].strip()
    accroche = ARTICLES_DEBUT.sub(lambda m: m.group(0).lower(), accroche, count=1)
    suite = [s for s in _phrases_de(a.get('detail')) if not _proche(s, a['phrase'])]
    n = max(1, len(choix[i]) if i < len(choix) else 1)
    effets = [('choc', 'flash'), ('avance', 'fondu'), ('glisse', 'balayage'), ('recule', 'fondu'), ('avance', 'secousse')]
    phrases = [{'dit': tete + accroche, 'sous_titre': tete + accroche, 'scene': 'titre', 'photo': 0, 'mouvement': 'choc', 'entree': 'flash', 'habillages': []}]
    for k, s in enumerate(suite):
        m, e = effets[(k + 1) % len(effets)]
        phrases.append({'dit': s, 'sous_titre': s, 'scene': 'photo', 'photo': (k + 1) % n, 'mouvement': m, 'entree': e, 'habillages': []})
    lieu = (lieu_en_france(a) or (0, 0, None))[2]
    court = re.split(r'\s*[:,(]\s*', a.get('titre_evenement') or a['sujet'])[0]
    sujet = lieu or ' '.join(court.split()[:3])
    titre_tk = a['phrase'].rstrip('. ')
    while len(titre_tk) > 80 and ' ' in titre_tk:
        titre_tk = titre_tk.rsplit(' ', 1)[0]
    d = {'actu': i, 'titre': [{'t': (a.get('titre_evenement') or a['sujet']).lower(), 'h': True}], 'sous_ligne': '', 'sujet': sujet,
         'phrases': phrases, 'son': 0, 'titre_tiktok': titre_tk,
         'legende_tiktok': f"{a['phrase']} {' '.join(suite)} Envoie ça à quelqu'un qui aime la culture ! Et toi, tu le savais ? Réponds en commentaire 👇",
         'legende_instagram': f"✨ {a['phrase']}\n" + ''.join(f'📌 {s}\n' for s in suite) + '\nEt toi, tu le savais ? Dis le nous en commentaire 👇',
         'hashtags': [A.normaliser(sujet)] if sujet else []}
    bornes = bornes_souples(serie['bornes'])
    try:
        manque = controler(d, actus, bornes, serie.get('jeu'))
    except ValueError as x:
        raise Attendu(f'texte de secours impossible : {x}')
    if manque:
        raison = retirer_phrases(d, phrases_douteuses(d, actus), actus, serie['bornes'], serie.get('jeu'))
        if raison:
            raise Attendu(f'texte de secours impossible : {raison}')
    articles = '\n\n'.join(t[:4000] for t in a['textes'])
    faits = {str(k): p['dit'] for k, p in enumerate(d['phrases']) if p.get('scene') not in ('flit', 'fin')}
    problemes = A.verifier_faits(faits, articles)
    if problemes:
        log('relecture du texte de secours :', problemes)
        raison = retirer_phrases(d, {int(k) for k in problemes}, actus, serie['bornes'], serie.get('jeu'))
        if raison:
            raise Attendu(f'texte de secours impossible : {raison}')
    habillages_d_appoint(d)
    if controler(d, actus, bornes, serie.get('jeu')):  # un habillage ne reprend que les nombres de sa phrase : jamais vrai, gardé par prudence
        raise RuntimeError('texte de secours impossible : chiffres des habillages')
    log('texte de secours :', len(d['phrases']), 'phrases,', sum(len(p['dit']) for p in d['phrases']), 'caractères')
    return d


# Fondateur, 08/12/2026 : la vidéo du jeudi raconte une DÉCOUVERTE, comme les tunnels sous la Lune ; celle du jour d'abord, sinon une des
# trois derniers jours (une découverte reste neuve plusieurs jours) ; aucune, l'événement culturel de Flit. Le filtre est en code : le
# 08/12, faute de découverte parmi Avengers, Star Wars et l'EPR2, le modèle avait pris l'expédition d'Inoxtag.
FRAIS_H, DECOUVERTES_H = 40, 72
DECOUVERTE = re.compile(r"découv(?!r(?:ez|ir|ons)\b)|scientifique|chercheu|astronom|astrophysic|télescope|\bsondes?\b|fossile|archéolog|fouilles|vestiges|"
                        r"nouvelle espèce|galaxie|planète|comète|astéroïde|météorite|dinosaure|épave|\btrésor|\brecord|inédit|"
                        r"première mondiale|jamais (?:vu|observé|filmé)|\bNASA\b|\bESA\b|\bCNRS\b|\bCNES\b|Inserm|Ifremer|muséum", re.I)


def decouvertes(items):
    """Les articles qui racontent une découverte, un record ou une première."""
    return [x for x in items if DECOUVERTE.search(f"{x.get('titre', '')} {x.get('resume', '')}")]


def _quand(x):
    q = x.get('quand')
    if isinstance(q, str):
        try:
            q = datetime.datetime.fromisoformat(q)
        except ValueError:
            return None
    if isinstance(q, datetime.datetime) and q.tzinfo is None:
        q = q.replace(tzinfo=datetime.timezone.utc)
    return q if isinstance(q, datetime.datetime) else None


def plus_fraiches_d_abord(histoires, maintenant=None):
    """La découverte du jour (un article de moins de FRAIS_H heures) passe devant celles des jours d'avant ; l'ordre du modèle tient
    dans chaque groupe. `frais` est gardé sur l'histoire : la vidéo ne prend une découverte d'avant que s'il n'y en a aucune du jour."""
    maintenant = maintenant or datetime.datetime.now(datetime.timezone.utc)
    for h in histoires:
        dates = [q for q in (_quand(a) for a in h.get('articles') or []) if q]
        h['frais'] = bool(dates) and max(dates) >= maintenant - datetime.timedelta(hours=FRAIS_H)
    return sorted(histoires, key=lambda h: not h['frais'])


def info_du_jour():
    """Les actus de la vidéo du jeudi : les découvertes recoupées par deux médias, déjà publiées écartées (actus.choisir), celles du
    jour seules s'il y en a. Une liste vide : aucune découverte, l'événement de Flit prend la place (main)."""
    def histoires():
        items = decouvertes(A.collecter(heures=DECOUVERTES_H))
        log(len(items), 'articles de découverte, de record ou de première sur', DECOUVERTES_H, 'heures')
        return plus_fraiches_d_abord(A.enrichir(A.choisir(items, n=6))) if items else []
    hs = etape('video_histoires', histoires)
    if not hs:
        return []
    consignes = A.CONSIGNES + ("\nCe soir, l'info du jour est une VIDÉO montée : préfère la découverte, le record, l'exploit ou la première "
                              "qui étonne (sciences, espace, nature, patrimoine, archéologie, sport), qu'on peut montrer en photos.")

    def actus():
        a = A.rediger(hs, garder=3, consignes=consignes, relire=False)  # le texte de la vidéo est relu contre les articles (produire)
        frais = {h['sujet'] for h in hs if h.get('frais')}
        du_jour = [x for x in a if x.get('sujet') in frais]
        if a:
            log('découvertes rédigées :', [x.get('sujet') for x in a], '; du jour :', [x.get('sujet') for x in du_jour])
        return du_jour or a
    return etape('video_actus', actus)


def actu_culturelle():
    """Dernier repli (fondateur, 15/12/2026 : « chaque post = l'actualité du moment ») : l'actu culturelle grand public du jour, les mêmes
    histoires que le carrousel du mardi (recoupées par deux médias, déjà publiées écartées), quand ni événement de Flit ni découverte
    n'est présentable. Une liste vide : aucune actu recoupée, pas de vidéo ce jour là."""
    def histoires():
        items = A.collecter(heures=DECOUVERTES_H)
        log(len(items), 'articles de l’actu culturelle sur', DECOUVERTES_H, 'heures')
        return plus_fraiches_d_abord(A.enrichir(A.choisir(items, n=6))) if items else []
    hs = etape('video_histoires_culture', histoires)
    if not hs:
        return []
    consignes = A.CONSIGNES + ("\nCe soir, l'actu du jour est une VIDÉO montée : préfère l'actu culturelle que tout le monde comprend (cinéma, musique, "
                              "patrimoine, sport, sciences, nature), qu'on peut montrer en photos.")

    def actus():
        a = A.rediger(hs, garder=3, consignes=consignes, relire=False)
        frais = {h['sujet'] for h in hs if h.get('frais')}
        du_jour = [x for x in a if x.get('sujet') in frais]
        if a:
            log('actus culturelles rédigées :', [x.get('sujet') for x in a], '; du jour :', [x.get('sujet') for x in du_jour])
        return du_jour or a
    return etape('video_actus_culture', actus)


def actus_de_repli():
    """Les actus d'une vidéo du dimanche sans événement de Flit (13/12/2026 : le globe n'en avait plus de neuf, sept essais ratés, aucun
    post) : la découverte du jour ou des trois derniers jours, sinon l'actu culturelle du jour. Jamais un fait sans lien avec l'actualité."""
    return info_du_jour() or actu_culturelle()


def documentaire_du_jour():
    import doc_envoi
    return au_programme() == 'video_info' and doc_envoi.actif()


def main():
    """Le calendrier (commun.au_programme) : le jeudi, l'info du jour montée comme la vidéo de la Lune ; le dimanche, l'événement
    culturel de Flit, ou la suite d'un post qui vient de marcher (evenement.py). Les autres jours, rien.
    Une vidéo sort toujours (fondateur, 24/12/2026) : quand celle du jour ne peut pas se faire, la réserve prend sa place à partir de
    HEURE_RESERVE. Le quota du modèle épuisé, on ne retente rien : avant cette heure le passage s'arrête, après il va droit à la réserve."""
    if not en_service() or not prevu('video_info', 'video_evenement', 'video_reserve'):
        return
    essai = os.environ.get('FLIT_PUBLIER', 'oui') != 'oui'
    e = etat_lire()
    if parti(e.get('video')) and not essai:
        log('vidéo déjà publiée aujourd’hui :', e['video']); return
    if not essai and e.get('video_envoi') and not e.get('video'):
        reprendre_l_envoi(e)
    heure = (commun.maintenant().hour, commun.maintenant().minute)
    defaut = None
    deja_ratee = any(p['quoi'] == 'vidéo' for p in e.get('passages') or [])
    if au_programme() == 'video_reserve':
        raison = 'demandée à la main'
    elif quota_epuise() and not documentaire_du_jour():      # un documentaire déjà prêt n'a plus besoin du modèle
        raison = quota_epuise()
        log('le modèle ne répondra plus aujourd’hui, la vidéo du jour n’est pas tentée :', raison)
    elif deja_ratee and heure >= HEURE_RESERVE_SEULE:
        raison = e['passages'][-1]['cause']
        log('vidéo du jour déjà ratée aujourd’hui, l’heure de l’envoi approche : droit à la réserve')
    else:
        try:
            video_du_jour()
            return
        except (Exception, SystemExit) as x:  # SystemExit : un secret du modèle absent, un refus de la voix
            if etat_lire().get('video_envoi') and not essai:
                raise  # l'envoi avait commencé : le passage suivant regarde d'abord ce qui est parti (reprendre_l_envoi)
            raison = str(x)
            if not isinstance(x, Attendu):
                defaut, raison = x, f'DÉFAUT {type(x).__name__} : {x}'
    if au_programme() != 'video_reserve' and heure < HEURE_RESERVE:
        if defaut:
            raise defaut
        raise Attendu(f'{raison} (la réserve attend {HEURE_RESERVE[0]} h)')
    log('LA RÉSERVE PREND LA PLACE DE LA VIDÉO DU JOUR :', raison[:300])
    publier_la_reserve(raison, defaut)


def reprendre_l_envoi(e):
    """Un passage est mort pendant l'envoi : l'état ne dit pas ce qui est parti. Post for Me le sait. Quelque chose est parti : jamais une
    seconde vidéo le même jour, et un regard s'impose (rouge, une fois). Rien n'est parti : la vidéo se refait."""
    partis = posts_depuis(e['video_envoi_a']) if e.get('video_envoi_a') else [{'id': 'inconnu'}]
    if partis:
        if e.get('video_envoi_reserve'):
            R.noter_utilise(e['video_envoi_reserve'])
        raise SansNouvelEssai(f"envoi coupé en route pour « {e['video_envoi']} » : {len(partis)} post(s) déjà sur Post for Me ({partis[0]['id']}), "
                              'rien n’est renvoyé')
    log('l’envoi précédent n’avait rien fait partir : la vidéo se refait')
    for c in ('video_envoi', 'video_envoi_a', 'video_envoi_reserve'):
        e.pop(c, None)
    etat_ecrire(e)


def publier_la_reserve(raison, defaut=None):
    """Monte et envoie une vidéo de la réserve. Un scénario qui ne se monte pas laisse sa place au suivant (deux au plus). `defaut` : le vrai
    défaut qui a empêché la vidéo du jour ; la vidéo sort quand même, puis il est relevé (le passage finit en rouge)."""
    libres = R.disponibles()
    if not libres:
        raise defaut or Attendu(f'la réserve est vide, aucune vidéo ({raison})')
    for k, s in enumerate(libres[:2]):
        try:
            pub = produire_la_reserve(s, raison)
            break
        except (Exception, SystemExit) as x:
            if etat_lire().get('video_envoi') or k + 1 >= len(libres[:2]):
                raise
            defaut = defaut or x
            log('scénario de réserve impossible à monter :', s['id'], type(x).__name__, str(x)[:200], ': le suivant')
    if parti(pub):
        R.noter_utilise(s['id'])
        historique_ajouter([s['titre_tiktok']])  # le titre, pas « Cinéma » ou « Sciences » : un thème entier serait écarté des sujets suivants
        if defaut:
            raise SansNouvelEssai(f'la vidéo de réserve « {s["id"]} » est partie, mais la vidéo du jour est tombée sur un défaut : '
                                  f'{type(defaut).__name__} : {defaut}') from defaut


def produire_la_reserve(s, raison):
    """Du scénario écrit à la vidéo publiée, sans aucun appel au modèle ni à Apify."""
    log('vidéo de réserve :', s['id'], ';', len(R.disponibles()) - 1, 'autres prêtes')
    d = json.loads(json.dumps(s))
    d['raison'] = raison[:300]
    photos = [dict(p, local=os.path.join(R.DOSSIER, p['fichier'])) for p in d['photos']]
    actu = {'sujet': s['sujet'], 'sujet_photos': s['sujet'], 'rubrique': s['etiquette'], 'sources': s['sources'], 'organisations': [], 'personnes': []}
    sons = etape('video_sons', sons_du_moment)
    d['son'] = son_discret(sons)
    return monter(d, actu, photos, dict(RESERVE, etiquette=s['etiquette']), sons)


def son_discret(sons):
    """Le son TikTok du moment qui passe sous une voix, sans demander au modèle : le premier instrumental, sinon le premier."""
    return next((i for i, s in enumerate(sons) if re.search(r'instrumental|piano|lofi|lo fi|acoustic', s.get('titre') or '', re.I)), 0 if sons else None)


def video_du_jour():
    """La vidéo du jour (info du jeudi, événement du dimanche), ou une erreur ; Attendu quand la cause est connue."""
    if au_programme() == 'video_evenement':
        import evenement
        evenement.main()
        return
    if documentaire_du_jour():      # le jeudi, le documentaire « D'où ça vient ? » prend la place de l'info du jour ; pas prêt : la réserve (main)
        import doc_envoi
        doc_envoi.publier()
        return
    actus = info_du_jour()
    if not actus:
        log('aucune découverte recoupée ces trois derniers jours : place à l’événement culturel de Flit, comme le dimanche')
        import evenement
        evenement.main()
        return
    pub = produire(actus, ACTU)
    if parti(pub):
        historique_ajouter([pub['actu']])
        P.noter_suite('vidéo', pub['actu'])


def hashtags_du_sujet(hashtags, textes, permis=()):
    """Les hashtags qui nomment quelque chose que la vidéo DIT (« #mercure », « #hungergames ») ou qui sont ceux de la série (`permis`).
    Un hashtag voisin du thème mais absent du texte (« #nasa » pour une sonde de l'ESA) est retiré."""
    dit = A.normaliser(' '.join(textes))
    permis = {A.normaliser(x) for x in permis}
    garde = []
    for h in hashtags or []:
        n = A.normaliser(h)
        if n and n not in garde and (n in permis or (len(n) >= 4 and (n in dit or n.rstrip('s') in dit))):
            garde.append(n)
    return garde


def reseaux_de(serie):
    """Les réseaux de la série parmi TikTok, Instagram et LinkedIn (tous les trois si la série n'en dit rien ; `reseaux=()` : aucun des trois,
    le Short actu ciné ne part que sur YouTube), limités par le lancement à la main (FLIT_RESEAUX, commun.reseaux_voulus)."""
    voulus = tuple(serie['reseaux']) if 'reseaux' in serie else ('tiktok', 'instagram', 'linkedin')
    return tuple(r for r in voulus if reseau_voulu(r))


def diffuser(serie, media, tk, conf_tk, ig, ig_p, yt, legende_li):
    """Envoie la vidéo déjà téléversée (`media`) aux réseaux de la série, chacun à son heure. `yt` : (titre, description, mots clés) du Short.
    Fondateur, 15/12/2026 : YouTube reçoit LE montage vidéo (la même vidéo que TikTok et le réel), jamais le diaporama d'un carrousel. Un
    lancement limité à des réseaux (FLIT_RESEAUX) est un lancement à la main : YouTube et LinkedIn partent alors tout de suite.
    Un réseau qui refuse ne bloque personne (`erreurs`, que le bilan du soir annonce). Jusqu'au 24/12/2026, un refus d'Instagram arrêtait l'envoi
    APRÈS TikTok, sans rien écrire : le passage suivant republiait la vidéo. Si TOUS refusent, l'erreur remonte et le passage recommence."""
    reseaux = reseaux_de(serie)
    a_la_main = bool(reseaux_voulus())
    id_tk, quand_tk, raison_tk, id_ig, quand_ig = None, None, 'pas sur TikTok pour cette série', None, None
    erreurs = {}
    if not reseau_voulu('tiktok'):
        raison_tk = 'pas sur TikTok pour ce lancement'
    if 'tiktok' in reseaux:
        quand_tk, raison_tk = creneau_tiktok(serie['creneaux_tk'])
        log('TikTok :', raison_tk)
        if quand_tk != 'saute':
            id_tk = tenter(erreurs, 'tiktok', lambda: pfm_publier(TIKTOK, [{'url': media}], tk[:2150], {'tiktok_business': conf_tk}, quand_tk))
    if 'instagram' in reseaux:
        media_ig = {'url': media}
        if ig_p:
            media_ig['tags'] = [{'id': x, 'type': 'user', 'platform': 'instagram'} for x in ig_p]
        conf_ig = {'instagram': {'placement': 'reels', 'share_to_feed': True, **({'collaborators': ig_p} if ig_p else {}), **(serie.get('conf_ig') or {})}}
        quand_ig = heure_utc(*serie['heure_ig'])
        id_ig = tenter(erreurs, 'instagram', lambda: pfm_publier(INSTAGRAM, [media_ig], ig[:2150], conf_ig, quand_ig))
    quand_yt, id_yt = (None if a_la_main else Y.heure()), None
    if reseau_voulu('youtube'):
        id_yt = tenter(erreurs, 'youtube', lambda: Y.publier(media, *yt, quand_yt, **({'ia': True} if serie.get('ia') else {})))
    id_li, quand_li = None, None
    if 'linkedin' in reseaux:
        quand_li = None if a_la_main else heure_utc(*L.HEURE_VIDEO)
        id_li = tenter(erreurs, 'linkedin', lambda: L.publier([{'url': media}], legende_li, quand_li))
    if erreurs and not any((id_tk, id_ig, id_yt, id_li)):
        raise RuntimeError(f'aucun réseau n’a accepté la vidéo : {erreurs}')
    return {'tiktok': id_tk, 'instagram': id_ig, 'youtube': id_yt, 'linkedin': id_li, 'erreurs': erreurs, 'tiktok_raison': raison_tk,
            'heures': {'tiktok': quand_tk if quand_tk != 'saute' else None, 'instagram': quand_ig, 'youtube': quand_yt, 'linkedin': quand_li}}


def produire(actus, serie):
    """De la liste d'actus (ou de faits) à la vidéo publiée sur TikTok et Instagram ; l'état du jour garde le résultat sous serie['cle']."""
    cle, px, bornes = cle_jour(), serie['prefixe'], serie['bornes']
    # Les photos : celle du carrousel, plus jusqu'à 4 autres par actu (un appel au modèle pour toutes)
    choix = etape(f'{px}_photos', lambda: I.choisir([a.get('sujet_photos') or a['phrase'] for a in actus],
                                                    [I.candidates(a.get('images') or [a['sujet']], n=10, par_requete=2) if a.get('personnes')
                                                     else I.candidates(a.get('images') or [a['sujet']], n=8) for a in actus], combien=5))
    sons = etape(f'{px}_sons', sons_du_moment)
    if not any(choix):  # Commons occupé ou rien de libre (24/12/2026) : le choix vide n'est pas gardé, et le texte n'est pas écrit pour rien
        oublier(f'{px}_photos')
        raise Attendu('aucune photo libre pour les actus de la vidéo')
    avec_photos = [i for i, c in enumerate(choix) if len(c) >= 3]  # une vidéo à une seule photo est terne : trois au moins si possible

    def script_valide():  # gardé en réserve seulement s'il est bien formé : une relance réécrit un texte raté, elle ne le rejoue pas
        for essai in range(2):
            d = ecrire_script(actus, sons, choix, avec_photos, serie)
            if avec_photos and d.get('actu') not in avec_photos and essai == 0:
                log('actu choisie sans assez de photos : nouvel essai')
                continue
            essai_d = json.loads(json.dumps(d))
            controler(essai_d, actus, bornes, serie.get('jeu'))
            pauvre = montage_pauvre(essai_d)
            if pauvre and essai == 0:  # un montage sans habillages est la vidéo d'avant : on la redemande une fois
                log(pauvre, ': nouvel essai')
                continue
            if pauvre:
                log(pauvre, ': gardé quand même')
            return d
        return d
    def echec(message):  # le texte gardé en réserve est fautif : la relance suivante en écrit un autre au lieu de le rejouer
        oublier(f'{px}_script')
        raise Attendu(message)

    def texte_du_modele():
        """Le texte écrit par le modèle, recoupé et relu. Une phrase douteuse en sort (retirer_phrases), jamais toute la vidéo."""
        d = etape(f'{px}_script', script_valide)
        if serie.get('sujet_sur'):  # « Tape « X » dans Flit » ne nomme qu'un sujet qui existe dans Flit (short.py)
            d['sujet'] = serie['sujet_sur'](d, actus)
        jeu = serie.get('jeu')

        def sans_nombres(manque):
            log('chiffres non recoupés dans le texte de la vidéo :', manque, ': réécriture')
            r = ia(f"""Réécris ces phrases SANS les nombres {manque} (non confirmés par deux sources) : retire l'information entière,
dans "dit", "sous_titre" et les habillages (un habillage qui ne porte plus que ce nombre est retiré), ne la remplace JAMAIS par une
formule vague (« au début des années à venir »). Garde le même nombre de phrases, les mêmes scènes, aucun tiret. JSON : {{"phrases": [mêmes objets]}}
{json.dumps(d['phrases'], ensure_ascii=False)}""", temperature=0.2, cle_liste='phrases')
            if len(r.get('phrases', [])) == len(d['phrases']):
                d['phrases'] = r['phrases']
            if not controler(d, actus, bornes_souples(bornes), jeu):
                return
            # les nombres que la réécriture n'a pas retirés emportent LEUR phrase (17/12 : « du 16 au 26 », lu sur la seule fiche de Flit)
            raison = retirer_phrases(d, phrases_douteuses(d, actus), actus, bornes, jeu)
            if raison:
                echec(f'chiffres non recoupés : {raison} : pas de vidéo écrite par le modèle')
        try:
            if controler(d, actus, bornes, jeu):
                sans_nombres(controler(d, actus, bornes, jeu))
            actu = actus[d['actu']]
            articles = '\n\n'.join(t[:4000] for t in actu['textes'])
            for tour in range(3):  # relecture des faits du texte lu et des encadrés, deux réécritures au plus
                faits = {str(k): ' '.join([p['dit']] + textes_des_habillages(p))
                         for k, p in enumerate(d['phrases']) if p.get('scene') not in ('flit', 'fin') and not p['dit'].rstrip().endswith('?')}
                problemes = A.verifier_faits(faits, articles)
                if not problemes:
                    break
                log('relecture des faits de la vidéo :', problemes)
                if tour == 2:
                    # une phrase de fait encore fautive sort de la vidéo, si l'accroche est saine et qu'il en reste assez (17/12 : 7 phrases et
                    # 397 caractères restants faisaient LEVER le contrôle de longueur, aucune vidéo)
                    raison = retirer_phrases(d, {int(k) for k in problemes}, actus, bornes, jeu)
                    if raison:
                        echec(f'faits à corriger dans la vidéo ({raison}) : {problemes} : pas de vidéo écrite par le modèle')
                    break
                r = ia(f"""{serie['consignes'] or A.CONSIGNES}

    Corrige ces phrases de vidéo : les passages signalés ci dessous sont absents des articles, déformés ou jugent sans source. Réécris SEULEMENT
    les phrases concernées, fidèles aux articles, même longueur, mêmes scènes, aucun tiret ; garde [[ ]] autour de 1 à 3 mots clés dans
    "sous_titre", qui reprend exactement "dit" ; corrige aussi leurs "habillages" (même forme), retire celui qui ne tient plus. N'ajoute
    AUCUN nombre qui n'est pas déjà dans les phrases.
    Problèmes (par numéro de phrase) : {json.dumps(problemes, ensure_ascii=False)}
    Phrases : {json.dumps(d['phrases'], ensure_ascii=False)}
    Articles : {articles[:9000]}
    JSON : {{"phrases": [la liste complète, mêmes objets]}}""", temperature=0.2, cle_liste='phrases')
                if len(r.get('phrases', [])) == len(d['phrases']):
                    d['phrases'] = r['phrases']
                manque = controler(d, actus, bornes_souples(bornes), jeu)
                if manque:
                    sans_nombres(manque)
        except Exception:  # un texte qui ne passe pas les contrôles n'est jamais rejoué par la relance
            oublier(f'{px}_script')
            raise
        if montage_pauvre(d):  # le modèle a posé trop peu d'habillages : le code complète d'après ce que disent les phrases
            avant = json.loads(json.dumps(d['phrases']))
            log(montage_pauvre(d), ': habillages complétés en code')
            habillages_d_appoint(d)
            if controler(d, actus, bornes_souples(bornes), jeu):
                d['phrases'] = avant
                controler(d, actus, bornes_souples(bornes), jeu)
        return d
    try:
        d = texte_du_modele()
    except Exception as x:
        # Le texte du modèle est impossible (Neurons épuisés, texte refusé) : la vidéo se fait quand même, avec l'actu déjà rédigée et
        # recoupée (texte_de_secours), sauf pour une série à durée imposée (le Short), qui n'a pas de secours.
        if serie.get('duree'):
            raise
        log('texte du modèle impossible :', str(x)[:240], ': texte de secours (l’actu déjà rédigée et recoupée)')
        d = etape(f'{px}_secours', lambda: texte_de_secours(actus, avec_photos, choix, serie))
        if serie.get('sujet_sur'):
            d['sujet'] = serie['sujet_sur'](d, actus)
    actu = actus[d['actu']]
    legendes_recoupees(d, actu['textes'])
    if serie.get('orthographe'):  # le texte LU passe le dictionnaire, qui ne dépend pas de la machine (11/12/2026 : « s'approché »)
        fautes = mots_inconnus([p['dit'] for p in d['phrases']] + [d.get('titre_tiktok', ''), d.get('legende_tiktok', '')],
                               [actu['phrase'], actu['detail']] + list(actu['textes']))
        if fautes:
            echec(f'mots inconnus du dictionnaire et des articles dans le texte lu : {fautes} : pas de vidéo, le texte sera réécrit')
    photos = choix[d['actu']]
    if not photos:
        raise Attendu('aucune photo libre pour l’actu de la vidéo')
    return monter(d, actu, photos, serie, sons)


def monter(d, actu, photos, serie, sons):
    """Du texte arrêté à la vidéo publiée : voix, montage, contrôle mesuré, légendes, envoi ; l'état du jour garde le résultat sous serie['cle'].
    Commun à la vidéo du jour (produire) et à celle de la réserve (produire_la_reserve), pour qui tout ce qui demande le modèle ou Apify est
    déjà écrit (`reserve` : pas de plans filmés à choisir, pas d'avis avant l'envoi, photos lues dans le dépôt)."""
    cle, px, reserve = cle_jour(), serie['prefixe'], serie.get('actu') is False

    def echec(message):
        oublier(f'{px}_script')
        raise Attendu(message)
    dossier = os.path.join(RACINE, 'sortie', cle, px)
    os.makedirs(dossier, exist_ok=True)
    fichiers = [p['local'] if p.get('local') else I.telecharger(p, os.path.join(RACINE, 'public', 'jour', cle, f'{px}{k + 1}.jpg')) for k, p in enumerate(photos)]
    # La voix, phrase par phrase : le minutage exact cale les scènes et les sous titres
    voix = os.path.join(dossier, 'voix.wav')
    minutage = synthetiser_phrases([p['dit'] for p in d['phrases']], voix, serie['voix'], serie['vitesse'])
    if serie.get('duree'):  # la durée voulue pour cette série (le Short : 60 à 90 s), mesurée sur la voix avant tout rendu
        total_s = minutage[-1]['fin'] + V.FIN
        if not serie['duree'][0] <= total_s <= serie['duree'][1]:
            echec(f"durée hors cadre : {total_s:.1f} s pour {serie['duree'][0]} à {serie['duree'][1]} s : le texte sera réécrit")
    try:
        titre = morceaux_titre(d.get('titre'), maxi=60)
    except RuntimeError:
        titre = [{'t': actu['rubrique']}]
    plan = {'titre': titre, 'sous_ligne': sans_tirets(d.get('sous_ligne', '')), 'sujet': d['sujet'], 'phrases': [], 'etiquette': serie['etiquette']}
    descriptions = [ph.get('description') or '' for ph in photos]
    for p in d['phrases']:
        k = p.get('photo') if isinstance(p.get('photo'), int) and 0 <= p.get('photo') < len(fichiers) else 0
        # jamais le visage d'une personne pendant que la voix en nomme une autre (règle en code, essai du 07/12)
        juste = I.photo_juste(p['dit'], k, descriptions, actu.get('personnes') or [])
        if juste != k:
            log('photo changée (la phrase nomme une autre personne) :', p['dit'][:60], k, '→', juste)
        k = juste
        k2 = p.get('photo2') if isinstance(p.get('photo2'), int) and 0 <= p.get('photo2') < len(fichiers) else None
        if k2 is not None:
            k2 = I.photo_juste(p['dit'], k2, descriptions, actu.get('personnes') or [])
        if k2 == k or not p.get('photo2_mot'):
            k2 = None
        type_ = p['scene'] if p.get('scene') in TYPES_SCENE else 'photo'
        # espace insécable avant ? ! : ; » et après « : le point d'interrogation ne tombe plus seul sur sa ligne (essai du 06/12)
        sous_titre = re.sub(r'«\s+', '«\u00a0', re.sub(r'\s+([?!:;»])', '\u00a0\\1', p['sous_titre']))
        avec_photo = type_ not in ('flit', 'fin') and k is not None
        plan['phrases'].append({'type': type_, 'sous_titre': sous_titre,
                                'photo': 'file://' + fichiers[k] if k is not None and type_ != 'fin' else None,
                                'credit': I.credit(photos[k]) if avec_photo else '',
                                'photo2': 'file://' + fichiers[k2] if avec_photo and k2 is not None else None,
                                'photo2_mot': p.get('photo2_mot', ''), 'credit2': I.credit(photos[k2]) if avec_photo and k2 is not None else '',
                                'habillages': p.get('habillages') or [], 'mouvement': p.get('mouvement'), 'entree': p.get('entree')})
    # Les vrais plans filmés passent AVANT les photos (fondateur, 07/12/2026 : « prioriser des vidéos réelles type reportage, de scènes
    # libres de droit ») ; une scène qu'aucun plan ne couvre garde sa photo, et sans plan la vidéo se fait comme avant
    requetes = [actu.get('titre_evenement'), actu.get('ville')] + list(actu.get('images') or [actu['sujet']])
    plans_prets = []
    try:
        if reserve:
            raise Attendu('photos choisies dans le scénario')
        # les plans de Commons et de la NASA sont titrés en anglais : le nom anglais de chaque terme (Wikipédia, sans clé) sert à les
        # chercher et à reconnaître le sujet dans leur titre (18/12/2026)
        en = {q: PL.anglais(q) for q in requetes if q}
        cles = PL.cles_du_sujet(actu.get('titre_evenement') or actu['sujet'], actu.get('ville'),
                                anglais=[en[q] for q in en if en[q] and q != actu.get('ville')])
        retenus = etape(f'{px}_plans', lambda: PL.choisir(actu['phrase'], PL.candidats(requetes, f"{actu['phrase']} {actu.get('detail', '')}", en=en),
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
    # les effets choisis par le modèle, visibles dans le journal (fondateur, 05/12 : « des animations plus fulgurantes »)
    log('montage (scène, mouvement, entrée, habillages) :', [(q['type'], q.get('mouvement'), q.get('entree'), [h['type'] for h in q['habillages']])
                                                           for q in plan['phrases']])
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
    # La vidéo finie est regardée avant l'envoi : un défaut mesuré (noir, voix muette) l'arrête, l'avis du modèle va au rapport
    ecran = V.textes_montres(plan)
    verifier_sensible(d['sujet'], *[p['dit'] for p in d['phrases']], *ecran)  # aucun sujet sensible, même dans une suite (07/12)
    controle = CV.controler_video(mp4, ecran, [p['dit'] for p in d['phrases']], d['sujet'], avec_avis=not reserve)
    if controle['bloquants']:
        raise RuntimeError(f'vidéo arrêtée avant l’envoi : {controle["bloquants"]}')
    # Légendes, comptes, publication
    trouves = C.trouver(organisations_citees(actu.get('organisations') or [], [p['dit'] for p in d['phrases']] + list(ecran)))
    ig_p, tk_p = C.mentions(trouves, 'instagram'), C.mentions(trouves, 'tiktok')
    sources = actu['sources'] + (('\nAvec ' + ', '.join('@' + x for x in tk_p)) if tk_p else '')
    sources_ig = actu['sources'] + (('\nAvec ' + ', '.join('@' + x for x in ig_p)) if ig_p else '')
    credits = 'Images : ' + ' ; '.join(dict.fromkeys(re.sub(r'^.*? : ', '', I.credit(p)) for p in plans_utilises + photos))
    mots_cles_modele = d.get('hashtags', [])
    if serie.get('hashtags_permis') is not None:  # seuls les hashtags du sujet TRAITÉ (11/12/2026 : #nasa sur une mission de l'ESA)
        mots_cles_modele = hashtags_du_sujet(mots_cles_modele, [d['sujet'], actu['sujet']] + [p['dit'] for p in d['phrases']], serie['hashtags_permis'])
        d['hashtags'] = mots_cles_modele
    tags = ' '.join(list(dict.fromkeys(list(serie['tags']) + ['#' + A.normaliser(h) for h in mots_cles_modele if A.normaliser(h) and A.normaliser(h) not in A.HORS_LIGNE]))[:5])  # 5 au plus (15/12/2026 : le Média Positif en met 5, geccoapp 4 à 5)
    tk = f"{sans_tirets(d['legende_tiktok'])}\n\n{sources}\n{credits}\n\n{tags}"
    appel = (f"Tape « {d['sujet']} » dans Flit et joue seul, ou en soirée quiz sur la télé avec tes amis (flitnco.com/soiree-quiz)."
             if serie.get('jeu') else f"Tape « {d['sujet']} » dans Flit : Flit lit les sources, écrit tes questions et vérifie chaque réponse.")
    ig = f"{sans_tirets(d['legende_instagram'])}\n\n{appel}\n\n{sources_ig}\n{credits}\n\n{tags}"
    if serie.get('jeu'):
        tk = f"{sans_tirets(d['legende_tiktok'])}\n\n{appel}\n\n{sources}\n{credits}\n\n{tags}"
    appel_yt = f"Tape « {d['sujet']} » dans Flit et joue seul, ou en soirée quiz sur la télé avec tes amis."
    if reserve:  # légendes écrites et relues à la main : sans_tirets écraserait leurs lignes vides
        appel = serie['appel'].format(sujet=d['sujet'])
        tk = f"{d['legende_tiktok']}\n\n{sources}\n{credits}\n\n{tags}"
        ig = f"{d['legende_instagram']}\n\n{appel}\n\n{sources_ig}\n{credits}\n\n{tags}"
    if TIRETS.search(tk) or TIRETS.search(ig):
        raise RuntimeError('tiret dans une légende')
    son = sons[d['son']] if isinstance(d.get('son'), int) and 0 <= d['son'] < len(sons) else (sons[0] if sons else None)
    essai = os.environ.get('FLIT_PUBLIER', 'oui') != 'oui'
    if not essai:  # dès ici, un échec ne doit plus jamais donner lieu à une autre vidéo le même jour (evenement.main)
        e0 = etat_lire()
        e0[serie['cle'] + '_envoi'], e0[serie['cle'] + '_envoi_a'] = actu['sujet'], datetime.datetime.now(datetime.timezone.utc).isoformat()
        if reserve:
            e0[serie['cle'] + '_envoi_reserve'] = d['id']
        etat_ecrire(e0)
    # Les réseaux de la série (reseaux_de) : TikTok, Instagram et LinkedIn par défaut ; le Short actu ciné (short.py) ne part que sur YouTube
    reseaux = reseaux_de(serie)
    # YouTube (fondateur, 11/12/2026) : la même vidéo en Short, si reglages.json l'allume ; éteint, on ne téléverse rien pour lui
    yt = (Y.titre(d['titre_tiktok']), Y.description(d['legende_tiktok'], appel_yt, actu['sources'], credits, [t for t in tags.split() if t], actu=not reserve),
          Y.mots_cles(d.get('hashtags') or [], d['sujet'], actu=not reserve))
    vers_youtube = Y.allume() and not essai and reseau_voulu('youtube')
    if not essai and not (vers_youtube or {'tiktok', 'instagram', 'linkedin'} & set(reseaux)):
        raise RuntimeError('aucun réseau allumé pour cette vidéo : rien à publier')
    media = mp4 if essai else pfm_envoyer(mp4)
    conf_tk = {'title': sans_tirets(d['titre_tiktok'])[:90], 'privacy_status': 'public', 'allow_comment': True, 'allow_duet': True, 'allow_stitch': True,
               'disclose_your_brand': True, 'disclose_branded_content': False}
    if son:
        conf_tk['music_sound_info'] = {'music_sound_id': son['id'], 'music_sound_volume': 14, 'video_original_sound_volume': 100}
    legende_li = None
    if 'linkedin' in reseaux:
        legende_li = L.legende_ecrite(d['legende_linkedin'], d['sujet'], actu['sources']) if reserve else L.legende_video(d, d['sujet'], actu['sources'])
    envoi = diffuser(serie, media, tk, conf_tk, ig, ig_p, yt, legende_li)
    id_tk, id_ig, id_yt, id_li, erreurs = envoi['tiktok'], envoi['instagram'], envoi['youtube'], envoi['linkedin'], envoi['erreurs']
    yt_titre, yt_description, yt_tags = yt
    raison_tk = envoi['tiktok_raison']
    e = etat_lire()
    e[serie['cle']] = {'format': 'video', 'tiktok': id_tk, 'instagram': id_ig, 'youtube': id_yt, 'linkedin': id_li, 'erreurs': erreurs, 'legende_linkedin': legende_li,
                  'heures': envoi['heures'],
                  'youtube_titre': yt_titre, 'youtube_description': yt_description, 'youtube_mots_cles': yt_tags,
                  'tiktok_raison': raison_tk, 'actu': actu['sujet'], 'duree': duree, 'son': son, 'comptes': trouves,
                  'texte': [p['dit'] for p in d['phrases']], 'legende_tiktok': tk, 'legende_instagram': ig, 'fichier': os.path.relpath(mp4, RACINE),
                  'controle': controle, 'plans': [{k: c[k] for k in ('source', 'titre', 'page', 'licence', 'auteur')} for c in plans_utilises]}
    if reserve:
        e[serie['cle']].update(reserve=d['id'], reserve_raison=d['raison'])
    etat_ecrire(e)
    log('VIDÉO', json.dumps({k: e[serie['cle']][k] for k in ('tiktok', 'instagram', 'youtube', 'linkedin', 'actu', 'duree', 'erreurs')}, ensure_ascii=False))
    return e[serie['cle']]


if __name__ == '__main__':
    passage('vidéo', main)
