"""Après chaque publication : lit le VRAI résultat (« processed » ne prouve rien, jeton Instagram expiré compris), republie tel quel, sans
collaborateur ni identification, un post Instagram refusé, et écrit le rapport du jour (rapports/JJMM.md) que le fondateur valide après
publication. Chaque publication n'est vérifiée qu'une fois son heure passée, et une seule fois. Lancé chaque jour (fondateur, 26/12/2026 : un
post par jour). UN post est attendu : celui prévu, ou celui qui a pris sa place (jour.py).
Au plus UN mail d'échec par jour (fondateur, 24/12/2026) : le bilan n'échoue que le soir (SOIR), une fois, si une publication prévue manque
vraiment, et pas si un passage a déjà prévenu ce jour là (passage.mail_du_jour). GitHub lance ces bilans avec 3 à 5 heures de retard (relevés
du 17 au 24/12 : la plupart entre minuit et 3 h) : avant midi, le bilan juge donc d'abord la VEILLE, sinon une absence ne se disait jamais.
Usage : python3 chaine/bilan.py"""
import datetime, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun, performance as P, reserve as R
from commun import PARIS, RACINE, au_programme, aujourdhui, cle_jour, en_ligne, en_service, etat_ecrire, etat_lire, log, pfm
from passage import mail_du_jour

ATTENDUS = [('carrousel', 'instagram'), ('video', 'tiktok'), ('video', 'instagram'), ('carrousel', 'tiktok'),
            ('carrousel', 'linkedin'), ('video', 'youtube'), ('video', 'linkedin'), ('short', 'youtube'), ('short', 'tiktok'), ('short', 'instagram')]  # YouTube : fondateur, 11/12/2026 ; seulement la vidéo montée, jamais le carrousel (15/12/2026)
NOMS = {'carrousel': 'Carrousel', 'video': 'Vidéo', 'short': 'Short actu cinéma et séries'}
SOIR = (22, 0)  # avant cette heure de Paris, un passage peut encore publier (17/12/2026 : le dernier est arrivé à 21 h 35) : rien n'est « manquant »
CLES = {'carrousel': 'carrousel', 'carrousel_vendredi': 'carrousel', 'castor': 'video', 'documentaire': 'video', 'video_info': 'video', 'video_evenement': 'video', 'video_reserve': 'video'}  # le contenu prévu → l'état


def attendu_aujourdhui(d=None):
    """La clé d'état du contenu prévu ce jour là (carrousel, video), ou None un jour sans post."""
    return CLES.get(au_programme(d))


def resultat(pid, essais=20):
    for _ in range(essais):
        r = pfm('GET', f'/v1/social-post-results?post_id={pid}').get('data', [])
        if r:
            return r[0]
        time.sleep(30)
    return None


def reparer_instagram(pid):
    """Republie un post Instagram refusé, sans collaborateur ni identification (le reste à l'identique)."""
    p = pfm('GET', f'/v1/social-posts/{pid}')
    conf = p.get('platform_configurations') or {}
    if 'instagram' in conf:
        conf['instagram'].pop('collaborators', None)
    medias = [{k: v for k, v in m.items() if k in ('url', 'thumbnail_url', 'thumbnail_timestamp_ms') and v} for m in p.get('media') or []]
    neuf = pfm('POST', '/v1/social-posts', {'caption': p['caption'], 'social_accounts': [s['id'] if isinstance(s, dict) else s for s in p['social_accounts']],
                                             'media': medias, 'platform_configurations': conf})
    return neuf.get('id')


def lien(platform_data):
    """L'adresse du post publié. Pour TikTok, Post for Me rend celle du PROFIL : l'identifiant (« p_pub_url~v2.N » pour des photos,
    « v_pub_url~v2.N » pour une vidéo) donne celle du post (18/12/2026)."""
    p = platform_data or {}
    url, pid = p.get('url') or '', str(p.get('id') or '')
    m = re.fullmatch(r'([pv])_pub_url~v2\.(\d{12,})', pid)
    if m and re.fullmatch(r'https://www\.tiktok\.com/@[\w.]+/?', url):
        return f"{url.rstrip('/')}/{'photo' if m.group(1) == 'p' else 'video'}/{m.group(2)}"
    return url


def heure_passee(iso, maintenant):
    return not iso or datetime.datetime.fromisoformat(iso.replace('Z', '+00:00')) <= maintenant + datetime.timedelta(minutes=5)


def jours_a_juger():
    """La veille d'abord, tant que son soir n'a pas été jugé (un bilan du soir arrivé après minuit), puis aujourd'hui."""
    d = aujourdhui()
    veille = d - datetime.timedelta(days=1)
    if commun.maintenant().hour < 12 and attendu_aujourdhui(veille) and not etat_lire(cle_jour(veille)).get('soir_juge'):
        return [veille, d]
    return [d]


def main():
    if not en_service():
        return
    rouges = [m for m in [juger(d) for d in jours_a_juger()] if m]
    if rouges:
        sys.exit(' ; '.join(rouges))


def juger(jour):
    """Le bilan d'un jour. Rend le message d'échec s'il faut prévenir le fondateur par un mail, sinon None."""
    cle, le_jour_meme = cle_jour(jour), jour == aujourdhui()
    e = etat_lire(cle)
    prevu = attendu_aujourdhui(jour)
    maintenant = commun.maintenant().astimezone(datetime.timezone.utc)
    h = commun.maintenant()
    soir = not le_jour_meme or (h.hour, h.minute) >= SOIR
    rapport = os.path.join(RACINE, 'rapports', f'{cle}.md')
    os.makedirs(os.path.dirname(rapport), exist_ok=True)
    if not os.path.exists(rapport):
        open(rapport, 'w').write(f'# Contenu automatique du {cle[:2]}/{cle[2:]}\n\nÀ valider par le fondateur après publication.\n')
    lignes, manques = [], e.setdefault('manques', [])
    if le_jour_meme and h.hour >= 21 and not e.get('concept_rapporte'):  # le soir : la vidéo du jour a rejoint la série
        t = P.rapport(P.lire())
        if t:
            open(rapport, 'a').write(t)
            e['concept_rapporte'] = True
    for quoi in ('carrousel', 'video', 'short'):
        pub = e.get(quoi)
        if not pub:
            if quoi != prevu or e.get('carrousel') or e.get('video'):  # pas au programme, ou un autre contenu a pris sa place
                continue
            if soir and not e.get(f'{quoi}_absence_signalee'):
                lignes.append(f'- {NOMS[quoi]} : AUCUNE publication ce jour là')
                lignes += [f"  - {p['heure']}{' à ' + p['dernier'] if p.get('dernier') else ''} : {p['cause']}" for p in e.get('passages') or []]
                manques.append(f'{NOMS[quoi]} : aucune publication')
                e[f'{quoi}_absence_signalee'] = True
            continue
        if not pub.get('rapporte'):
            with open(rapport, 'a') as f:
                f.write(f'\n## {NOMS[quoi]}\n\n')
                if pub.get('a_la_place'):
                    f.write(f"À la place du contenu prévu. Cause : {pub['a_la_place']}\n\n")
                if pub.get('reserve'):
                    f.write(f"Vidéo de la RÉSERVE (« {pub['reserve']} »), à la place de la vidéo du jour. Cause : {pub.get('reserve_raison', '')}\n\n")
                if quoi == 'carrousel' or pub.get('format') == 'carrousel':
                    j = pub.get('jour') or e.get('jour', {})
                    f.write('Slides : ' + ' | '.join(a['phrase'] for a in j.get('actus', [])) + '\n')
                else:
                    f.write(f'Actu : {pub.get("actu")}, {pub.get("duree")} s, son : {(pub.get("son") or {}).get("titre", "aucun")}\n\nTexte lu : '
                            + ' '.join(pub.get('texte', [])) + '\n')
                    av = (pub.get('controle') or {}).get('avis') or {}
                    if av.get('erreur'):
                        f.write('\nAvis du modèle avant l’envoi : indisponible (la vidéo est partie après le contrôle mesuré)\n')
                    elif av:
                        f.write(f'\nAvis du modèle avant l’envoi : accroche {av.get("note_accroche") or "?"}/10 ({av.get("accroche", "")})\n'
                                + ''.join(f'\n- à revoir à {x["instant"]} : {x["detail"]}' for x in av.get('a_revoir', []))
                                + ''.join(f'\n- conseil : {c}' for c in av.get('conseils', [])) + '\n')
                f.write(f'\nTikTok : {pub.get("tiktok_raison", "")}\n\nComptes identifiés : {json.dumps(pub.get("comptes", {}), ensure_ascii=False)}\n')
                if pub.get('youtube_titre'):
                    etat_yt = {'eteint': 'éteint (reglages.json), rien n’est parti', 'essai': 'essai'}.get(pub.get('youtube'), 'envoyé')
                    f.write(f'\nYouTube ({etat_yt}) : {pub["youtube_titre"]}\n\n```\n' + pub.get('youtube_description', '') + '\n```\n')
                if pub.get('erreurs'):
                    f.write('\nRéseaux REFUSÉS (les autres sont partis) : ' + json.dumps(pub['erreurs'], ensure_ascii=False) + '\n')
                f.write('\nLégende TikTok :\n\n```\n' + pub.get('legende_tiktok', '') + '\n```\n\nLégende Instagram :\n\n```\n' + pub.get('legende_instagram', '') + '\n```\n')
            manques += [f'{quoi} {r} : refusé' for r in pub.get('erreurs') or {}]
            pub['rapporte'] = True
    for quoi, reseau in ATTENDUS:
        pub = e.get(quoi) or {}
        pid = en_ligne(pub.get(reseau))  # un post retiré à la main n'est plus cherché (07/12)
        if not pid or pid in ('essai', 'eteint') or f'{reseau}_ok' in pub or not heure_passee((pub.get('heures') or {}).get(reseau), maintenant):
            continue
        r = resultat(pid)
        ok = bool(r and r.get('success'))
        if not ok and reseau == 'instagram' and not pub.get('instagram_reparation'):
            log('Instagram refusé : republication sans collaborateur ni identification')
            nid = reparer_instagram(pid)
            pub['instagram_reparation'] = nid
            r = resultat(nid)
            ok = bool(r and r.get('success'))
        url = lien((r or {}).get('platform_data'))
        pub[f'{reseau}_url'], pub[f'{reseau}_ok'] = url, ok
        if not ok:
            manques.append(f'{quoi} {reseau} : échec')
        repare = ' (republié sans collaborateur)' if ok and pub.get('instagram_reparation') and reseau == 'instagram' else ''
        lignes.append(f'- {quoi} {reseau} : {"publié" + repare if ok else "ÉCHEC"} {url} {"" if ok else str((r or {}).get("error") or "sans résultat")[:300]}')
        e[quoi] = pub
    if prevu and soir and not e.get('reserve_signalee'):  # une réserve presque vide : prévenir avant le jour où elle manquera
        reste = len(R.disponibles(jour))
        if reste < R.MINI:
            lignes.append(f'- RÉSERVE : plus que {reste} vidéo(s) de secours utilisable(s), il faut en écrire de nouvelles (dossier reserve/)')
            print(f'::warning title=Réserve de vidéos::plus que {reste} vidéo(s) de secours')
        e['reserve_signalee'] = True
    e['soir_juge'] = soir
    etat_ecrire(e, cle)
    prevenir = bool(manques) and soir and mail_du_jour('bilan', ' ; '.join(manques), cle)
    if manques and soir and not prevenir:
        log('manques du jour, déjà annoncés par le mail de ce jour là :', ' ; '.join(manques))
    if lignes:
        with open(rapport, 'a') as f:
            f.write(f'\n### Vérification de {h:%H h %M}\n\n' + '\n'.join(lignes) + '\n')
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        open(os.environ['GITHUB_STEP_SUMMARY'], 'a').write(open(rapport).read())
    log(cle, ':', '\n'.join(lignes) or 'rien à vérifier pour l’instant')
    return f'{cle[:2]}/{cle[2:]} : ' + ' ; '.join(manques) if prevenir else None


if __name__ == '__main__':
    main()
