#!/bin/zsh
# Lance une étape de la chaîne sur le Mac, en essai (rien n'est publié), avec les clés lues sur le disque (jamais affichées).
# Usage : ./essai_local.sh chaine/carrousel.py
ENV=~/Desktop/flit-api/.env
val() { grep -E "^$1=" $ENV | head -1 | cut -d= -f2- | sed -e 's/^["'"'"']//' -e 's/["'"'"']$//'; }
export APIFY_API="$(val APIFY_API)" POST_FORME="$(val POST_FORME)" FLIT_API_KEY="$(val FLIT_API_KEY)"
# Le modèle : Gemma 3 sur Cloudflare Workers AI (fondateur, 08/12/2026), avec le compte et le jeton des CONTENUS, posés dans deux fichiers
lire() { [ -f "$1" ] && cat "$1" || true; }
export CLOUDFLARE_ACCOUNT_ID="${CLOUDFLARE_ACCOUNT_ID:-$(lire ~/flit-cloudflare-compte.txt)}" CLOUDFLARE_AI_TOKEN="${CLOUDFLARE_AI_TOKEN:-$(lire ~/flit-cloudflare-jeton.txt)}"
export FLIT_ETAT="${FLIT_ETAT:-etat_local}"
export GOOGLE_TTS_CLE="$(cat ~/flit-google-tts-cle.txt)" FLIT_PUBLIER="${FLIT_PUBLIER:-non}"
cd "$(dirname "$0")" && python3 -I "$@"
