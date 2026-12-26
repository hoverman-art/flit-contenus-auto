"""La chaîne YouTube de Flit (fondateur, 11/12/2026 : « pour les posts automatiques, j'ai ajouté la chaîne YouTube »). Le compte est
connecté dans Post for Me (« Flit Quiz - Culture & Fait insolite ») : une vidéo verticale de moins de 3 minutes y devient un Short.
Ce module écrit le titre, la description (abonnement aux trois comptes, liens de l'app et du site, sources, crédits), les mots clés,
et envoie le Short par Post for Me. Rien ne part tant que `youtube_publier` vaut false dans reglages.json (le fondateur voit le premier
Short avant). Aucune clé ici : celle de Post for Me vient du secret POST_FORME, comme pour TikTok et Instagram.
Fondateur, 15/12/2026 au soir : YouTube ne reçoit QUE le montage vidéo de la chaîne (video.py : voix Fenrir, sous titres mot à mot, habillages),
jamais le diaporama des slides d'un carrousel (« on a publié un short du carrousel, pas un montage TTS viral »)."""
import json, os, re
from commun import RACINE, TIRETS, heure_utc, log, pfm_publier, sans_tirets, verifier_sensible

YOUTUBE = 'spc_zpap50lRcYnAX2qhxBrW6'  # Flit Quiz, Culture & Fait insolite (UCs76kIR98FPprphZVDtmCgA)
HEURE = (19, 30)        # après TikTok (18 h 49) et Instagram (19 h 15), heure de Paris
CATEGORIE = '27'        # Éducation (videoCategories de YouTube) : un fait sourcé qu'on apprend
APP_STORE = 'https://apps.apple.com/app/id6765675381'
SITE, SOIREE = 'https://flitnco.com', 'https://flitnco.com/soiree-quiz'
MOTS_CLES = ['Flit', 'quiz', 'culture', 'actu du jour', 'cinéma', 'séries', 'soirée quiz', 'Shorts']
# Ce que l'app fait aujourd'hui, rien de plus (pas de visite ni de récit d'un lieu : retirés de l'app le 04/12/2026)
MOTS_ACTU = {'actu du jour', 'cinéma', 'séries'}  # jamais sur une vidéo de la réserve : ce n'est pas une actualité
ABONNEMENT = ("Abonne toi pour l'actu culture du moment, sourcée, à chaque Short.\n"
              "TikTok : https://www.tiktok.com/@flitquiz1\n"
              "Instagram : https://www.instagram.com/quiz_flit_app")
PLAY = 'https://play.google.com/store/apps/details?id=com.flitnco.app'  # en ligne depuis le 24/12/2026
ABONNEMENT_CULTURE = ABONNEMENT.replace("l'actu culture du moment, sourcée, à chaque Short", 'une histoire vraie et sourcée à chaque Short')
APP = (f"Flit Quiz, le quiz de culture territoriale sourcé, sur l'App Store : {APP_STORE}\n"
       f"Sur Google Play : {PLAY}\n"
       f"Soirée quiz sur la télé avec tes amis : {SOIREE}\n"
       f"Le site : {SITE}")


def reglages():
    p = os.path.join(RACINE, 'reglages.json')
    return json.load(open(p)) if os.path.exists(p) else {}


def allume():
    """Vrai seulement si le fondateur a allumé la publication YouTube dans le dépôt (reglages.json). Tout autre valeur que le booléen
    true laisse éteint : l'oubli échoue fermé."""
    return reglages().get('youtube_publier') is True


def short_allume():
    """Le Short « actu ciné du jour » (short.py) a son propre réglage : YouTube allumé pour les posts ne le rallume pas (15/12/2026)."""
    return reglages().get('short_publier') is True


def titre(t):
    """Le titre du Short : 100 caractères au plus pour YouTube, #Shorts compris, sans tiret ni chevron (YouTube refuse < et >)."""
    t = re.sub(r'[<>]', '', sans_tirets(t or '')).strip()
    t = re.sub(r'\s*#\w+', '', t).strip()
    if len(t) > 90:
        t = t[:90].rsplit(' ', 1)[0].rstrip(' ,;:')
    return f'{t} #Shorts'


def sans_arobases(t):
    """Sur YouTube, « @nom » désigne une chaîne YouTube : les mentions de comptes TikTok ou Instagram perdent leur arobase."""
    return re.sub(r'(?<![\w@])@(?=\w)', '', t or '')


def description(legende, appel, sources, credits, hashtags, actu=True):
    """La description : la nouvelle, l'appel à jouer, l'abonnement, les liens, puis les sources et les crédits des images."""
    tags = ' '.join({t.lower(): t for t in reversed(['#Shorts'] + [h if h.startswith('#') else '#' + h for h in hashtags if h])}.values())
    tags = ' '.join(reversed(tags.split()))  # « #Shorts » une seule fois, quelle que soit sa casse, et en tête
    blocs = [sans_tirets(legende), appel, ABONNEMENT if actu else ABONNEMENT_CULTURE, APP, f'{sans_arobases(sources)}\n{credits}', tags]
    d = '\n\n'.join(b.strip() for b in blocs if b and b.strip())
    d = re.sub(r'[<>]', '', d)
    if TIRETS.search(d):
        raise RuntimeError('tiret dans la description YouTube')
    return d[:4800]


def mots_cles(hashtags, sujet='', actu=True):
    """Les mots clés (snippet.tags) : 500 caractères au plus en tout chez YouTube."""
    vus, total = [], 0
    for m in [sujet] + [h.lstrip('#') for h in hashtags] + [m for m in MOTS_CLES if actu or m not in MOTS_ACTU]:
        m = sans_tirets(m or '').strip()
        if m and m.lower() not in [v.lower() for v in vus] and total + len(m) + 1 <= 450:
            vus.append(m)
            total += len(m) + 1
    return vus


def configuration(titre_, description_, tags, ia=False):
    """`ia` : l'étiquette « contenu modifié ou de synthèse » de YouTube, par son réglage. Absente, la configuration est celle de toujours."""
    return {'youtube': {'title': titre_, 'description': description_, 'tags': tags, 'category_id': CATEGORIE, 'default_language': 'fr',
                        'privacy_status': 'public', 'made_for_kids': False, 'embeddable': True, 'has_paid_product_placement': False,
                        **({'contains_synthetic_media': True} if ia else {})}}


def publier(media, titre_, description_, tags, quand=None, ia=False):
    """Envoie le Short. Rend l'identifiant du post, « essai » (FLIT_PUBLIER=non) ou « eteint » (reglages.json) : dans ces deux cas,
    rien ne part. `media` : l'adresse Post for Me de la vidéo déjà envoyée pour TikTok et Instagram, la même."""
    conf = configuration(titre_, description_, tags, ia)
    verifier_sensible(titre_, description_, tags)
    if not allume():
        log('YouTube : publication éteinte (reglages.json, youtube_publier) : rien n’est envoyé. Titre prêt :', titre_)
        return 'eteint'
    return pfm_publier(YOUTUBE, [{'url': media}], description_, conf, quand)


def heure():
    return heure_utc(*HEURE)
