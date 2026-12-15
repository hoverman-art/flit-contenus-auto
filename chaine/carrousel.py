"""Le carrousel du mardi, de A à Z : actus du jour, recoupement, photos libres, gabarit A (Claude Design) en HTML, rendu, légendes,
comptes identifiés, publication Instagram à 8 h 30 et TikTok à 18 h 49 (heure de Paris). Rien n'est publié si une étape échoue.
Depuis le 08/12/2026 (fondateur : « il ne faut pas poster tous les jours »), le carrousel ne part que le mardi, puis aussi le vendredi à
l'essai depuis le 15/12/2026 (« 4 bonnes nouvelles culture », quatre actus) (commun.au_programme).
Usage : python3 chaine/carrousel.py        (FLIT_PUBLIER=non pour un essai sans publication)"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gabarits'))
import actus as A, comptes as C, diaporama as D, images as I, linkedin as L, performance as P, youtube as Y
from commun import (RACINE, INSTAGRAM, LINKEDIN, TIKTOK, TIRETS, tenter, au_programme, cle_jour, creneau_tiktok, date_longue, en_service, etape, etat_ecrire, etat_lire, heure_utc, historique_ajouter, lancer, oublier,
                    log, chrome, pfm_envoyer, pfm_publier, prevu, verifier_sensible)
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
            raise RuntimeError(f'seulement {len(actus)} actus recoupées : pas de carrousel {"de 4 bonnes nouvelles " if vendredi else ""}aujourd’hui')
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
        return I.choisir([a['phrase'] for a in actus], listes, combien=2)
    return etape(nom, choisir)


def illustrer(cle, actus, habiller, px='', mini=3, maxi=5):
    """Photos, habillage et rendu d'un carrousel (actus du jour ; `px` préfixe les étapes et les fichiers).
    `actus` peut compter plus d'actus que le carrousel n'en montre (15/12/2026 : les suivantes prennent la place d'une actu sans photo libre)."""
    # Photos : une par actu, deux pour la première (la couverture en prend une autre)
    premieres, suivantes = actus[:maxi], actus[maxi:]
    choix = photos_des(premieres, f'{px}photos')
    gardees = [(a, c) for a, c in zip(premieres, choix) if c]
    if len(gardees) < mini and suivantes:
        log(f'{len(gardees)} actu(s) avec photo libre sur {len(premieres)} : on cherche pour les {len(suivantes)} suivante(s)')
        gardees += [(a, c) for a, c in zip(suivantes, photos_des(suivantes, f'{px}photos_suite')) if c]
    if len(gardees) < mini:
        oublier(f'{px}photos', f'{px}photos_suite')  # 15/12/2026 : le choix raté restait gardé, les deux relances rejouaient le même résultat vide
        raise RuntimeError(f'pas assez de photos libres et sûres ({len(gardees)} actu(s) sur {len(actus)}, {mini} au moins) : pas de carrousel aujourd’hui')
    gardees = gardees[:maxi]
    dossier_img = os.path.join(RACINE, 'public', 'jour', cle)
    for k, (a, c) in enumerate(gardees):
        a['photo_info'] = c[0]
        a['photo'] = os.path.relpath(I.telecharger(c[0], os.path.join(dossier_img, f'{px}actu{k + 1}.jpg')), os.path.join(RACINE, 'public'))
        a['credit'] = I.credit(c[0])
    premiere, cands = gardees[0]
    couv = cands[1] if len(cands) > 1 else cands[0]
    couv_photo = os.path.relpath(I.telecharger(couv, os.path.join(dossier_img, f'{px}couverture.jpg')), os.path.join(RACINE, 'public'))
    actus = [a for a, _ in gardees]
    habit = etape(f'{px}habit', lambda: habiller(actus))
    jour = {
        'date': habit['date'],
        'couverture': {'photo': couv_photo, 'zoom': 1, 'pos': '50% 45%', 'titre': habit['titre'], 'aussi': habit['aussi'], 'credit': I.credit(couv)},
        'actus': [{'rubrique': a['rubrique'], 'photo': a['photo'], 'pos': '50% 50%', 'zoom': 1, 'ty': -300, 'phrase': a['phrase'], 'detail': a['detail'],
                   'sources': a['sources'], 'credit': a['credit']} for a in actus],
        'sujet': habit['sujet_flit'],
    }
    return jour, actus, habit, rendre(cle, jour, f'{px}carrousel')


def rendre(cle, jour, nom='carrousel'):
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
    tk = f"{habit['legende_tiktok']}\n\n{ligne_sources('tiktok')}\n{credits}\n\n{tags}"
    ig = (f"{habit['legende_instagram']}\n\nEnvie de tester ta culture ? Tape « {habit['sujet_flit']} » dans Flit et joue seul, ou en soirée "
          f"quiz sur la télé avec tes amis (flitnco.com/soiree-quiz).\n\n{ligne_sources('instagram')}\n{credits}\n\n{tags}")
    for t in (tk, ig):
        if TIRETS.search(t):
            raise RuntimeError('tiret dans une légende')
    return tk[:2150], ig[:2150], orgs_ig


def publier(jour, actus, habit, jpgs, heure_ig=HEURE_INSTAGRAM, creneaux_tk=TIKTOK_SOIR):
    orgs = sorted({o for a in actus[:3] for o in (a.get('organisations') or [])})
    trouves = C.trouver(orgs)
    tk, ig, orgs_ig = legendes(jour, actus, habit, trouves)
    verifier_sensible(jour, habit)  # les textes des images, avant tout envoi (07/12)
    quand = heure_utc(*heure_ig)
    quand_tk, raison_tk = creneau_tiktok(creneaux_tk)
    log('TikTok :', raison_tk)
    essai = os.environ.get('FLIT_PUBLIER', 'oui') != 'oui'
    medias = [{'url': f if essai else pfm_envoyer(f)} for f in jpgs]
    id_tk = None if quand_tk == 'saute' else pfm_publier(TIKTOK, medias, tk, {'tiktok_business': {'title': habit['titre_tiktok'][:90], 'privacy_status': 'public',
                        'allow_comment': True, 'allow_duet': True, 'allow_stitch': True, 'disclose_your_brand': True, 'disclose_branded_content': False,
                        'auto_add_music': True}}, quand_tk)
    medias_ig = [dict(m) for m in medias]
    if orgs_ig:
        medias_ig[0]['tags'] = [{'id': p, 'type': 'user', 'platform': 'instagram', 'x': 0.5, 'y': 0.5} for p in orgs_ig]
    conf_ig = {'instagram': {'placement': 'timeline', **({'collaborators': orgs_ig} if orgs_ig else {})}}
    id_ig = pfm_publier(INSTAGRAM, medias_ig, ig, conf_ig, quand)
    # YouTube et LinkedIn (fondateur, 15/12/2026) : un refus de l'un ne bloque ni l'autre ni Instagram et TikTok, déjà partis ou programmés
    erreurs = {}
    sources = 'Sources : ' + ', '.join(noms_sources(actus))
    quand_yt, quand_li = Y.heure(), heure_utc(*L.HEURE_CARROUSEL)
    id_yt = tenter(erreurs, 'youtube', lambda: publier_short(jour, actus, habit, jpgs, sources, quand_yt, essai))
    id_li = tenter(erreurs, 'linkedin', lambda: L.publier(medias, L.legende_carrousel(actus, habit, sources), quand_li))
    return {'format': 'carrousel', 'tiktok': id_tk, 'instagram': id_ig, 'youtube': id_yt, 'linkedin': id_li,
            'heures': {'tiktok': quand_tk if quand_tk != 'saute' else None, 'instagram': quand, 'youtube': quand_yt, 'linkedin': quand_li},
            'tiktok_raison': raison_tk, 'comptes': trouves, 'legende_tiktok': tk, 'legende_instagram': ig,
            'legende_linkedin': L.legende_carrousel(actus, habit, sources), 'erreurs': erreurs}


def publier_short(jour, actus, habit, jpgs, sources, quand, essai):
    """Le Short YouTube du carrousel : les slides en vidéo verticale avec la voix Fenrir. Éteint (reglages.json) : rien n'est construit ni envoyé."""
    if not Y.allume():
        return Y.publier(None, habit['titre_tiktok'], '', [], quand)
    mp4 = D.construire(jour, habit, jpgs, os.path.join(RACINE, 'sortie', cle_jour(), 'short_carrousel'))
    credits = 'Images : ' + ' ; '.join(re.sub(r'^.*? : ', '', a['credit']) for a in [jour['couverture']] + jour['actus'])
    appel = f"Tape « {habit['sujet_flit']} » dans Flit et joue seul, ou en soirée quiz sur la télé avec tes amis."
    tags = [h for h in habit['hashtags'] if h]
    description = Y.description(habit['legende_tiktok'], appel, sources, credits, tags)
    media = mp4 if essai else pfm_envoyer(mp4)
    return Y.publier(media, Y.titre(habit['titre_tiktok']), description, Y.mots_cles(tags, habit['sujet_flit']), quand)


def main():
    if not en_service() or not prevu('carrousel', 'carrousel_vendredi'):
        return
    e = etat_lire()
    if e.get('carrousel', {}).get('instagram') not in (None, 'essai') and os.environ.get('FLIT_PUBLIER', 'oui') == 'oui':
        log('carrousel déjà publié aujourd’hui :', e['carrousel']); return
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
    log('CARROUSEL', json.dumps({k: pub[k] for k in ('tiktok', 'instagram', 'youtube', 'linkedin', 'heures', 'tiktok_raison', 'comptes', 'erreurs')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
