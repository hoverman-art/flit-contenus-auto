"""Les règles du robot des documentaires (fondateur, 25/12/2026 : tout automatique, gratuit, du niveau du Père Noël rouge, ou rien). Aucun
réseau, aucun modèle. Lancer : python3 -I tests/test_doc_regles.py"""
import copy, os, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
import doc_regles as R

P1 = "Entre autres dispositions, cet édit fixe au 1er janvier le début de l'année calendaire dans toute la France, en 1564."
P2 = 'L’édit de Roussillon est un édit de 1564 qui fait commencer l’année en France le 1er janvier.'
PAGES = {'https://www.herodote.net/a': 'Avant.\n' + P1 + '\nAprès.', 'https://fr.wikipedia.org/wiki/b': P2, 'https://fr.wikisource.org/wiki/c': P2}


def fait(**k):
    return {'id': 'f1', 'fait': "En 1564, un édit fixe le début de l'année au 1er janvier.", 'sources': [
        {'url': 'https://www.herodote.net/a', 'extrait': P1}, {'url': 'https://fr.wikipedia.org/wiki/b', 'extrait': P2}], **k}


def test_deux_adresses_du_meme_site_ne_font_pas_deux_sources():
    assert R.site('https://www.herodote.net/x') == R.site('http://herodote.net/y') == 'herodote.net'
    assert R.site('https://penelope.uchicago.edu/a') == 'uchicago.edu' and R.site('https://www.bbc.co.uk/a') == 'bbc.co.uk'
    assert R.site('https://fr.wikipedia.org/a') == R.site('https://en.wikipedia.org/b') == R.site('https://fr.wikisource.org/c')   # les mêmes auteurs
    assert R.fait_prouve(fait(), PAGES) == []
    f = fait(); f['sources'][0] = {'url': 'https://fr.wikisource.org/wiki/c', 'extrait': P2}
    assert 'deux sites' in ' '.join(R.fait_prouve(f, PAGES))


def test_un_extrait_se_retrouve_mot_pour_mot_dans_la_page_lue():
    assert R.retrouve(P2.replace('’', "'"), P2) and R.retrouve('  ' + P1.replace(' ', '\xa0', 3), 'x ' + P1)      # l'apostrophe et l'espace ne comptent pas
    assert not R.retrouve(P1.replace('toute la France', 'tout le pays'), P1)
    assert not R.retrouve("cet édit fixe", P1)                                     # trop court pour prouver quoi que ce soit
    assert not R.retrouve('', P1)
    f = fait(); f['sources'][1]['extrait'] = P2.replace('1564', '1567'); assert R.fait_prouve(f, PAGES)
    f = fait(); f['sources'][1]['url'] = 'https://exemple.org/jamais-lue'; assert R.fait_prouve(f, PAGES)


def test_un_nombre_dit_se_lit_dans_les_deux_extraits():
    assert R.fait_prouve(fait(fait="En 1563, un édit fixe le début de l'année au 1er janvier."), PAGES)
    pages = {**PAGES, 'https://www.herodote.net/a': P1.replace(', en 1564', '')}; f = fait(); f['sources'][0]['extrait'] = P1.replace(', en 1564', '')
    assert '1564' in ' '.join(R.fait_prouve(f, pages))
    assert R.nombres_dits('En quinze cent soixante quatre, il a quatorze ans, et trente-cinq ans plus tard') >= {'14', '35'}


def test_une_phrase_de_fait_sans_preuve_sort_et_une_question_n_en_demande_pas():
    T = {'phrases': [{'role': 'question', 'dit': "Pourquoi l'année commence le 1er janvier ?", 'faits': []},
                     {'role': 'fait', 'dit': "En 1564, le roi fixe le 1er janvier.", 'faits': ['f1']},
                     {'role': 'fait', 'dit': 'Les Romains adoraient ça.', 'faits': []}, {'role': 'fait', 'dit': 'Il y a eu une loi.', 'faits': ['f9']}]}
    assert [i for i, _ in R.phrases_mal_prouvees(T, {'f1': fait()}, PAGES)] == [2, 3]
    T['phrases'][0]['dit'] = 'Savais-tu que 40 pays le fêtent en 1564 ?'
    assert 0 in [i for i, _ in R.phrases_mal_prouvees(T, {'f1': fait()}, PAGES)]                     # un chiffre dans une question reste un fait


def bon_texte():
    dit = ["Pourquoi l'année commence le 1er janvier ?", "Au début, à Rome, l'année commençait en mars.", 'Regarde nos mois : septembre veut dire sept.',
           "Alors qui a choisi janvier ? D'abord, une guerre.", 'Des villes se révoltent en Espagne, et Rome est pressée.', 'Ses chefs prennent leur poste plus tôt, le 1er janvier.',
           "Mais au Moyen Âge, en France, la date change encore selon les régions.", "Ici, l'année commence à Noël. Là, elle commence à Pâques. C'est le grand bazar.",
           'Alors le roi Charles tranche par une loi : ce sera le 1er janvier, dans tout le pays, pour tout le monde.',
           "Donc, l'année commence le 1er janvier à cause d'une guerre romaine et d'un roi de France."]
    return {'phrases': [{'role': 'fait' if 0 < i < 9 else 'question' if i == 0 else 'reponse', 'dit': d, 'faits': ['f1']} for i, d in enumerate(dit)]}


def test_deux_phrases_de_liaison_au_plus_se_passent_de_preuve():
    P = lambda *d: {'phrases': [{'role': 'question', 'dit': 'Pourquoi ?', 'faits': []}] + [{'role': 'fait', 'dit': x, 'faits': []} for x in d] + [{'role': 'reponse', 'dit': 'Donc voilà.', 'faits': []}]}
    n = lambda *d: [i for i, _ in R.phrases_mal_prouvees(P(*d), {}, {})]
    assert n('Regarde le nom de tes mois.', "Mais l'histoire vient de très loin.") == [3]                                  # la réponse, elle, se prouve
    assert n("On pense souvent que c'est juste pour fêter les Rois mages.", "Mais l'histoire est plus ancienne.") == [3]         # dire une idée reçue n'est pas l'affirmer
    assert n('Regarde.', 'Regarde encore.', 'Et encore une fois.') == [3, 4]
    assert 1 in n("On pense que c'est pour l'Épiphanie.") and 1 in n('Cela date de 1564.') and 1 in n("C'est à cause d'une erreur.") and 1 in n('Une phrase bien trop longue pour ne rien affirmer du tout à celui qui écoute.')


def test_partager_une_galette_n_est_pas_demander_de_partager_la_video():
    m = lambda x: ' '.join(R.forme({'phrases': [{'role': 'question', 'dit': 'Pourquoi ?'}, {'role': 'fait', 'dit': x}, {'role': 'reponse', 'dit': 'Donc voilà.'}]}, 'Pourquoi ?'))
    assert 'partage' not in m('Au Moyen Âge, on partage une galette.') and 'partage' in m('Partage cette vidéo.') and 'partage' in m('Et partagez la vidéo.')


def test_la_forme_du_texte():
    q = "Pourquoi l'année commence le 1er janvier ?"
    assert R.forme(bon_texte(), q) == [], R.forme(bon_texte(), q)
    court = copy.deepcopy(bon_texte()); court['phrases'] = court['phrases'][:3] + court['phrases'][-1:]; assert 'mots' in ' '.join(R.forme(court, q))
    long_ = copy.deepcopy(bon_texte()); long_['phrases'][4]['dit'] += ' ' + 'Et Rome envoie ses soldats. ' * 14; assert 'mots' in ' '.join(R.forme(long_, q))
    for mauvais, mot in (('Un consul — un chef — arrive.', 'tiret'), ('On verra la suite dans la partie 2.', 'partie'), ('Abonne-toi pour la suite.', 'abonne'),
                         ("La guerre qui éclate alors en Espagne oblige le Sénat romain à avancer la date à laquelle les consuls élus pour un an prennent leurs fonctions officielles chaque année.", 'longue')):
        t = copy.deepcopy(bon_texte()); t['phrases'][5]['dit'] = mauvais; assert mot in ' '.join(R.forme(t, q)), (mauvais, R.forme(t, q))
    t = copy.deepcopy(bon_texte()); t['phrases'][0]['dit'] = 'Imagine Rome il y a longtemps.'; assert 'question' in ' '.join(R.forme(t, q))
    t = copy.deepcopy(bon_texte()); t['phrases'][-1]['role'] = 'fait'; assert 'réponse' in ' '.join(R.forme(t, q))


def test_le_numero_faux_du_modele_ne_jette_pas_ses_questions():
    """Passage 51984157722 (26/12/2026) : cinq questions choisies, zéro gardée, le robot s'arrête sans film. Le modèle numérote ses choix de 1 à 5 au lieu de
    redonner le numéro de la liste : la question se retrouve par ses mots, et un premier classement vide se redemande une fois."""
    import doc_sujet as S
    C = [{'question': q, 'lieux': ['google'], 'moment': None, 'jours': None} for q in ('pourquoi le ciel est bleu', "d'où vient le couscous", "d'où vient l'expression en voiture simone", 'pourquoi la mer est salée')]
    ch = lambda n, q: {'n': n, 'question': q, 'raison': 'r'}; vrai, tours = S.M.demander, []
    def modele(*a, **k): tours.append(k['temperature']); return {'choix': reponses[min(len(tours), len(reponses)) - 1]}
    S.M.demander = modele
    try:
        reponses = [[ch(1, "D'où vient l'expression « En voiture Simone » ?"), ch(2, 'Pourquoi la mer est salée ?'), ch(3, 'Pourquoi le chat ronronne ?')]]
        r = S.classer(C, []); assert [x['question'] for x in r] == ["D'où vient l'expression « En voiture Simone » ?", 'Pourquoi la mer est salée ?'] and len(tours) == 1, r
        tours.clear(); reponses = [[ch(1, 'Pourquoi le chat ronronne ?')], [ch(4, 'Pourquoi la mer est salée ?')]]
        r = S.classer(C, []); assert [x['question'] for x in r] == ['Pourquoi la mer est salée ?'] and len(tours) == 2, r
        tours.clear(); reponses = [{}, ['Pourquoi la mer est salée ?', 'pourquoi le ciel est bleu']]                            # du texte seul, sans numéro ni raison
        r = S.classer(C, []); assert [x['question'] for x in r] == ['Pourquoi la mer est salée ?', 'pourquoi le ciel est bleu ?'], r
        C[1]['lieux'] = ['google', 'tiktok']; tours.clear(); reponses = [[]]; r = S.classer(C, []); assert [x['question'] for x in r] == ["D'où vient le couscous ?"] and len(tours) == 2, r
    finally: S.M.demander = vrai


def test_ni_guerre_ni_religion_ni_question_sans_fin():
    for q in ('pourquoi les etats unis veulent attaquer cuba', 'pourquoi la première guerre mondiale est une guerre totale', 'pourquoi le christianisme est la vérité', 'pourquoi on prie'):
        assert R.sujet_refuse(q, []), q


def test_un_film_deja_programme_ne_se_refait_pas():
    """26/12/2026 : le nouvel an attend le 31, il n'est donc pas encore « publié » ; le robot aurait refait la même question pour la semaine suivante."""
    import json, tempfile, doc_sujet as S
    d = tempfile.mkdtemp(); vieux, S.ETAT, S.FAITS = (S.ETAT, S.FAITS), d, os.path.join(d, 'documentaires.json')
    try:
        assert S.traites() == []
        json.dump([{'id': 'pere-noel-rouge', 'question': 'Pourquoi le Père Noël est rouge ?'}], open(S.FAITS, 'w'))
        json.dump({'accord': {'nouvel-an': {'release': 'x', 'sha256': 'y', 'question': "Pourquoi l'année commence le 1er janvier ?"}, 'vieux': 12}}, open(os.path.join(d, 'documentaire_reglage.json'), 'w'))
        assert len(S.traites()) == 2
        r = S.retenir([('google', "pourquoi l'année commence le 1er janvier"), ('google', 'pourquoi le père noël est rouge'), ('google', 'pourquoi le café est noir')], [], S.traites())
        assert [x['question'] for x in r] == ['pourquoi le café est noir'], r
    finally: S.ETAT, S.FAITS = vieux


def test_les_sujets_interdits_et_les_sujets_deja_faits():
    for q in ('pourquoi on fête noël le 25 décembre', "pourquoi l'année commence le 1er janvier", 'pourquoi on tire les rois', "d'où vient la galette des rois", "d'où vient l'expression mettre les voiles", 'origine de la saint valentin'):
        assert R.sujet_refuse(q, []) is None, (q, R.sujet_refuse(q, []))
    for q in ("d'où vient le coran", 'pourquoi dieu existe', 'pourquoi israël attaque', 'pourquoi macron a dissous', 'pourquoi on tousse plus le soir', "d'où vient une dépression", 'pourquoi il est mort',
              'pourquoi les seins', "d'où vient 67", 'pourquoi on ne peut plus modifier un message sur whatsapp', 'pourquoi mon chat miaule', 'pourquoi les juifs', 'pourquoi le ramadan change de date'):
        assert R.sujet_refuse(q, []), q
    faits = [{'question': "Pourquoi l'année commence le 1er janvier ?", 'mots': ['année', 'janvier']}]
    assert 'déjà' in R.sujet_refuse("pourquoi l'annee debute le 1 janvier", faits) and R.sujet_refuse('pourquoi on mange des crêpes à la chandeleur', faits) is None


def test_on_ne_publie_que_si_tout_passe_et_jamais_deux_fois():
    c = {k: {'ok': True} for k in R.CONTROLES}
    assert R.peut_publier(c, {'id': 'x'}, {'publier': True, 'accord': ['x']}) == (True, [])
    for k in R.CONTROLES:
        d = copy.deepcopy(c); d[k] = {'ok': False, 'dit': 'raté'}; assert R.peut_publier(d, {'id': 'x'}, {'publier': True, 'accord': ['x']})[0] is False
        d = copy.deepcopy(c); del d[k]; assert R.peut_publier(d, {'id': 'x'}, {'publier': True, 'accord': ['x']})[0] is False      # un contrôle oublié est un contrôle raté
    assert R.peut_publier(c, {'id': 'x', 'envoi': '2026-12-31T10:00:00Z'}, {'publier': True, 'accord': ['x']})[0] is False
    assert R.peut_publier(c, {'id': 'x'}, {'publier': False, 'accord': ['x']})[0] is False
    assert 'feu vert' in ' '.join(R.peut_publier(c, {'id': R.PREMIER}, {'publier': True, 'accord': []})[1])                        # la vidéo du 31/12 attend
    assert R.peut_publier(c, {'id': 'suivante'}, {'publier': True, 'accord': [], 'seul': True})[0] is True                          # les suivantes partent seules
    assert R.peut_publier(c, {'id': 'suivante'}, {'publier': True, 'accord': []})[0] is False                                      # tant que la session principale n'a pas allumé


def test_la_voix_transcrite_est_comparee_mot_a_mot():
    assert R.voix_fidele("Trente-cinq ans plus tard, sur Flit !", '35 ans plus tard sur flite') == []
    assert R.voix_fidele("En 1564, à Noël, l'année commence.", "En 1564 à Noël, l’année commence") == []
    assert R.voix_fidele("Dès le XIVe siècle, on tire les rois.", "Dès le 14e siècle, on tire les rois.") == [] and R.voix_fidele("Au XVIIIe siècle, en France.", "au XVIIIème siècle en France") == []
    assert R.voix_fidele("Dès le XIVe siècle.", "Dès le 15e siècle.") and R.voix_fidele("Charles IX signe.", "Charles 9 signe.") == []
    assert R.voix_fidele("L'année commence en mars.", "L'année commence en mai.")
    assert R.voix_fidele('Il arrive le 1er janvier. Rome est pressée.', 'Rome est pressée.')


def test_les_licences_permises():
    for l in ('Public domain', 'CC0', 'CC0 1.0', 'Domaine public', 'PDM', 'No known copyright restrictions'): assert R.licence_permise(l), l
    for l in ('', None, 'CC BY 4.0', 'CC BY-SA 3.0', 'CC-BY-2.0', 'Attribution', 'CC BY-NC 2.0', 'CC BY-ND 4.0', 'All rights reserved', 'Fair use', 'CC BY-NC-SA 4.0', 'Copyrighted free use'): assert not R.licence_permise(l), l


if __name__ == '__main__':
    n = r = 0
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            n += 1
            try: f(); print('ok', k)
            except Exception as x: r += 1; print('ROUGE', k, type(x).__name__, str(x)[:160])
    print(f'{n - r} tests passés sur {n}'); sys.exit(1 if r else 0)
