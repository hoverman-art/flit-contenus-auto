#!/bin/bash
# Le modèle libre du robot, sur la machine GitHub : Gemma 4 26B A4B (13,6 Go), 94 s de téléchargement. « vision » ajoute l'œil (1,2 Go) :
# sur 16 Go il ralentit tout (4 jetons par seconde sans lui, 1 à 2 avec, mesuré le 25/12/2026), on ne le charge que pour regarder une image.
set -euo pipefail
# --cache-ram 0 : sans lui le serveur garde jusqu'à 8 Go d'anciennes questions en mémoire, le modèle n'y tient plus et tout ralentit d'heure en heure.
D=${RUNNER_TEMP:-/tmp}/llama; mkdir -p "$D"; cd "$D"
pkill llama-server && sleep 3 || true
[ -d bin ] || { mkdir bin; curl -sfL --retry 4 https://github.com/ggml-org/llama.cpp/releases/download/b13710/llama-b13710-bin-ubuntu-x64.tar.gz | tar xz -C bin; }
H=https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF/resolve/main
[ -f m.gguf ] || { curl -sfL --retry 6 -C - -o m.part "$H/gemma-4-26B-A4B-it-UD-IQ4_XS.gguf"; mv m.part m.gguf; }
OEIL=(); if [ "${1:-}" = vision ]; then curl -sfL --retry 6 -o oeil.gguf "$H/mmproj-BF16.gguf"; OEIL=(--mmproj "$D/oeil.gguf"); fi
B=$(find "$D" -name llama-server -type f | head -1)
LD_LIBRARY_PATH=$(dirname "$B") nohup "$B" -m "$D/m.gguf" "${OEIL[@]}" -c 14336 -np 1 -t 4 --cache-ram 0 --ctx-checkpoints 2 --port 8080 --jinja --no-warmup > "$D/journal.txt" 2>&1 &
for _ in $(seq 120); do curl -sf http://127.0.0.1:8080/health >/dev/null && { echo "modèle prêt en ${SECONDS} s"; free -g | sed -n 2p; exit 0; }; sleep 3; done
tail -30 "$D/journal.txt"; exit 1
