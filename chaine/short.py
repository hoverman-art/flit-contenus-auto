"""Le Short « actu ciné du jour » (fondateur, 11/12/2026 : « créer des Shorts et du contenu automatique sur l'actu du moment, que le LLM
Flit peut traiter comme fait insolite, pour viser un plus grand public »). Son retour sur le premier essai, le même jour : « le short est
trop court […] prends une niche sur le cinéma en parlant des nouvelles séries, ou les quiz en lien avec le catalogue "cette semaine",
pour rester dans l'actu, et la vidéo peut durer jusqu'à 1:30 ». Le 15/12/2026 le fondateur retire tout « fait insolite » : le Short ne
parle que de l'actu du moment (cinéma et séries) et ne se dit plus « insolite ».
Donc : UNE actu de cinéma ou de série du moment, recoupée par deux médias, racontée par ses détails les plus étonnants, en 60 à 90
secondes ; de préférence liée à un sujet du catalogue « Cette semaine » de Flit (semaine.py), et « Tape « X » dans Flit » ne nomme qu'un
sujet qui existe dans Flit. Tout le reste est la vidéo montée (video.produire) : mêmes refus, mêmes recoupements des chiffres, même
relecture des faits, même voix Fenrir, mêmes photos et plans LIBRES crédités (jamais un extrait de film, de série ou de bande annonce,
même cité : plans.py), même contrôle avant l'envoi, plus le dictionnaire sur le texte lu.
Le lundi et le mercredi : les jours SANS post sur TikTok et Instagram (commun.au_programme), pour ne rien doubler. Il ne
part que sur YouTube (reglages.json, short_reseaux), et seulement si short_publier est allumé (reglages.json) : YouTube allumé pour les posts ne le rallume pas.
Usage : python3 chaine/short.py        (FLIT_PUBLIER=non pour un essai sans publication ; FLIT_FORMAT=short pour forcer le jour)"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gabarits'))
import actus as A, semaine as S, video as Vd, youtube as Y
from passage import passage
from commun import aujourdhui, au_programme, en_service, etape, etat_lire, historique_ajouter, log

JOURS = (0, 2)  # lundi, mercredi (le vendredi est un jour de carrousel depuis le 15/12/2026)
HEURES = 96        # une sortie ou une série reste « du moment » plusieurs jours
# La niche : le cinéma et les séries (films, sorties, tournages, plateformes, prix)
ECRANS = re.compile(r"\b(films?|cin[ée]mas?|cin[ée]astes?|s[ée]ries?|saison \d|[ée]pisodes?|bandes? annonces?|r[ée]alisat(?:eur|rice)s?|acteurs?|actrices?|"
                    r"tournages?|box office|netflix|disney|prime video|hbo|canal\+?|apple tv|festival de cannes|oscars?|c[ée]sars?|"
                    r"golden globes?|castings?|blockbusters?|longs? m[ée]trages?|courts? m[ée]trages?|films? d'animation|pixar|marvel|"
                    r"sc[ée]narios?|sc[ée]naristes?|en salles?|saga|trilogie|adaptation)\b", re.I)
CONSIGNES = A.CONSIGNES + ("\nCe Short parle de CINÉMA ou de SÉRIES, pour le GRAND PUBLIC : préfère le film, la série ou la saga que tout le "
                           "monde connaît, et dont des détails VRAIS surprennent (un chiffre inattendu, une première, un record, une "
                           "coïncidence, une origine méconnue, un secret de tournage). Chaque détail vient des articles, jamais de toi. "
                           "Jamais une critique ni un avis sur le film, jamais un potin sur la vie privée d'une personne.")
HASHTAGS = ('cinema', 'film', 'films', 'serie', 'series', 'culture', 'actu', 'quiz')  # 15/12/2026 : plus de #faitinsolite ni #lesaviezvous
SERIE = dict(Vd.ACTU, cle='short', prefixe='short', etiquette='ACTU CINÉ DU JOUR', consignes=CONSIGNES, tags=['#shorts', '#actu'],
             consigne="le texte d'un Short vertical de 60 à 90 secondes, lu par une voix d'homme vive et chaleureuse, sur UNE des actus "
                      "de cinéma ou de série ci dessous : choisis celle dont les détails vrais étonneront le plus de monde, et raconte la "
                      "PAR ces détails, comme une suite de faits d'actu qu'on a envie de répéter. Le spectateur comprend en trois "
                      "secondes de quoi on parle, et apprend un fait nouveau à chaque phrase. Aucun adjectif creux (culte, incroyable, "
                      "magique, génial) que les articles ne donnent pas.",
             longueur="11 à 13 phrases parlées (la phrase Flit et la question comprises), 950 à 1 200 caractères en tout",
             accroche="l'accroche, 14 mots au plus, qui commence par « L'actu du jour : » et donne envie de connaître la suite",
             arc="1. l'accroche, 14 mots au plus, qui commence par « L'actu du jour : » (le détail qui surprend, pas encore l'explication) ;\n"
                 "2. le fait d'actu en clair : quel film ou quelle série, qui, quand, avec le chiffre qui frappe ;\n"
                 "3. et 4. l'explication du détail étonnant (d'où il vient, comment c'est possible) ;\n"
                 "5. et 6. qui est derrière : le réalisateur, les acteurs, le lieu de tournage (de quoi faire tomber des pastilles) ;\n"
                 "7. et 8. deux autres faits étonnants des articles, un par phrase (un chiffre, une première, une origine) ;\n"
                 "9. ce qu'on en retient, ou ce qui arrive ensuite (une date de sortie, une suite), si les articles le disent ;\n"
                 "10. la source : le média ou l'institution qui l'annonce.",
             sujet_flit="le film, la série ou la saga quand c'est un sujet du catalogue de Flit donné plus haut, sinon « Cinéma »",
             bornes=(10, 15, 880, 1300), duree=(60, 90), orthographe=True, hashtags_permis=HASHTAGS,
             jeu='et abonne toi pour la prochaine actu')


def au_programme_short(d=None):
    """Vrai le lundi et le mercredi, quand rien d'autre n'est prévu ce jour là ; FLIT_FORMAT=short force un essai."""
    if os.environ.get('FLIT_FORMAT', '').strip() == 'short':
        return True
    d = d or aujourdhui()
    return d.weekday() in JOURS and au_programme(d) is None


def d_ecran(x):
    return bool(ECRANS.search(f"{x.get('titre', '')} {(x.get('resume') or '')[:300]}"))


def catalogue_d_abord(histoires, catalogue):
    """Les histoires qui touchent un sujet « écrans » du catalogue de la semaine passent devant ; l'ordre du modèle tient dans chaque groupe."""
    cles = [S._cle(c['titre']) for c in catalogue if S.d_ecran(c) and len(S._cle(c['titre'])) >= 6]
    def liee(h):
        t = A.normaliser(str(h.get('sujet', '')) + ' ' + ' '.join(a.get('titre', '') for a in h.get('articles') or []))
        return any(c in t for c in cles)
    return sorted(histoires, key=lambda h: not liee(h))


def actus_du_jour():
    """Trois actus de cinéma ou de série recoupées par deux médias, les sujets déjà publiés écartés (actus.choisir lit les 40 derniers
    posts), celles du catalogue « Cette semaine » de Flit d'abord."""
    catalogue = etape('short_catalogue', S.sujets)
    log('catalogue de la semaine :', [c['titre'] for c in catalogue if S.d_ecran(c)] or 'aucun sujet « écrans » lisible')

    def histoires():
        items = [x for x in A.collecter(heures=HEURES) if d_ecran(x)]
        log(len(items), 'articles de cinéma ou de série sur', HEURES, 'heures')
        return catalogue_d_abord(A.enrichir(A.choisir(items, n=6)), catalogue) if items else []
    hs = etape('short_histoires', histoires)
    if not hs:
        return []
    titres = ', '.join('« ' + c['titre'] + ' »' for c in catalogue if S.d_ecran(c))
    consignes = CONSIGNES + (f"\nSujets du catalogue de Flit cette semaine : {titres}. Une actu qui touche l'un d'eux passe d'abord." if titres else '')
    return etape('short_actus', lambda: A.rediger(hs, garder=3, consignes=consignes, relire=False, phrase_max=160))


def sujet_sur(d, actus):
    """Le sujet de « Tape « X » dans Flit » : un sujet qui existe dans Flit (semaine.sujet_sur)."""
    actu = actus[d['actu']] if isinstance(d.get('actu'), int) and 0 <= d['actu'] < len(actus) else {}
    texte = ' '.join([str(actu.get('sujet', '')), str(actu.get('phrase', ''))] + [str(p.get('dit', '')) for p in d.get('phrases') or [] if isinstance(p, dict)])
    catalogue = etape('short_catalogue', S.sujets)
    sujet = S.sujet_sur(str(d.get('sujet', '')), texte, catalogue, etape('short_sujets_publics', S.publics))
    log('sujet à taper dans Flit :', sujet, '(proposé par le modèle :', d.get('sujet'), ')')
    return sujet


def main():
    if not en_service():
        return
    if not au_programme_short():
        log('pas de Short aujourd’hui (lundi et mercredi seulement)')
        return
    essai = os.environ.get('FLIT_PUBLIER', 'oui') != 'oui'
    reseaux = [r for r in (Y.reglages().get('short_reseaux') or ['youtube']) if r in ('youtube', 'tiktok', 'instagram')]
    if not essai and not Y.short_allume() and not ({'tiktok', 'instagram'} & set(reseaux)):
        log('Short : la publication du Short est éteinte (reglages.json, short_publier) : rien n’est produit, aucun appel au modèle')
        return
    deja = etat_lire().get('short') or {}
    if not essai and any(deja.get(r) not in (None, 'essai', 'eteint') for r in ('youtube', 'tiktok', 'instagram')):
        log('Short déjà publié aujourd’hui :', {r: deja.get(r) for r in ('youtube', 'tiktok', 'instagram')})
        return
    actus = actus_du_jour()
    if not actus:
        log('aucune actu de cinéma ou de série recoupée par deux médias : pas de Short aujourd’hui')
        return
    pub = Vd.produire(actus, dict(SERIE, reseaux=tuple(r for r in reseaux if r != 'youtube'), sujet_sur=sujet_sur))
    if any(pub.get(r) not in (None, 'essai', 'eteint') for r in ('youtube', 'tiktok', 'instagram')):
        historique_ajouter([pub['actu']])


if __name__ == '__main__':
    passage('short', main)
