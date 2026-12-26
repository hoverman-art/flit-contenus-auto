"""Le carrousel du jour, de A à Z : actus du jour, recoupement, photos libres, gabarit A (Claude Design) en HTML, rendu, légendes,
comptes identifiés, publication Instagram à 8 h 30, TikTok à 18 h 49 (heure de Paris) et LinkedIn (images). Jamais sur YouTube. Rien n'est publié si une étape échoue.
Le lundi, le mercredi, le vendredi (« 4 bonnes nouvelles culture », quatre actus) et le dimanche, et à la place d'un film qui n'est pas prêt
(fondateur, 26/12/2026 ; commun.au_programme et jour.py, qui le lance). Sa légende mène à un quiz qui existe dans Flit (semaine.quiz_de).
Essai seul : FLIT_PUBLIER=non python3 chaine/carrousel.py"""
import json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gabarits'))
import actus as A, comptes as C, gardes as K, images as I, linkedin as L, performance as P, semaine as S
from commun import (Attendu, RACINE, INSTAGRAM, LINKEDIN, TIKTOK, TIRETS, tenter, au_programme, cle_jour, creneau_tiktok, date_longue, dico, etape, etat_ecrire, etat_lire, heure_utc, historique_ajouter, lancer, oublier,
                    log, chrome, pfm_envoyer, pfm_publier, verifier_sensible)
from passage import passage
import gabarit_carrousel as G

HEURE_INSTAGRAM = (8, 30)        # comme Le Média Positif
# Sur TikTok, le soir (journal du 04/12 : 10 à 75 vues le matin et le midi, 445 à 767 le soir) ; 18 h 49 depuis le 08/12, l'heure de la
# vidéo de la Lune, le meilleur post du compte (770 vues), et le seul post du jour
TIKTOK_SOIR = [(18, 49), (19, 49), (20, 49)]


def preparer():
    cle = cle_jour()
    vendredi = au_programme() == 'carrousel_vendredi'  # « 4 bonnes nouvelles culture » (fondateur, 15/12/2026) : quatre actus, quatre photos
    os.makedirs(os.path.join(RACINE, 'sortie', cle), exist_ok=True)
    histoires = etape('histoires', lambda: A.enrichir(A.choisir(A.collecter(), n=10)))

    def actus_recoupees():  # moins que le minimum : rien n'est gardé, et la relance choisit d'autres histoires
        actus = A.rediger(histoires, garder=8)  # jusqu'à huit : les suivantes remplacent une actu sans photo libre (illustrer)
        if len(actus) < (4 if vendredi else 3):
            oublier('histoires')
            raise Attendu(f'seulement {len(actus)} actus recoupées : pas de carrousel {"de 4 bonnes nouvelles " if vendredi else ""}aujourd’hui')
        return actus
    actus = etape('actus', actus_recoupees)
    if vendredi:
        habiller = lambda a: A.habiller(a, date=f'LES 4 BONNES NOUVELLES CULTURE DU {date_longue()}', quoi="les 4 bonnes nouvelles culture du carrousel du vendredi")
        return illustrer(cle, actus, habiller, mini=4, maxi=4)
    return illustrer(cle, actus, lambda a: A.habiller(a))


def photos_des(actus, nom):
    """Le choix des photos libres (un seul appel au modèle) pour ces actus, gardé comme étape du jour."""
    def choisir():
        listes = [I.candidates(a.get('images') or [a['sujet']]) for a in actus]
        log('photos libres trouvées par actu :', {a['sujet']: len(c) for a, c in zip(actus, listes)})
        return I.choisir([a['phrase'] for a in actus], listes, combien=3)  # trois : les gardes en refusent
    return etape(nom, choisir)


def illustrer(cle, actus, habiller, px='', mini=3, maxi=5):
    """Photos, habillage et rendu d'un carrousel (actus du jour ; `px` préfixe les étapes et les fichiers).
    `actus` peut compter plus d'actus que le carrousel n'en montre (15/12/2026 : les suivantes prennent la place d'une actu sans photo libre)."""
    # Photos : une par actu, deux pour la première (la couverture en prend une autre)
    premieres, suivantes = actus[:maxi], actus[maxi:]
    choix = photos_des(premieres, f'{px}photos')
    dossier_img = os.path.join(RACINE, 'public', 'jour', cle)
    relatif = lambda f: os.path.relpath(f, os.path.join(RACINE, 'public'))

    def montrees(paires):
        """Les actus dont une photo montre le sujet, tête entière (gardes.py) : les autres sautent, une bonne actu les remplace."""
        sortie = []
        for a, cands in paires:
            prendre = lambda p: I.telecharger(p, os.path.join(dossier_img, f"{px}{re.sub('[^a-z0-9]', '', a['sujet'].lower())[:24]}{cands.index(p) + 1}.jpg"))
            pris = K.retenir(a, cands or [], prendre)
            if pris:
                sortie.append((a, pris, [p for p in cands if p is not pris[0]]))
            elif cands:
                log('actu sans photo juste, elle saute :', a['sujet'])
        return sortie
    gardees = montrees(zip(premieres, choix))
    if len(gardees) < mini and suivantes:
        log(f'{len(gardees)} actu(s) avec photo libre sur {len(premieres)} : on cherche pour les {len(suivantes)} suivante(s)')
        gardees += montrees(zip(suivantes, photos_des(suivantes, f'{px}photos_suite')))
    if len(gardees) < mini:
        oublier(f'{px}photos', f'{px}photos_suite')  # 15/12/2026 : le choix raté restait gardé, les deux relances rejouaient le même résultat vide
        raise Attendu(f'pas assez de photos libres et sûres ({len(gardees)} actu(s) sur {len(actus)}, {mini} au moins) : pas de carrousel aujourd’hui')
    gardees = gardees[:maxi]
    for a, (p, chemin, cadre), _ in gardees:
        a['photo_info'], a['photo'], a['credit'], a['cadre'] = p, relatif(chemin), I.credit(p), cadre
    premiere, pris, autres = gardees[0]
    # la couverture prend une autre photo du même sujet si elle passe les mêmes gardes, sinon la même
    ou = lambda p: os.path.join(dossier_img, f'{px}couverture.jpg')
    couv, couv_chemin, couv_cadre = (K.retenir(premiere, autres, lambda p: I.telecharger(p, ou(p)), bas=590, monte=0)
                                     or K.retenir(premiere, [pris[0]], lambda p: pris[1], bas=590, monte=0) or (pris[0], pris[1], {'pos': '50% 50%', 'ty': 0}))
    actus = [a for a, _, _ in gardees]
    habit = etape(f'{px}habit', lambda: avec_quiz(K.accroche(habiller(actus), actus[0], lambda: A.question(actus[0])), actus))
    jour = {
        'date': habit['date'],
        'couverture': {'photo': relatif(couv_chemin), 'zoom': 1, **couv_cadre, 'titre': habit['titre'], 'aussi': habit['aussi'], 'credit': I.credit(couv)},
        'actus': [{'rubrique': a['rubrique'], 'photo': a['photo'], 'zoom': 1, **a['cadre'], 'phrase': a['phrase'], 'detail': a['detail'],
                   'sources': a['sources'], 'credit': a['credit']} for a in actus],
        'sujet': habit['sujet_flit'],
    }
    return jour, actus, habit, rendre(cle, jour, f'{px}carrousel')


def avec_quiz(habit, actus):
    """Le sujet que le modèle propose ne se joue pas forcément : la légende ne nomme qu'un quiz qui existe dans Flit."""
    dit = lambda a: f"{a.get('sujet', '')} {a['phrase']} {a['detail']}"
    propose = habit.get('sujet_flit', '')
    habit['sujet_flit'], habit['quiz'] = S.quiz_de(propose, dit(actus[0]), actus[0]['rubrique'])
    log('quiz du carrousel :', habit['sujet_flit'], '(proposé par le modèle :', propose, ')')
    return habit


def rendre(cle, jour, nom='carrousel'):
    for vieux in (nom, f'{nom}_html'):  # un essai précédent, plus long, laisserait sa dernière diapo dans l'envoi (26/12/2026)
        shutil.rmtree(os.path.join(RACINE, 'sortie', cle, vieux), ignore_errors=True)
    pages = G.ecrire_jour(jour, os.path.join(RACINE, 'sortie', cle, f'{nom}_html'))
    sortie = os.path.join(RACINE, 'sortie', cle, nom)
    lancer(['node', os.path.join(RACINE, 'gabarits', 'rendu.mjs'), cle, os.path.dirname(pages[0]), sortie], env={**os.environ, 'FLIT_CHROME': chrome()})
    jpgs = sorted(os.path.join(sortie, f) for f in os.listdir(sortie) if f.endswith('.jpg'))
    if len(jpgs) != len(pages):
        raise RuntimeError('rendu incomplet')
    return jpgs


def noms_sources(actus):
    noms = []
    for a in actus:
        for s in re.sub(r'^Sources?\s*:\s*', '', a['sources']).split(','):
            s = s.strip()
            if s and s not in noms:
                noms.append(s)
    return noms


def legendes(jour, actus, habit, trouves):
    orgs_ig, orgs_tk = C.mentions(trouves, 'instagram'), C.mentions(trouves, 'tiktok')
    def ligne_sources(reseau):
        txt = 'Sources : ' + ', '.join(noms_sources(actus))
        pseudos = orgs_ig if reseau == 'instagram' else orgs_tk
        if pseudos:
            txt += '\nAvec ' + ', '.join('@' + p for p in pseudos)
        return txt
    credits = 'Images : ' + ' ; '.join(re.sub(r'^.*? : ', '', a['credit']) for a in [jour['couverture']] + jour['actus'])
    tags = ' '.join(habit['hashtags'])
    tk = f"{habit['legende_tiktok']}\n\n🎯 Le quiz : tape « {habit['sujet_flit']} » dans Flit ou sur flitnco.com/quiz\n\n{ligne_sources('tiktok')}\n{credits}\n\n{tags}"
    ig = (f"{habit['legende_instagram']}\n\nEnvie de tester ta culture ? Tape « {habit['sujet_flit']} » dans Flit ou sur flitnco.com/quiz et joue seul, ou en soirée "
          f"quiz sur la télé avec tes amis (flitnco.com/soiree-quiz).\n\n{ligne_sources('instagram')}\n{credits}\n\n{tags}")
    for t in (tk, ig):
        if TIRETS.search(t):
            raise RuntimeError('tiret dans une légende')
    return tk[:2150], ig[:2150], orgs_ig


def publier(jour, actus, habit, jpgs, heure_ig=HEURE_INSTAGRAM, creneaux_tk=TIKTOK_SOIR):
    orgs = sorted({o for a in actus[:3] for o in (a.get('organisations') or [])})
    trouves = etape('comptes', lambda: C.trouver(orgs))  # gardé : l'envoi rejoue exactement l'essai qu'on a regardé
    tk, ig, orgs_ig = legendes(jour, actus, habit, trouves)
    verifier_sensible(jour, habit)  # les textes des images, avant tout envoi (07/12)
    quand = heure_utc(*heure_ig)
    quand_tk, raison_tk = creneau_tiktok(creneaux_tk)
    log('TikTok :', raison_tk)
    essai = os.environ.get('FLIT_PUBLIER', 'oui') != 'oui'
    medias = [{'url': f if essai else pfm_envoyer(f)} for f in jpgs]
    # Un réseau qui refuse n'arrête personne (26/12/2026 : un refus d'Instagram après TikTok perdait l'état, et le passage suivant republiait)
    erreurs = {}
    id_tk = None if quand_tk == 'saute' else tenter(erreurs, 'tiktok', lambda: pfm_publier(TIKTOK, medias, tk, {'tiktok_business': {'title': habit['titre_tiktok'][:90], 'privacy_status': 'public',
                        'allow_comment': True, 'allow_duet': True, 'allow_stitch': True, 'disclose_your_brand': True, 'disclose_branded_content': False,
                        'auto_add_music': True}}, quand_tk))
    medias_ig = [dict(m) for m in medias]
    if orgs_ig:
        medias_ig[0]['tags'] = [{'id': p, 'type': 'user', 'platform': 'instagram', 'x': 0.5, 'y': 0.5} for p in orgs_ig]
    conf_ig = {'instagram': {'placement': 'timeline', **({'collaborators': orgs_ig} if orgs_ig else {})}}
    id_ig = tenter(erreurs, 'instagram', lambda: pfm_publier(INSTAGRAM, medias_ig, ig, conf_ig, quand))
    # LinkedIn (fondateur, 15/12/2026) : son refus ne bloque ni Instagram ni TikTok, déjà partis ou programmés. YouTube ne reçoit JAMAIS le
    # carrousel (fondateur, 15/12/2026 au soir : « on a publié un short du carrousel, pas un montage TTS viral ») : il ne reçoit que les films
    # (castor, documentaire, réserve), les mêmes que TikTok et le réel.
    sources = 'Sources : ' + ', '.join(noms_sources(actus))
    quand_li = heure_utc(*L.HEURE_CARROUSEL)
    legende_li = tenter(erreurs, 'linkedin', lambda: L.legende_carrousel(actus, habit, sources))
    id_li = tenter(erreurs, 'linkedin', lambda: L.publier(medias, legende_li, quand_li)) if legende_li else None
    if not (id_tk or id_ig or id_li):
        raise RuntimeError(f'le carrousel est refusé partout : {erreurs}')
    return {'format': 'carrousel', 'quiz': habit.get('quiz'), 'tiktok': id_tk, 'instagram': id_ig, 'linkedin': id_li,
            'heures': {'tiktok': quand_tk if quand_tk != 'saute' else None, 'instagram': quand, 'linkedin': quand_li},
            'tiktok_raison': raison_tk, 'comptes': trouves, 'legende_tiktok': tk, 'legende_instagram': ig,
            'legende_linkedin': legende_li, 'erreurs': erreurs}


def faire():
    """Le carrousel du jour, de la recherche à l'envoi. jour.py garantit qu'aucun autre post n'est parti aujourd'hui."""
    if not dico():  # sans lui, « Florence expose » devenait « Florence exposé » sur le Mac (26/12/2026)
        raise Attendu('dictionnaire français absent (paquet wfrench, ou etat_local/french) : les accents ne seraient pas sûrs')
    jour, actus, habit, jpgs = preparer()
    pub = publier(jour, actus, habit, jpgs)
    e = etat_lire()
    e['jour'] = jour
    e['actus'] = [{k: v for k, v in a.items() if k != 'textes'} for a in actus]
    e['textes_actus'] = [a['textes'] for a in actus]
    e['habit'] = habit
    e['carrousel'] = pub
    etat_ecrire(e)
    if pub['instagram'] != 'essai':
        historique_ajouter([a['sujet'] for a in actus])
        P.noter_suite('carrousel', actus[0]['sujet'])
    log('CARROUSEL', json.dumps({k: pub[k] for k in ('tiktok', 'instagram', 'linkedin', 'heures', 'tiktok_raison', 'comptes', 'erreurs')}, ensure_ascii=False))
    return pub


if __name__ == '__main__':      # seul, il ne publie jamais : la publication passe par jour.py
    os.environ['FLIT_PUBLIER'] = 'non'
    passage('carrousel', faire)
