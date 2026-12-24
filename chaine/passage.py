"""Un passage planifié, et sa couleur sur GitHub (fondateur, 24/12/2026 : « au plus un mail par jour » ; GitHub envoie un mail par passage
rouge, et ce jour là chaque passage l'était, une fois par heure).
  - une cause ATTENDUE (commun.Attendu : quota épuisé, pas de photo libre, faits non recoupés…) : vert, la cause va dans l'état du jour, le
    bilan du soir la dit ;
  - un DÉFAUT (tout le reste) : trois essais dans le passage, puis rouge, une fois par jour ; le même jour, un défaut de plus est noté dans
    l'état et le bilan le dit, sans second mail ;
  - un essai à la main (FLIT_PUBLIER=non) montre toujours son erreur."""
import os, sys, time, traceback
from commun import Attendu, etat_ecrire, etat_lire, log, maintenant, noter_passage

PAUSE = 240  # secondes entre deux essais d'un défaut (une panne de Post for Me ou de la voix passe souvent en quelques minutes)


class SansNouvelEssai(RuntimeError):
    """Un défaut qui se dit tout de suite : le refaire n'y changerait rien (la vidéo de réserve est déjà partie, un envoi a été coupé)."""


def mail_du_jour(par, cause, cle=None):
    """Vrai si ce mail peut partir : le premier du jour. L'état le retient."""
    e = etat_lire(cle)
    if e.get('mail'):
        return False
    e['mail'] = {'par': par, 'cause': str(cause)[:300], 'heure': f'{maintenant():%H h %M}'}
    etat_ecrire(e, cle)
    return True


def passage(quoi, faire):
    essais = max(1, int(os.environ.get('FLIT_ESSAIS') or 3))
    for k in range(1, essais + 1):
        try:
            return faire()
        except (Exception, SystemExit) as x:
            if os.environ.get('FLIT_PUBLIER', 'oui') != 'oui':
                raise
            if isinstance(x, SystemExit) and not x.code:
                return None
            if isinstance(x, Attendu):
                log(f'{quoi} : rien à publier pour ce passage :', x)
                noter_passage(quoi, x)
                return None
            traceback.print_exc()
            if k < essais and not isinstance(x, SansNouvelEssai):
                log(f'essai {k} raté, nouvel essai dans {PAUSE // 60} min')
                time.sleep(PAUSE)
                continue
            cause = f'DÉFAUT {type(x).__name__} : {x}'
            noter_passage(quoi, cause)
            if not mail_du_jour(quoi, cause):
                log('défaut noté dans l’état du jour ; le mail d’échec du jour est déjà parti :', etat_lire()['mail']['cause'])
                return None
            sys.exit(f'{quoi} : {cause}')
