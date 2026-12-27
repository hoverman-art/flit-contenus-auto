"""Les gardes du carrousel (26/12/2026 au soir), chacune sur le défaut vu dans le carrousel du 27/12, refusé image par image. Le robot publie
seul : ce qu'une relecture humaine a attrapé une fois, le code doit l'attraper la fois suivante. Lancer : python3 -I tests/test_gardes.py"""
import glob, os, re, sys
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(RACINE, 'chaine'), os.path.join(RACINE, 'gabarits')]
import actus as A, commun as C, gabarit_carrousel as G, gabarit_video as V, gardes as K, video

MICHALIK = {'sujet': 'Alexis Michalik à Paris', 'phrase': 'Alexis Michalik incarne le patron d’une maison de haute couture', 'detail': 'Dans la série Emily in Paris, avec Lily Collins.'}
PALACE = {'sujet': 'Royal Palace de Kirrwiller', 'phrase': 'Le Royal Palace de Kirrwiller fête ses 46 ans de cabaret', 'detail': 'Le cabaret alsacien a accueilli 7 millions de spectateurs.'}
UCCELLO = {'sujet': 'La Bataille de San Romano à Florence', 'phrase': 'Le triptyque de Paolo Uccello est réuni à Florence', 'detail': 'Trois panneaux, chez Laurent de Médicis.'}
COTILLARD = {'sujet': 'Marion Cotillard dans Roma Elastica', 'phrase': 'Marion Cotillard joue une star sur le déclin', 'detail': 'Un film de Bertrand Mandico, avec Noémie Merland.'}
photo = lambda t, d='': {'titre': t, 'description': d}
face = lambda *v, l=2000, h=3000: {'largeur': l, 'hauteur': h, 'visages': [list(x) for x in v]}


# 1. une personne : la bonne, et la tête entière
def test_une_actu_sur_quelqu_un_ne_montre_jamais_quelqu_un_d_autre():
    ashley = photo('File:Ashley Park Emily in Paris.jpg', 'Alexis Michalik dans Emily in Paris')  # la description du modèle ment : elle ne compte pas
    assert K.raison_sujet(MICHALIK, ashley)
    assert K.raison_visages(MICHALIK, ashley, face((700, 500, 500, 700)))
    assert K.raison_visages(MICHALIK, photo('File:Lily Collins 2024.jpg'), face((700, 500, 500, 700))), 'nommée dans le texte, mais l’actu n’est pas sur elle'


def test_la_bonne_personne_passe():
    assert K.raison_sujet(MICHALIK, photo('File:Alexis Michalik 2019.jpg')) is None
    assert K.raison_visages(COTILLARD, photo('File:Marion Cotillard-1061.jpg'), face((700, 500, 500, 700))) is None


def test_un_groupe_et_des_visages_illisibles_sont_refuses():
    assert K.raison_visages(COTILLARD, photo('File:Marion Cotillard Cannes.jpg'), face((300, 500, 400, 500), (1200, 500, 390, 500)))
    assert K.raison_visages(COTILLARD, photo('File:Marion Cotillard-1061.jpg'), None), 'sans détecteur, le doute refuse'


def place(lus, c, y, haut=1350):
    e = max(1080 / lus['largeur'], 1350 / lus['hauteur'])
    return y * e - (lus['hauteur'] * e - haut) * float(c['pos'].split()[1][:-1]) / 100 + c['ty']


def test_le_haut_du_cadre_ne_coupe_jamais_une_tete():
    for y in (260, 500, 900, 1500):
        lus = face((700, y, 500, 600))
        c = K.cadrer(lus, bas=620)
        assert c, y
        assert place(lus, c, y - .4 * 600) >= 0 and place(lus, c, y + 600) <= 620, (y, c)
    assert K.cadrer(face((700, 0, 500, 600), h=2400), bas=620) is None, 'le front est déjà hors de la photo'
    assert K.cadrer(face((300, 300, 1500, 2000)), bas=620) is None, 'une tête plus grande que la place : une autre photo'


def test_une_photo_sans_personne_garde_son_cadrage():
    assert K.cadrer(face()) == {'pos': '50% 50%', 'ty': -300}


# 27/12/2026, carrousel du 28 : la photo « LeBron James, Olympic Games 2024 » refusée, parce qu'un nom à deux capitales n'était pas lu
def test_un_nom_a_deux_capitales_est_un_nom():
    lebron = {'sujet': 'LeBron James contre son fils Bronny', 'phrase': 'LeBron James affronte son fils Bronny : une première dans l’histoire de la NBA', 'detail': 'Dominic McLaughlin.'}
    assert K.personnes(lebron) == ['james'], K.personnes(lebron)
    assert K.personnes({'detail': 'Dominic McLaughlin joue Harry.'}) == ['mclaughlin']
    assert K.raison_visages(lebron, photo('File:LeBron James, Olympic Games 2024.jpg'), face((700, 500, 500, 700))) is None
    assert K.raison_visages(lebron, photo('File:Joel Embiid, Olympic Games 2024.jpg'), face((700, 500, 500, 700)))


# 27/12/2026 : un poisson de 4076 x 1589 remplissait la diapo, on n'en voyait que les écailles et une main
def test_une_photo_tres_large_se_montre_en_entier():
    c = K.cadrer({'largeur': 4076, 'hauteur': 1589, 'visages': []})
    assert c.get('large'), c
    assert 'object-fit:contain' in G.fond('x.jpg', **c) and 'blur(' in G.fond('x.jpg', **c)
    assert 'large' not in K.cadrer({'largeur': 3000, 'hauteur': 2000, 'visages': []})
    assert 'object-fit:contain' not in G.fond('x.jpg')


# 3. la photo montre le sujet, ou l'actu saute
def test_l_eglise_du_village_n_illustre_pas_le_cabaret():
    assert K.raison_sujet(PALACE, photo('File:Kirrwiller Eglises.JPG', 'Royal Palace de Kirrwiller'))
    assert K.raison_sujet(PALACE, photo('File:Kirrwiller rPrincipale a.JPG', 'Royal Palace de Kirrwiller, vue principale'))
    assert K.raison_sujet(PALACE, photo('File:Kirrwiller 012.JPG'))
    assert K.raison_sujet(PALACE, photo('File:Royal Palace Kirrwiller scène.jpg')) is None


def test_le_tableau_illustre_le_tableau():
    assert K.raison_sujet(UCCELLO, photo('File:San Romano Battle (Paolo Uccello, London) 01.jpg')) is None
    assert K.raison_sujet(UCCELLO, photo('File:Verrocchio Lorenzo de Medici.jpg')) is None
    assert K.raison_sujet(UCCELLO, photo('File:Edificio scuola primaria 2.jpg'))


def test_la_premiere_photo_juste_est_retenue_et_aucune_sinon():
    prises = []
    prendre = lambda p: prises.append(p['titre']) or p['titre']
    bonne, mauvaise = photo('File:Marion Cotillard-1061.jpg'), photo('File:Ashley Park Emily in Paris.jpg')
    assert K.retenir(COTILLARD, [mauvaise, bonne], prendre, lambda c: face((700, 500, 500, 600)), 620)[0] is bonne and prises == [bonne['titre']]
    assert K.retenir(COTILLARD, [mauvaise], prendre, lambda c: face(), 620) is None


# 2. les jeux d'argent
def test_les_paris_et_les_jeux_d_argent_sont_refuses():
    for t in ('Il remporte 3 millions d’euros : ce boxeur avait parié une partie de sa fortune', 'Cédric Doumbè et les paris', 'trois millions de dollars à la suite d’un pari gagnant',
              'il avait misé une grosse somme d’argent', 'les paris sportifs', 'une soirée au casino', 'le jackpot du Loto', 'un tournoi de poker', 'les jeux d’argent'):
        assert C.sensible(t) and C.refuse(t), t
    for t in ('une exposition à Paris', 'les rues de Paris', '#paris #culture', 'PARIS EN FÊTE', 'la mise en scène', 'le film mise sur la lumière', 'https://flitnco.com/paris'):
        assert not C.sensible(t), t


# 3 bis. l'accroche
def test_l_accroche_pose_une_question_et_l_actu_y_repond():
    act = {'phrase': 'Le triptyque d’Uccello est réuni à Florence', 'detail': 'Ils étaient séparés depuis près de deux siècles.'}
    bon = {'titre': [{'t': 'POURQUOI CE TRIPTYQUE'}, {'t': 'EST UNIQUE ?', 'h': True}], 'reponse': 'séparés depuis près de deux siècles'}
    assert K.accroche(bon, act, None) is bon
    plat = {'titre': [{'t': 'FLORENCE EXPOSE'}], 'reponse': ''}
    assert K.accroche(plat, act, lambda: bon)['titre'] == bon['titre']
    for mauvais in (plat, {**bon, 'reponse': 'mille ans'}):
        try: K.accroche(mauvais, act, lambda: mauvais)
        except C.Attendu: continue
        raise AssertionError('une accroche sans réponse est partie')


# les fausses deuxièmes sources (deux articles liés par un seul prénom)
def art(source, titre, resume=''): return {'source': source, 'titre': titre, 'resume': resume}


def test_un_prenom_commun_ne_fait_pas_deux_sources():
    paires = [(art('Connaissance des Arts', 'À Florence, une exposition au Palazzo Pitti réunit 100 chefs-d’œuvre du fabuleux trésor de Laurent le Magnifique, dispersé depuis le XVe siècle',
                   'Laurent le Magnifique est entré dans la légende par son faste.'),
               art('La Dépêche', '"On trouve encore des frelons asiatiques en décembre" : Laurent, apiculteur gersois, a vu plus de 40 % de ses ruches décimées en 2026', 'Laurent, apiculteur gersois depuis 12 ans, en paye les frais.')),
              (art('Ouest France', 'Alexis Michalik évoque son expérience dans l’ultime saison d’« Emily in Paris » avec Lily Collins', 'Le comédien français incarne le patron d’une maison de haute couture.'),
               art("L'Équipe", 'Alexis Hanquinquant, champion des champions 2026 paralympiques', 'Figure du parasport français, double champion paralympique de triathlon.')),
              (art('Le Monde', 'Le Royal Palace de Kirrwiller, quarante-six ans de cabaret et une volonté de rivaliser avec le Moulin-Rouge', 'Le cabaret alsacien, créé par Pierre Meyer.'),
               art('actu.fr', 'L’avenir du Moulin de Brainans à nouveau reporté', 'Quel sera l’avenir de la scène de musique actuelle du Moulin de Brainans ?')),
              (art('RFI', 'Du Bronx à La Nouvelle-Orléans, la cuisine ouest-africaine gagne les tables des États-Unis', 'Thiéboudiène, Yassa ou Mafé ont le vent en poupe.'),
               art('ICI', 'Un homme secouru par les pompiers à Orléans, coincé sur un îlot de sable de la Loire', 'Non loin du pont de l’Europe, à Orléans.'))]
    for a, b in paires:
        assert A.grouper([a, b]) == [], a['titre']


def test_deux_vraies_sources_restent_liees():
    a = art('franceinfo', 'Bertrand Mandico : "Marion Cotillard, c’est Stradivarius, elle peut tout jouer"', '"Roma Elastica" est un film d’amour du cinéma.')
    b = art('Le Monde', 'Marion Cotillard à l’affiche dans « Roma Elastica »', 'L’actrice française incarne une star sur le déclin.')
    assert len(A.grouper([a, b])) == 1
    a = art('Le Monde', 'Le fleuve Paraguay atteint un niveau record à Asuncion', 'Le niveau du fleuve va encore augmenter, des pluies sont attendues.')
    b = art('RFI', 'Au Paraguay, le fleuve monte encore', 'Des pluies intenses font monter le niveau du fleuve.')
    assert len(A.grouper([a, b])) == 1


# 4 et 5. la dernière diapo, le chiffre faux, l'ancienne mascotte
FAUX = re.compile(r'40.?000|questions? vérifiées?|vérifie (?:chaque|tes|les) réponse', re.I)


def test_ni_chiffre_faux_ni_promesse_de_verification():
    fin = G.slide_flit({})
    assert not FAUX.search(fin) and 'Choisis un sujet, invite tes amis, jouez ensemble.' in fin
    assert 'App Store et Google Play' in fin
    assert not any(FAUX.search(t) for t in V.ETAPES_FLIT)
    for f in glob.glob(os.path.join(RACINE, 'gabarits', '*.py')) + [os.path.join(RACINE, 'chaine', n) for n in ('video.py', 'linkedin.py', 'youtube.py', 'castor.py', 'short.py', 'semaine.py')
                                                                    if os.path.exists(os.path.join(RACINE, 'chaine', n))]:
        assert not FAUX.search(open(f).read()), f


def test_un_texte_qui_dit_le_chiffre_faux_ne_part_plus_nulle_part():
    for t in ('Plus de 40 000 questions vérifiées', '40.000 questions', 'Flit écrit tes questions et vérifie chaque réponse.', {'t': ['Plus de 40 000 questions']}):
        try: C.verifier_sensible(t)
        except C.Attendu: continue
        raise AssertionError(t)
    C.verifier_sensible('Le stade compte 40 000 places')


def test_l_ancienne_mascotte_et_l_ancien_ecran_ont_quitte_le_depot():
    for f in ('MultiHubSalleScene.png', 'home.png', 'FlitMiniCheer.png'):
        assert not os.path.exists(os.path.join(RACINE, 'public', f)), f
    code = ''.join(open(f).read() for d in ('gabarits', 'chaine') for f in glob.glob(os.path.join(RACINE, d, '*.py')))
    assert not re.search(r"MultiHubSalleScene|home\.png|FlitMiniCheer", code)
    assert video.CASTOR.endswith('castor_cube.png') and os.path.exists(video.CASTOR)  # la réserve et la vidéo du jour se montent avec lui
    for f in re.findall(r'@img/([^"]+)', G.slide_flit({})):
        assert os.path.exists(os.path.join(RACINE, 'public', f)), f


def test_une_diapo_d_un_essai_plus_long_ne_part_pas_avec_le_carrousel():
    import tempfile, carrousel as CA
    CA.RACINE, vrai = tempfile.mkdtemp(), (CA.RACINE, CA.G.ecrire_jour, CA.lancer, CA.chrome)
    d = os.path.join(CA.RACINE, 'sortie', '2712')
    for x, n in (('carrousel_html', '07.html'), ('carrousel', '07.jpg')):
        os.makedirs(os.path.join(d, x)); open(os.path.join(d, x, n), 'w').write('ancienne')
    def ecrire(jour, dossier):
        os.makedirs(dossier, exist_ok=True); p = os.path.join(dossier, '01.html'); open(p, 'w').write('neuve'); return [p]
    def rendu(cmd, env=None):
        os.makedirs(cmd[4], exist_ok=True)
        for f in os.listdir(cmd[3]): open(os.path.join(cmd[4], f.replace('.html', '.jpg')), 'w').write('image')
    CA.G.ecrire_jour, CA.lancer, CA.chrome = ecrire, rendu, lambda: 'chrome'
    try: assert [os.path.basename(p) for p in CA.rendre('2712', {})] == ['01.jpg']
    finally: CA.RACINE, CA.G.ecrire_jour, CA.lancer, CA.chrome = vrai


def test_aucune_ponctuation_ne_commence_une_ligne():
    assert G.E('Paris : « Emily », fini ?') == 'Paris\u00a0: «\u00a0Emily\u00a0», fini\u00a0?'


if __name__ == '__main__':
    T = [(n, f) for n, f in list(globals().items()) if n.startswith('test_')]; rates = 0
    for n, f in T:
        try: f(); print('ok   ', n)
        except BaseException as x: rates += 1; import traceback; print('ÉCHEC', n, type(x).__name__, str(x)[:300], traceback.extract_tb(x.__traceback__)[-1].lineno)
    print(f'{len(T) - rates}/{len(T)}'); sys.exit(bool(rates))
