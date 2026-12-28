"""Le post du jour (fondateur, 26/12/2026 : « leur publication chaque jour avec en plus des carousel »). UN seul lancement pour tous les contenus :
c'est lui qui garantit qu'il n'y a jamais deux posts le même jour sur un même réseau. Le contenu prévu (commun.au_programme) passe d'abord ; s'il
n'est pas prêt, un carrousel prend sa place ; si le carrousel ne peut pas se faire, une vidéo de la réserve, à partir de 14 h.
Usage : python3 chaine/jour.py        (FLIT_JOUR=AAAA-MM-JJ pour programmer un jour à venir ; FLIT_PUBLIER=non pour un essai ; FLIT_FORMAT pour forcer un contenu, commun.FORMATS)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gabarits'))
import carrousel, castor, commun, doc_envoi, reserve, video
from commun import INSTAGRAM, LINKEDIN, TIKTOK, Attendu, au_programme, en_service, etat_ecrire, etat_lire, log, noter_passage, parti
from passage import SansNouvelEssai, passage
from youtube import YOUTUBE

TROP_TARD = (23, 0)      # un post préparé après cette heure partirait le lendemain, et le lendemain aurait deux posts
COMPTES = {'tiktok': TIKTOK, 'instagram': INSTAGRAM, 'youtube': YOUTUBE, 'linkedin': LINKEDIN}


def documentaire():
    if not doc_envoi.actif(): raise Attendu('le documentaire est éteint (etat/documentaire_reglage.json)')
    return doc_envoi.publier()


def un_carrousel():
    if commun.quota_epuise(): raise commun.QuotaEpuise(commun.quota_epuise())      # rien n'est retenté : le modèle ne répondra plus aujourd'hui
    return carrousel.faire()


FAIRE = {'castor': lambda: castor.publier(), 'documentaire': documentaire, 'carrousel': un_carrousel, 'carrousel_vendredi': un_carrousel}


def deja_pris():
    """Ce qui occupe déjà la journée sur un des réseaux de ce lancement : [(réseau, identifiant)]. Post for Me fait foi, même si l'état s'est perdu."""
    midi = etat_lire().get('midi') or {}; a_part = {midi.get(r) for r in COMPTES}      # la pub de 12 h 15 (midi.py) est un second rendez vous : ses posts, et eux seuls, ne prennent pas la journée
    return [(r, i) for _, i, comptes in commun.posts_du_jour() for r, c in COMPTES.items() if c in comptes and i not in a_part and commun.reseau_voulu(r)]


def main():
    p, essai = au_programme(), os.environ.get('FLIT_PUBLIER', 'oui') != 'oui'
    if not en_service() or not p: return
    if p.startswith('video_'): return video.main()                                # lancé à la main (FLIT_FORMAT)
    h = commun.maintenant(); heure = (h.hour, h.minute); d = commun.aujourdhui(); en_avance = h.date() < d      # programmé depuis le Mac, un jour à l'avance (FLIT_JOUR)
    if not essai:
        e = etat_lire()
        if parti(e.get('video')) or parti(e.get('carrousel')): log('le post du jour est déjà parti'); return
        if e.get('video_envoi') and not e.get('video'): video.reprendre_l_envoi(e)
        pris = deja_pris()
        if pris:
            log('la journée a déjà son post, rien de plus :', pris); e = etat_lire(); e['jour_pris'] = pris; etat_ecrire(e); return
        if h.date() > d or (h.date() == d and heure >= TROP_TARD): raise Attendu('trop tard pour aujourd’hui : le post partirait demain')
    causes, defaut = [], None
    for quoi in dict.fromkeys((p, p if p.startswith('carrousel') else 'carrousel')):
        try:
            pub = FAIRE[quoi]()
        except (Exception, SystemExit) as x:
            if not essai and (etat_lire().get('video_envoi') or deja_pris()): raise      # l'envoi avait commencé : le passage suivant regarde d'abord ce qui est parti
            if not isinstance(x, Attendu): defaut = defaut or x
            causes.append(f"{quoi} : {'' if isinstance(x, Attendu) else 'DÉFAUT ' + type(x).__name__ + ' : '}{x}"); log('pas de', causes[-1]); continue
        if causes and not essai: relever(quoi, causes, defaut)
        return pub
    if (en_avance or heure < video.HEURE_RESERVE) and not essai:
        if defaut: raise defaut
        raise Attendu(f"{' | '.join(causes)} (la réserve attend {video.HEURE_RESERVE[0]} h, le jour même)")
    log('LA RÉSERVE PREND LA PLACE DU CARROUSEL :', ' | '.join(causes)[:300])
    if essai and not reserve.disponibles(): raise Attendu('la réserve est vide')
    return video.publier_la_reserve(' | '.join(causes), defaut)


def relever(quoi, causes, defaut):
    """Le post est parti, mais ce n'est pas celui prévu : le bilan le dit ; un vrai défaut finit en rouge, une fois."""
    e = etat_lire(); cle = 'carrousel' if quoi.startswith('carrousel') else 'video'
    e.setdefault(cle, {})['a_la_place'] = ' | '.join(causes)[:400]; etat_ecrire(e)
    if defaut: raise SansNouvelEssai(f'un {quoi} est parti à la place du contenu prévu, tombé sur un défaut : {type(defaut).__name__} : {defaut}') from defaut
    noter_passage('post du jour', ' | '.join(causes))


if __name__ == '__main__':
    passage('post du jour', main)
