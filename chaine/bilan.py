"""Après chaque publication : lit le VRAI résultat (« processed » ne prouve rien, jeton Instagram expiré compris), répare un réel ou un
carrousel Instagram refusé à cause de l'invitation en collaborateur (republié tel quel, sans elle), et écrit le rapport du jour
(rapports/JJMM.md) que le fondateur valide après publication. Un échec qui reste fait échouer le job : GitHub prévient par e-mail.
Usage : python3 chaine/bilan.py carrousel|video"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import DEBUT, RACINE, aujourdhui, cle_jour, en_service, etat_ecrire, etat_lire, log, pfm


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


def main(quoi):
    if not en_service():
        return
    e = etat_lire()
    pub = e.get(quoi)
    if not pub and aujourdhui() < DEBUT:
        log(f'la chaîne publie à partir du {DEBUT:%d/%m} : rien à vérifier'); return
    if not pub:
        raise RuntimeError(f'aucun {quoi} publié aujourd’hui (voir le journal du job du matin ou du soir)')
    lignes, echecs = [], 0
    for reseau in ('tiktok', 'instagram'):
        pid = pub.get(reseau)
        if not pid or pid == 'essai':
            continue
        r = resultat(pid)
        ok = bool(r and r.get('success'))
        if not ok and reseau == 'instagram' and 'collaborators' in json.dumps(pfm('GET', f'/v1/social-posts/{pid}').get('platform_configurations') or {}):
            log('Instagram refusé avec un collaborateur : republication sans lui')
            nid = reparer_instagram(pid)
            pub['instagram_reparation'] = nid
            r = resultat(nid)
            ok = bool(r and r.get('success'))
        url = ((r or {}).get('platform_data') or {}).get('url') or ''
        pub[f'{reseau}_url'] = url
        pub[f'{reseau}_ok'] = ok
        echecs += not ok
        lignes.append(f'- {quoi} {reseau} : {"publié" if ok else "ÉCHEC"} {url} {"" if ok else str((r or {}).get("error") or "sans résultat")[:300]}')
    e[quoi] = pub
    etat_ecrire(e)
    rapport = os.path.join(RACINE, 'rapports', f'{cle_jour()}.md')
    os.makedirs(os.path.dirname(rapport), exist_ok=True)
    if not os.path.exists(rapport):
        open(rapport, 'w').write(f'# Contenu automatique du {cle_jour()[:2]}/{cle_jour()[2:]}\n\nÀ valider par le fondateur après publication.\n')
    with open(rapport, 'a') as f:
        f.write(f'\n## {quoi.capitalize()}\n\n' + '\n'.join(lignes) + '\n')
        if quoi == 'carrousel':
            j = e.get('jour', {})
            f.write('\nActus : ' + ' | '.join(a['phrase'] for a in j.get('actus', [])) + '\n')
        else:
            f.write('\nTexte lu : ' + ' '.join(pub.get('texte', [])) + '\n')
        f.write('\nComptes identifiés : ' + json.dumps(pub.get('comptes', {}), ensure_ascii=False) + '\n')
        f.write('\nLégende TikTok :\n\n```\n' + pub.get('legende_tiktok', '') + '\n```\n')
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        open(os.environ['GITHUB_STEP_SUMMARY'], 'a').write(open(rapport).read())
    log('\n'.join(lignes))
    if echecs:
        sys.exit(f'{echecs} publication(s) en échec')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'carrousel')
