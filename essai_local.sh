#!/bin/zsh
# Lance une étape de la chaîne sur le Mac, en essai (rien n'est publié), avec les clés lues sur le disque (jamais affichées).
# Usage : ./essai_local.sh chaine/carrousel.py
ENV=~/Desktop/flit-api/.env
val() { grep -E "^$1=" $ENV | head -1 | cut -d= -f2- | sed -e 's/^["'"'"']//' -e 's/["'"'"']$//'; }
export FLIT_GEMINI_FREE_TIER="$(val FLIT_GEMINI_FREE_TIER)" APIFY_API="$(val APIFY_API)" POST_FORME="$(val POST_FORME)" FLIT_API_KEY="$(val FLIT_API_KEY)"
export FLIT_ETAT="${FLIT_ETAT:-etat_local}"
export GOOGLE_TTS_CLE="$(cat ~/flit-google-tts-cle.txt)" FLIT_PUBLIER="${FLIT_PUBLIER:-non}"
cd "$(dirname "$0")" && python3 -I "$@"
