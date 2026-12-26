"""Le pilote du documentaire de la semaine. Chaque étape reprend ce qui est déjà fait (documentaires/auto, scenes/episodes, medias) : un passage coupé,
ou le passage du lendemain, continue. Rien ici ne publie (doc_envoi.py s'en charge le jeudi).
  sujet [faits|texte|documents]    la question de la semaine (documentaires/demande.json l'impose), son texte prouvé, ses documents, son découpage
  voix     la voix gratuite et son minutage
  reste    les dessins à calculer, pour la matrice de GitHub : images=["a","b"]
  juger    <dossier des images reçues> : découpe, encre, et un regard du modèle ; ce qui est refusé repart avec un autre tirage
  ecran    chaque texte de chaque plan se lit il ? quelques secondes par plan, avant les heures de calcul
  finir    montage, contrôles, légendes, film rangé dans medias/pret/<id>/"""
import glob, json, os, re, shutil, subprocess, sys, time
import commun, doc_epoque as E, doc_modele as M, doc_regles as R
from commun import RACINE, log

AUTO = os.path.join(RACINE, 'documentaires', 'auto'); COURANT = os.path.join(AUTO, 'courant.json'); DEMANDE = os.path.join(RACINE, 'documentaires', 'demande.json')
ESSAIS = 2                      # tirages d'un même dessin avant qu'un dessin réussi prenne sa place (un passage en fait deux)


def lire(f, defaut=None): return json.load(open(f)) if os.path.exists(f) else defaut
def courant(): return lire(COURANT) or sys.exit('aucun documentaire en cours')
def fiche(c=None): return os.path.join(AUTO, (c or courant())['id'] + '.json')
def episode_f(): return fiche().replace('.json', '.episode.json')
def image_f(ident, nom): return os.path.join(RACINE, 'scenes', 'episodes', ident, nom)


def demande(d):
    """La question imposée par documentaires/demande.json, tant qu'elle n'est pas sortie ; ensuite la semaine choisit la sienne."""
    return {} if d.get('id') in {x['id'] for x in lire(os.path.join(commun.ETAT, 'documentaires.json'), [])} else d


def redecouper(c, dem):
    """« redecouper » dans demande.json : un numéro neuf refait le découpage et les dessins, en gardant le texte, les preuves et la voix."""
    if not dem.get('redecouper') or c.get('redecoupe') == dem['redecouper']: return c
    d = lire(fiche(c)) or {}; e = fiche(c).replace('.json', '.episode.json')
    for k in ('decoupage', 'images', 'jugements', 'reproches', 'ecran'): d.pop(k, None)
    if os.path.exists(e): os.remove(e)
    shutil.rmtree(image_f(c['id'], ''), ignore_errors=True); json.dump(d, open(fiche(c), 'w'), ensure_ascii=False); c = {**c, 'redecoupe': dem['redecouper']}; json.dump(c, open(COURANT, 'w'), ensure_ascii=False); log('découpage à refaire, texte et preuves gardés'); return c


def etiqueter(d, mots):
    """Un découpage avec d'autres étiquettes, et rien d'autre de changé."""
    d = json.loads(json.dumps(d))
    for p in d['plans']:
        for x in [p, *(p.get('objets') or []), *(p.get('dates') or [])]:
            if x.get('etiquette') in mots: x['etiquette'] = mots[x['etiquette']]
    return d


def redessiner(d, mieux):
    """« dessins » dans demande.json, {"casque": "une autre description en anglais"} ou {"cloche": {un vrai document}} : seuls ces dessins se refont."""
    import doc_scene as S
    d = json.loads(json.dumps(d)); c = d['decoupage']; faits = d.setdefault('retouches', {})
    for n, v in mieux.items():
        if faits.get(n) == v or not any(x['nom'] == n for x in c['dessins']): continue
        faits[n] = v; d['jugements'].pop(n, None)
        if isinstance(v, dict): d['documents'] = [x for x in d['documents'] if x['nom'] != v['nom']] + [v]; d['decoupage'] = c = S.echanger(c, n, v['nom']); d['images'] = [x for x in d['images'] if x['nom'] != n]; continue
        next(x for x in c['dessins'] if x['nom'] == n)['prompt'] = v; i = next(x for x in S.images_a_dessiner(c) if x['nom'] == n); d['images'] = [{**i, 'graine': 1007} if x['nom'] == n else x for x in d['images']]
    return d


def retoucher(dem):
    """« etiquettes » dans demande.json, {"avant": "après"} : la retouche d'une personne qui a regardé le film. Seuls les plans touchés se recalculent."""
    import doc_scene as S
    from doc_texte import garder
    d = lire(fiche())
    if not (dem.get('etiquettes') or dem.get('dessins')) or not (d or {}).get('decoupage') or not os.path.exists(episode_f()): return
    r = redessiner(d, dem.get('dessins') or {}); n = etiqueter(r['decoupage'], dem.get('etiquettes') or {})
    if n == d['decoupage'] and r.get('retouches') == d.get('retouches'): return
    mal = set(S.reproches(n, d['texte'], d['faits'], r['documents'])) - set(S.reproches(d['decoupage'], d['texte'], d['faits'], d['documents']))
    if mal: sys.exit('retouche refusée : ' + ' ; '.join(mal))
    for k, v in r.get('retouches', {}).items():
        if v == d.get('retouches', {}).get(k): continue
        for g in glob.glob(image_f(d['id'], k) + '.webp') + glob.glob(image_f(d['id'], k) + '-encre.webp'): os.remove(g)
        if isinstance(v, dict): os.makedirs(os.path.join(AUTO, d['id'] + '-documents'), exist_ok=True); open(os.path.join(AUTO, d['id'] + '-documents', v['nom'] + '.jpg'), 'wb').write(S.rapatrier_image(v['url']))
    d = r; d['decoupage'] = n; garder(fiche(), d); garder(episode_f(), S.episode(d['id'], d['question'], d['texte'], n, d['documents'], n['ambiance'])); log('retouche faite :', ', '.join([*(dem.get('etiquettes') or {}), *(dem.get('dessins') or {})]))


def fiche_ecrite(f):
    """Un texte repris à la main (« fiche » dans demande.json) : le robot l'illustre, mais relit lui même les pages citées et refait tous les contrôles."""
    import doc_recherche as D, doc_texte as T
    d = lire(f); pages = [{'url': u, 'titre': l[0], 'paragraphes': l[1]} for u, l in ((u, D.lire(u)) for u in dict.fromkeys(s['url'] for x in d['faits'].values() for s in x['sources'])) if l]; plates = T.pages_plates(pages)
    for x in d['faits'].values(): x['sources'] = [s for s in x['sources'] if R.retrouve(s['extrait'], plates.get(s['url'], ''))]        # une page muette aujourd'hui ne prouve rien aujourd'hui
    mal = T.critiques(d['texte'], d['faits'], plates, d['question'])
    if mal: raise SystemExit('fiche refusée : ' + ' ; '.join(mal))
    d['note'], mal, d['auditeur'] = T.relire(d['question'], d['reponse'], d['texte'], d['faits']); log('fiche relue, note', d['note'], mal, '|', d['auditeur']); return d, pages


def sujet(arret=None):
    import doc_scene, doc_sujet, doc_texte, semaine
    from doc_texte import garder
    c, dem, s = lire(COURANT), demande(lire(DEMANDE) or {}), semaine.semaine_iso()
    if dem.get('id') and (not c or c['id'] != dem['id'] or c.get('essai') != dem.get('essai')):          # un nouvel essai demandé repart de zéro
        for f in glob.glob(os.path.join(AUTO, dem['id'] + '*')): shutil.rmtree(f) if os.path.isdir(f) else os.remove(f)
        c = {'id': dem['id'], 'question': dem['question'], 'semaine': s, 'essai': dem.get('essai')}; garder(COURANT, c)
        if dem.get('fiche'): d, pages = fiche_ecrite(os.path.join(RACINE, dem['fiche'])); garder(fiche(c).replace('.json', '.pages.json'), pages); garder(fiche(c), d)
    if c and dem.get('id'): c = redecouper(c, dem); retoucher(dem)
    L = [c] if c and (dem.get('id') or c['semaine'] == s) else []
    if not dem.get('id'):
        f = os.path.join(AUTO, f'sujets-{s}.json'); os.makedirs(AUTO, exist_ok=True)
        if not (lire(f) or {}).get('choix'): doc_sujet.main(f)          # une liste vide se refait
        L += [x for x in lire(f)['choix'] if x['id'] not in {y['id'] for y in L}]
    for x in L:                                      # une question sans réponse prouvée, ou sans texte clair, laisse sa place à la suivante
        c = {'id': x['id'], 'question': x['question'], 'semaine': s, 'essai': dem.get('essai'), 'redecoupe': dem.get('redecouper')}
        if doc_texte.main(c['question'], c['id'], fiche(c), arret): log('question abandonnée :', c['question']); continue
        garder(COURANT, c)
        if arret == 'documents': return doc_scene.main(fiche(), arret)
        if arret: return 0
        if os.path.exists(episode_f()): return 0
        if not doc_scene.main(fiche()): return 0
        log('découpage impossible :', lire(fiche())['reproches'])
    return 1


def voix():
    import documentaire as D
    f = episode_f().replace('.json', '.minutage.json'); e = lire(episode_f())
    if os.path.exists(f) and len(lire(f)) == len(e['phrases']): return 0
    m, _ = D.faire_voix(e); json.dump(m, open(f, 'w'), indent=1); plans = D.derouler(e, m); D.verifier(e, plans)
    log('voix :', m[-1]['fin'], 's ;', sum(D.nombre_d_images(p) for p in plans), 'images à calculer'); return 0


def reste(d, existe):
    """Les dessins qui manquent encore, sans ceux qui ont épuisé leurs tirages."""
    j = d.get('jugements') or {}; return [x['nom'] for x in d['images'] if not (j.get(x['nom']) or {}).get('ok') and (j.get(x['nom']) or {}).get('essais', 0) < ESSAIS and not existe(x['nom'])]


def _jpg(f, cote=640):
    import cv2; i = cv2.imread(f); k = cote / max(i.shape[:2]); return cv2.imencode('.jpg', cv2.resize(i, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()


def _dit(d, nom):
    """La phrase dite pendant que ce dessin est à l'écran."""
    P = [p for p in d['decoupage']['plans'] if f'"{nom}"' in json.dumps(p, ensure_ascii=False)]; return ' '.join(dict.fromkeys(d['texte']['phrases'][n - 1]['dit'] for p in P for n in p['phrases']))


def juger(recues, dernier=False):
    import cv2, doc_images as I
    from doc_texte import garder
    d = lire(fiche()); j = d.setdefault('jugements', {})
    for x in d.get('documents') or []:
        if not (j.get(x['nom']) or {}).get('ok'): mal = I.fabriquer(cv2.imread(os.path.join(AUTO, d['id'] + '-documents', x['nom'] + '.jpg')), image_f(d['id'], x['nom']), 'document'); j[x['nom']] = {'ok': not mal, 'dit': mal or 'vrai document, choisi par le modèle qui voit : ' + x['montre']}
    for x in d['images']:
        n = x['nom']; f = next(iter(glob.glob(os.path.join(recues, '**', n + '.png'), recursive=True)), None)
        if (j.get(n) or {}).get('ok') or not f: continue
        k = (j.get(n) or {}).get('essais', 0) + 1; mal = I.fabriquer(cv2.imread(f), image_f(d['id'], n), x['genre']); sujet_ = next(y['prompt'] for y in d['decoupage']['dessins'] if y['nom'] == n); v = {}; voulues = E.attendues(d['decoupage'], d['texte'], n); T_ = E.traits(voulues, sujet_)
        if not mal:
            v = M.demander(f"""Regarde ce dessin. Il illustre, dans une vidéo de culture générale : « {_dit(d, n)} »
On avait demandé : {sujet_}
`vu` : ce que tu vois, en une phrase.
`conforme` : compare le dessin à ce qu'on avait DEMANDÉ, pas à la phrase : vrai si l'objet ou le lieu demandé est là, un seul s'il en fallait un, de la bonne époque ; la pose, le geste, le cadrage ou un détail différents ne comptent pas : un soldat debout au lieu d'un soldat qui tombe reste conforme.
`contredit` : vrai seulement si le dessin dit le CONTRAIRE de la phrase (une autre époque, un autre pays, un objet qui n'existait pas encore). Une épée seule pour « une guerre éclate » ne contredit rien : le dessin n'est qu'un élément de la scène.
`defaut` : un défaut qui saute aux yeux sur un téléphone (membre en trop, visage raté, objet coupé, mots ou lettres écrits, objet moderne dans une scène ancienne), sinon vide.
`ecrit` : vrai si on voit des chiffres, des lettres ou des mots, même faux ou à moitié effacés.
`celebre` : vrai si le visage est celui d'une vraie personne connue que tu reconnaîtrais SANS la phrase ; un roi, un moine ou un soldat dessiné de façon générale : faux.
`prompt` : si quelque chose ne va pas, une meilleure description en anglais, 10 à 25 mots, plus simple ; sinon vide.
{("`forme` : si l'objet, le vêtement ou le bâtiment porte une époque, les détails de FORME qui la donnent, en une phrase, d'après ces repères :" + chr(10) + E.REPERES + chr(10) + "`epoques` : la ou les époques où cet objet, AVEC cette forme, pouvait exister. Date ce que tu VOIS, pas ce qu'on avait demandé." + chr(10) + ''.join(f'`{a}` : {b}.' + chr(10) for a, b in T_.items())) if voulues else ''}Réponds en JSON.""", M.objet(**({'forme': 'texte', 'epoques': [E.EPOQUES, {'maxItems': 5}], **{a: 'vrai' for a in T_}} if voulues else {}), vu='texte', conforme='vrai', contredit='vrai', defaut='texte', ecrit='vrai', celebre='vrai', prompt='texte'), images=[_jpg(f)], temperature=0, sortie=420)
            rien = re.fullmatch(r"\W*(aucun\w*( défaut\w*)?|non|vide|none|no|rien|n/?a)?\W*", v['defaut'], re.I)
            mal = 'ne montre pas ce qui est demandé' if not v['conforme'] else E.refus(voulues, v.get('epoques') or [], {a: v.get(a) for a in T_}) or ('contredit la phrase' if v['contredit'] else 'des chiffres ou des lettres sont dessinés' if v['ecrit'] else 'visage reconnaissable' if v['celebre'] else '' if rien else v['defaut'])
        if not mal and x['genre'] != 'decor': import doc_forme; mal = doc_forme.reproche(sujet_, _dit(d, n), _jpg(f))
        j[n] = {'ok': not mal, 'dit': mal or v['vu'], 'essais': k, **({'epoques': v['epoques'], 'forme': v['forme']} if v.get('epoques') else {})}; log(n, 'GARDÉ' if not mal else 'REFUSÉ', k, ':', j[n]['dit'], '|', v.get('vu', ''), '|', v.get('forme', ''), v.get('epoques', ''), {a: v.get(a) for a in T_} or '')
        if mal:
            for g in glob.glob(image_f(d['id'], n) + '*.webp'): os.remove(g)
            x['graine'] = 7 + 101 * k
            if v.get('prompt') and len(v['prompt'].split()) >= 6: import doc_scene as S; x['prompt'] = (S.STYLE_FOND if x['genre'] == 'decor' else S.STYLE).format(E.demander_juste(v['prompt'], voulues, _dit(d, n), d['texte'], x['genre'] == 'decor').strip(' .'))
        garder(fiche(), d)
    for x in d['images'] if dernier else []:                      # une machine coincée n'a rien rendu : ce dessin aussi cède sa place
        if not (j.get(x['nom']) or {}).get('ok'): j[x['nom']] = {'ok': False, 'dit': (j.get(x['nom']) or {}).get('dit', 'jamais reçu'), 'essais': ESSAIS}
    remplacer(d); garder(fiche(), d)
    log('dessins :', sum(bool((j.get(x['nom']) or {}).get('ok')) for x in d['images']), 'sur', len(d['images'])); return 0


def _plans():
    import documentaire as D
    e = lire(episode_f()); m = lire(episode_f().replace('.json', '.minutage.json')); return D, e, m, D.derouler(e, m)


def remplacer(d):
    """Un dessin raté à tous ses tirages : le modèle choisit parmi les dessins réussis celui qui dit la même idée, et l'épisode se réécrit. Rien ne convient : le contrôle de l'écran arrêtera tout."""
    import doc_scene as S
    from doc_texte import garder
    j = d['jugements']; bon = lambda n: (j.get(n) or {}).get('ok')
    for x in [x for x in d['images'] if not bon(x['nom']) and (j.get(x['nom']) or {}).get('essais', 0) >= ESSAIS]:
        n = x['nom']; C = {y['nom']: S.echanger(d['decoupage'], n, y['nom']) for y in d['images'] if bon(y['nom']) and y['genre'] == x['genre']}
        if x['genre'] == 'decor': C['aucun'] = S.echanger(d['decoupage'], n, None)
        dit = lambda c: set(S.reproches(c, d['texte'], d['faits'], d['documents'])); C = {k: c for k, c in C.items() if not dit(c) - dit(d['decoupage'])}
        C = {k: C[k] for k in E.compatibles(E.attendues(d['decoupage'], d['texte'], n), C, j)}
        if x['genre'] != 'decor': C = {k: C[k] for k in S.famille(n, C)}
        if not C: log(n, 'raté, et aucun remplaçant ne convient'); continue
        v = M.demander(f"""Une vidéo de culture générale dit : « {_dit(d, n)} »\nLe dessin prévu ({next(y['prompt'] for y in d['decoupage']['dessins'] if y['nom'] == n)}) est raté. Lequel de ceux ci va le mieux à sa place ?\n""" + '\n'.join(f"- {k} : {j[k]['dit'] if k in j else 'pas de décor'}" for k in C) + '\nRéponds en JSON.', M.objet(choix=tuple(C)), temperature=0, sortie=60)['choix']
        log(n, 'RATÉ, remplacé par', v); d['decoupage'] = C[v]; d['images'] = [y for y in d['images'] if y['nom'] != n]; d.setdefault('rates', []).append({n: j.pop(n), 'par': v})
        garder(episode_f(), S.episode(d['id'], d['question'], d['texte'], d['decoupage'], d['documents'], d['decoupage']['ambiance']))


def matieres(ident):
    """La pierre et le bronze des scènes entières (porte, roue) : les mêmes pour tous les films, posés à côté des dessins de l'épisode."""
    os.makedirs(image_f(ident, ''), exist_ok=True)
    for f in glob.glob(os.path.join(RACINE, 'scenes', 'matieres', '*.webp')): shutil.copy(f, image_f(ident, os.path.basename(f)))


def ecran():
    import doc_controles as C
    from doc_texte import garder
    d = lire(fiche()); manque = [x['nom'] for x in d['images'] if not (d.get('jugements') or {}).get(x['nom'], {}).get('ok')]
    if manque: log('dessins jamais réussis :', manque); return 1
    matieres(d['id']); D, e, m, plans = _plans(); t = time.time(); r = C.ecran(C.relever(plans, D.moteur, os.path.join(D.dossier(e['id']), 'releve'), logiciel=sys.platform != 'darwin')); d['ecran'] = r; garder(fiche(), d); log(f'écran ({time.time() - t:.0f} s) :', r); return 0 if r['ok'] else 1


def finir():
    import doc_controles as C, documentaire as D
    from doc_texte import garder, lu
    D_, e, m, plans = _plans(); d = lire(fiche()); pages = lire(fiche().replace('.json', '.pages.json')); bandes = {}
    def moteur(q):
        r = D.moteur(q)
        if r.get('bandes') is not None: bandes[os.path.basename(q['dossier'])] = r.pop('bandes')
        return r
    t = time.time(); mp4, planche, _ = D.monter(e, rendre=moteur); log(f'montage : {time.time() - t:.0f} s')
    son = os.path.join(D.dossier(e['id']), 'son.wav'); ia = any(p['origine']['ia'] for p in plans if p.get('origine')); L = C.legendes(d['question'], d['texte'], d['faits'], [x for x in d['documents'] if any(x['nom'] in (p.get('origine') or {}).get('oeuvres', []) for p in plans)], ia)
    c = {**C.film(mp4), **C.fond(d, pages, d['question']), 'voix': C.voix(e, son), 'legendes': C._rend(C.legendes_mauvaises(L, d['texte'])), 'sous_titres': C._rend([] if d['ecran']['ok'] else [d['ecran']['dit']])}
    c['sous_titres'] = C._rend(([c['sous_titres']['dit']] if not c['sous_titres']['ok'] else []) + [x for b in bandes.values() for x in C.bandes_mauvaises(b)])
    out = os.path.join(D.MEDIAS, 'pret', e['id']); os.makedirs(out, exist_ok=True); shutil.copy(mp4, os.path.join(out, 'video.mp4')); shutil.copy(planche, os.path.join(out, 'planche.jpg'))
    garder(os.path.join(out, 'fiche.json'), {'id': e['id'], 'question': d['question'], 'texte': [p['dit'] for p in e['phrases']], 'duree': plans[-1]['fin'], 'ia': ia, 'controles': c, 'legendes': L, 'faits': d['faits'], 'documents': d['documents'], 'mesures': {k: d.get(k) for k in ('mesures', 'mesures_scene')}})
    rate = {k: v['dit'] for k, v in c.items() if not v['ok']}; log('CONTRÔLES :', 'tous bons' if not rate else json.dumps(rate, ensure_ascii=False, indent=1)); log(lu(d['texte'])); return 0


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'reste':
        d = lire(fiche()); r = reste(d, lambda n: False); print('images=' + json.dumps(r)); print('id=' + d['id']); sys.exit(0)
    if a == 'sujet': sys.exit(sujet(sys.argv[2] if len(sys.argv) > 2 else None))
    sys.exit({ 'voix': voix, 'ecran': ecran, 'finir': finir}[a]() if a != 'juger' else juger(sys.argv[2], sys.argv[3:] == ['dernier']))
