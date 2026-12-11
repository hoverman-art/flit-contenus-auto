"""Le Short « insolite du jour » (fondateur, 11/12/2026 : « créer des Shorts et du contenu automatique sur l'actu du moment, que le LLM
Flit peut traiter comme fait insolite, pour viser un plus grand public »). Une actu du jour, recoupée par deux médias, racontée par son
détail le plus étonnant, en 20 à 35 secondes. Tout le reste est la vidéo montée (video.produire) : mêmes refus, mêmes recoupements des
chiffres, même relecture des faits, même voix Fenrir, mêmes photos et plans libres crédités, même contrôle avant l'envoi.
Le lundi, le mercredi et le vendredi : les jours SANS post sur TikTok et Instagram (commun.au_programme), pour ne rien doubler. Il ne
part que sur YouTube (reglages.json, short_reseaux), et seulement si la publication YouTube est allumée (youtube_publier).
Usage : python3 chaine/short.py        (FLIT_PUBLIER=non pour un essai sans publication ; FLIT_FORMAT=short pour forcer le jour)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gabarits'))
import actus as A, video as Vd, youtube as Y
from commun import aujourdhui, au_programme, en_service, etape, etat_lire, historique_ajouter, log

JOURS = (0, 2, 4)  # lundi, mercredi, vendredi
CONSIGNES = A.CONSIGNES + ("\nCe Short s'adresse au GRAND PUBLIC : préfère l'actu que tout le monde peut comprendre sans rien connaître "
                           "au sujet, et dont un détail VRAI surprend (un chiffre inattendu, une première, un record, une coïncidence, "
                           "une origine méconnue). Le détail étonnant vient des articles, jamais de toi.")
SERIE = dict(Vd.ACTU, cle='short', prefixe='short', etiquette='INSOLITE DU JOUR', consignes=CONSIGNES, tags=['#shorts', '#faitinsolite'],
             consigne="le texte d'un Short vertical de 20 à 35 secondes, lu par une voix d'homme vive et chaleureuse, sur UNE des actus "
                      "ci dessous : choisis celle dont un détail vrai étonnera le plus de monde, et raconte la PAR ce détail, comme un "
                      "fait insolite qu'on a envie de répéter. Le spectateur comprend en trois secondes de quoi on parle.",
             longueur="6 à 8 phrases parlées (la phrase Flit et la question comprises), 300 à 560 caractères en tout",
             accroche="l'accroche, 14 mots au plus, qui commence par « L'insolite du jour : » et donne envie de connaître la suite",
             arc="1. l'accroche, 14 mots au plus, qui commence par « L'insolite du jour : » (le détail qui surprend, pas encore l'explication) ;\n"
                 "2. le fait d'actu en clair : qui, quoi, où, avec le chiffre qui frappe ;\n"
                 "3. et 4. l'explication du détail étonnant (d'où il vient, comment c'est possible) ;\n"
                 "5. ce qu'on en retient, ou ce que ça change ;\n"
                 "6. la source : le média, la revue ou l'institution qui l'annonce.",
             bornes=(5, 9, 260, 640), jeu='et abonne toi pour le prochain fait insolite')


def au_programme_short(d=None):
    """Vrai le lundi, le mercredi et le vendredi, quand rien d'autre n'est prévu ce jour là ; FLIT_FORMAT=short force un essai."""
    if os.environ.get('FLIT_FORMAT', '').strip() == 'short':
        return True
    d = d or aujourdhui()
    return d.weekday() in JOURS and au_programme(d) is None


def actus_du_jour():
    """Trois actus du jour recoupées par deux médias, les sujets déjà publiés écartés (actus.choisir lit les 40 derniers posts)."""
    def histoires():
        items = A.collecter(heures=40)
        return A.enrichir(A.choisir(items, n=6)) if items else []
    hs = etape('short_histoires', histoires)
    if not hs:
        return []
    return etape('short_actus', lambda: A.rediger(hs, garder=3, consignes=CONSIGNES, relire=False, phrase_max=160))


def main():
    if not en_service():
        return
    if not au_programme_short():
        log('pas de Short aujourd’hui (lundi, mercredi et vendredi seulement)')
        return
    essai = os.environ.get('FLIT_PUBLIER', 'oui') != 'oui'
    reseaux = [r for r in (Y.reglages().get('short_reseaux') or ['youtube']) if r in ('youtube', 'tiktok', 'instagram')]
    if not essai and not Y.allume() and not ({'tiktok', 'instagram'} & set(reseaux)):
        log('Short : la publication YouTube est éteinte (reglages.json) : rien n’est produit, aucun appel au modèle')
        return
    deja = etat_lire().get('short') or {}
    if not essai and any(deja.get(r) not in (None, 'essai', 'eteint') for r in ('youtube', 'tiktok', 'instagram')):
        log('Short déjà publié aujourd’hui :', {r: deja.get(r) for r in ('youtube', 'tiktok', 'instagram')})
        return
    actus = actus_du_jour()
    if not actus:
        log('aucune actu recoupée aujourd’hui : pas de Short')
        return
    pub = Vd.produire(actus, dict(SERIE, reseaux=tuple(r for r in reseaux if r != 'youtube')))
    if any(pub.get(r) not in (None, 'essai', 'eteint') for r in ('youtube', 'tiktok', 'instagram')):
        historique_ajouter([pub['actu']])


if __name__ == '__main__':
    main()
