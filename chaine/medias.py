"""Où vont les images calculées, les montages et les films. Sur la machine du fondateur, etat_local/medias.txt nomme les disques dans l'ordre de préférence (le plus
rapide d'abord), un par ligne ; le premier qui est branché sert. Ce fichier n'est jamais dans le dépôt : sur GitHub, rien ne change."""
import os
from commun import RACINE


def dossier(defaut, liste=os.path.join(RACINE, 'etat_local', 'medias.txt'), racine=RACINE):
    if os.environ.get('FLIT_DOCUMENTAIRES'): return os.environ['FLIT_DOCUMENTAIRES']
    for l in open(liste, encoding='utf-8') if os.path.exists(liste) else []:
        d = os.path.join(racine, l.rstrip('\n'))                      # une adresse entière reste entière ; une espace finale fait partie du nom
        if l.strip() and os.path.isdir(d): return d
    return os.path.join(racine, *defaut.split('/'))
