"""L'envoi du documentaire : un seul, jamais sans tous les contrôles, jamais sans feu vert ; et le partage du travail. Lancer : python3 tests/test_doc_envoi.py"""
import json, os, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp(); os.environ['FLIT_PUBLIER'] = 'oui'; os.environ['FLIT_JOUR'] = '2027-01-07'
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'chaine'))
import commun, doc_regles as R, doc_envoi as E, doc_passage as P


def pret(ident='sujet', bon=True):
    d = tempfile.mkdtemp(); f = os.path.join(d, ident); os.makedirs(f); open(os.path.join(f, 'video.mp4'), 'wb').write(b'x')
    json.dump({'id': ident, 'question': 'Pourquoi la galette des rois ?', 'controles': {k: {'ok': bon or k != 'voix', 'dit': '' if bon else 'raté'} for k in R.CONTROLES}, 'legendes': {'tiktok': 'a', 'instagram': 'b', 'youtube': {'titre': 't', 'description': 'd'}, 'linkedin': 'l'}, 'texte': ['x'], 'duree': 50}, open(os.path.join(f, 'fiche.json'), 'w'))
    return d


def monde(reglage, **k):
    for f in os.listdir(commun.ETAT): os.remove(os.path.join(commun.ETAT, f))
    if reglage is not None: json.dump(reglage, open(os.path.join(commun.ETAT, 'documentaire_reglage.json'), 'w'))
    envois = []; E.commun.pfm_envoyer = lambda f: envois.append('media') or 'https://m'; E.diffuser = k.get('diffuser') or (lambda *a: envois.append('post') or {'tiktok': '1', 'instagram': '2', 'youtube': '3', 'linkedin': '4', 'erreurs': {}, 'tiktok_raison': '', 'heures': {}}); return envois


def test_eteint_la_chaine_d_avant_continue():
    e = monde(None); assert E.actif() is False and not e
    monde({'publier': False}); assert E.actif() is False
    monde({'publier': True}); assert E.actif() is True


def test_un_envoi_et_un_seul():
    e = monde({'publier': True, 'seul': True}); d = pret(); pub = E.publier(d); assert e == ['media', 'post'] and pub['tiktok'] == '1' and commun.etat_lire()['video']['documentaire'] == 'sujet'
    assert [x['id'] for x in json.load(open(os.path.join(commun.ETAT, 'documentaires.json')))] == ['sujet']
    try: E.publier(d); assert False
    except commun.Attendu as x: assert 'déjà' in str(x)
    assert e == ['media', 'post']


def test_un_controle_rate_ou_pas_de_feu_vert_rien_ne_part():
    for regl, dossier in (({'publier': True, 'seul': True}, pret(bon=False)), ({'publier': True}, pret()), ({'publier': True, 'seul': True}, pret(R.PREMIER)), ({'publier': True, 'seul': True}, tempfile.mkdtemp())):
        e = monde(regl)
        try: E.publier(dossier); assert False
        except commun.Attendu: assert e == []


def test_c_est_le_film_regarde_qui_part():
    # les fichiers gardés d'une branche ne se lisent pas depuis main, et un recalcul donnerait un autre film : l'accord nomme le passage
    e = monde({'publier': True, 'accord': {R.PREMIER: 4242}}); d = pret(R.PREMIER, bon=False); pris = []
    def telecharge(passage, vers): pris.append(passage); os.rename(os.path.join(pret(R.PREMIER), R.PREMIER), os.path.join(vers, R.PREMIER))
    garde, E.telecharger = E.telecharger, telecharge
    try:
        E.publier(d); assert pris == [4242] and e == ['media', 'post']
        try: E.publier(d); assert False
        except commun.Attendu: assert pris == [4242]                                       # déjà parti : plus rien à chercher
        def perdu(*a): raise RuntimeError('artefact expiré')
        E.telecharger = perdu; e = monde({'publier': True, 'accord': {R.PREMIER: 4242}})
        try: E.publier(pret(R.PREMIER)); assert False
        except commun.Attendu as x: assert e == [] and 'introuvable' in str(x)              # jamais un autre film que celui qui a été regardé
    finally: E.telecharger = garde


def test_un_film_fait_a_la_main_vient_d_une_release_et_c_est_bien_lui():
    # 26/12/2026 : le film du nouvel an est monté sur une machine, aucun passage GitHub ne l'a ; son empreinte dit que c'est le film regardé
    import hashlib; bon = hashlib.sha256(b'x').hexdigest(); garde, pris = E.gh, []
    def gh(*a): pris.append(a); v = a[a.index('-D') + 1]; [os.rename(os.path.join(s, n), os.path.join(v, n)) for s in [os.path.join(pret(R.PREMIER), R.PREMIER)] for n in os.listdir(s)]
    E.gh = gh; os.environ['GITHUB_REPOSITORY'] = 'x/y'
    try:
        e = monde({'publier': True, 'accord': {R.PREMIER: {'release': 'film-essai', 'sha256': bon}}}); E.publier(tempfile.mkdtemp()); assert e == ['media', 'post'] and pris[0][:3] == ('release', 'download', 'film-essai'), pris
        e = monde({'publier': True, 'accord': {R.PREMIER: {'release': 'film-essai', 'sha256': 'autre'}}})
        try: E.publier(tempfile.mkdtemp()); assert False
        except commun.Attendu as x: assert e == [] and 'introuvable' in str(x)
    finally: E.gh = garde


def test_un_film_deja_parti_ne_cache_pas_le_suivant():
    e = monde({'publier': True, 'seul': True}); d = pret('nouveau'); os.rename(os.path.join(pret('ancien'), 'ancien'), os.path.join(d, 'ancien')); json.dump([{'id': 'ancien', 'jour': '2026-12-31'}], open(os.path.join(commun.ETAT, 'documentaires.json'), 'w'))
    os.utime(os.path.join(d, 'nouveau', 'fiche.json'), (1, 1)); E.publier(d); assert commun.etat_lire()['video']['documentaire'] == 'nouveau' and e == ['media', 'post']


def test_l_etiquette_ia_passe_par_le_reglage_de_chaque_reseau_qui_en_a_un():
    import importlib.util, video as V
    vrai, pris = V.diffuser, []; V.diffuser = lambda *a: pris.append(a) or {}; propre = importlib.util.spec_from_file_location('envoi_neuf', E.__file__); m = importlib.util.module_from_spec(propre); propre.loader.exec_module(m)
    L = {'tiktok': 't', 'instagram': 'i', 'youtube': {'titre': 'x', 'description': 'd'}, 'linkedin': 'l'}
    try:
        for ia in (True, False): m.diffuser('https://m', {'question': "Pourquoi l'année commence le 1er janvier ?", 'legendes': L, 'ia': ia})
    finally: V.diffuser = vrai
    for ia, a in zip((True, False), pris): assert a[0]['ia'] is ia and a[0]['conf_ig']['is_ai_generated'] is ia and a[3]['is_ai_generated'] is ia, a


def test_l_envoi_est_note_avant_de_partir():
    def tombe(*a): raise RuntimeError('coupure')
    monde({'publier': True, 'seul': True}, diffuser=tombe)
    try: E.publier(pret()); assert False
    except RuntimeError: pass
    assert commun.etat_lire()['video_envoi'] and commun.etat_lire()['video_envoi_a']                             # le passage suivant regardera ce qui est parti


def test_le_partage_du_calcul():
    m = P.reste({'images': [{'nom': 'a'}, {'nom': 'b'}], 'jugements': {'a': {'ok': True}, 'b': {'ok': False, 'essais': 1}}}, lambda n: False); assert m == ['b']
    assert P.reste({'images': [{'nom': 'b'}], 'jugements': {'b': {'ok': False, 'essais': P.ESSAIS}}}, lambda n: False) == []


def test_une_etiquette_se_corrige_sans_rien_refaire_d_autre():
    d = {'plans': [{'type': 'frise', 'phrases': [2], 'dates': [{'an': 'Noël', 'etiquette': 'Changement', 'dessin': 'bougie'}]}, {'type': 'chiffre', 'phrases': [3], 'nombre': 'Mars', 'etiquette': 'Départ'}]}
    n = P.etiqueter(d, {'Changement': 'Ou mars, ou Pâques', 'Départ': 'Premier mois', 'Absent': 'x'})
    assert n['plans'][0]['dates'][0] == {'an': 'Noël', 'etiquette': 'Ou mars, ou Pâques', 'dessin': 'bougie'} and n['plans'][1]['etiquette'] == 'Premier mois' and n['plans'][1]['nombre'] == 'Mars' and d['plans'][1]['etiquette'] == 'Départ'


def test_une_demande_deja_sortie_ne_revient_pas():
    monde({}); json.dump([{'id': 'a', 'question': 'x', 'jour': '2026-12-31'}], open(os.path.join(commun.ETAT, 'documentaires.json'), 'w'))
    assert P.demande({'id': 'a', 'question': 'x'}) == {} and P.demande({'id': 'b', 'question': 'y'})['id'] == 'b'


def test_redecouper_garde_le_texte_et_ne_se_refait_pas():
    import doc_passage as P
    with tempfile.TemporaryDirectory() as t:
        P.AUTO, P.COURANT = t, os.path.join(t, 'courant.json'); vrai = P.image_f; P.image_f = lambda i, n: os.path.join(t, 'dessins', i, n); os.makedirs(os.path.join(t, 'dessins', 'x'))
        json.dump({'id': 'x', 'texte': 1, 'documents': [], 'decoupage': 1, 'images': [], 'jugements': {}}, open(os.path.join(t, 'x.json'), 'w')); open(os.path.join(t, 'x.episode.json'), 'w').write('{}'); open(os.path.join(t, 'x.episode.minutage.json'), 'w').write('[]')
        c = P.redecouper({'id': 'x'}, {'redecouper': 1}); d = json.load(open(os.path.join(t, 'x.json')))
        assert set(d) == {'id', 'texte', 'documents'} and sorted(os.listdir(t)) == ['courant.json', 'dessins', 'x.episode.minutage.json', 'x.json'] and not os.listdir(os.path.join(t, 'dessins')), os.listdir(t)
        assert P.redecouper(c, {'redecouper': 1}) is c and P.redecouper({'id': 'x'}, {}) == {'id': 'x'}; P.image_f = vrai


def test_linkedin_seulement_en_semaine():
    """Le samedi 2 et le dimanche 3 janvier 2027 : rien sur LinkedIn, et YouTube garde SON heure (FLIT_RESEAUX le ferait partir tout de suite)."""
    import importlib.util, video as V
    vrai, pris = V.diffuser, []; V.diffuser = lambda serie, *a: pris.append(V.reseaux_de(serie)) or {}
    propre = importlib.util.spec_from_file_location('envoi_semaine', E.__file__); m = importlib.util.module_from_spec(propre); propre.loader.exec_module(m)
    L = {'tiktok': 'a', 'instagram': 'b', 'youtube': {'titre': 't', 'description': 'd'}, 'linkedin': 'l'}; jour = os.environ['FLIT_JOUR']
    try:
        for j in ('2027-01-01', '2027-01-02', '2027-01-03', '2027-01-04'): os.environ['FLIT_JOUR'] = j; m.diffuser('https://m', {'question': 'Pourquoi le ciel est bleu ?', 'legendes': L})
    finally: V.diffuser = vrai; os.environ['FLIT_JOUR'] = jour
    assert pris == [('tiktok', 'instagram', 'linkedin'), ('tiktok', 'instagram'), ('tiktok', 'instagram'), ('tiktok', 'instagram', 'linkedin')], pris


if __name__ == '__main__':
    R_ = [(n, f) for n, f in list(globals().items()) if n.startswith('test_')]; rates = 0
    for n, f in R_:
        try: f(); print('ok   ', n)
        except Exception as x: rates += 1; print('ÉCHEC', n, type(x).__name__, str(x)[:300])
    print(f'{len(R_) - rates}/{len(R_)}'); sys.exit(bool(rates))
