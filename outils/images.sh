#!/bin/bash
# Une machine GitHub calcule UNE image par Z-Image Turbo (licence Apache 2.0) : images.sh fiche.json <nom> <dossier>. 1 330 s en 720x1280.
set -euo pipefail
P=$(jq -c --arg n "$2" '.images[]|select(.nom==$n)' "$1"); N=$(jq -r .nom <<<"$P"); S="$3"; mkdir -p "$S"; [ -s "$S/$N.png" ] && { echo "déjà faite : $N"; exit 0; }
jq -r .prompt <<<"$P" > /tmp/p.txt; D=${RUNNER_TEMP:-/tmp}/sd; mkdir -p "$D"; H=https://huggingface.co
curl -sfL --retry 6 -o "$D/m.gguf" $H/leejet/Z-Image-Turbo-GGUF/resolve/main/z_image_turbo-Q4_K.gguf
curl -sfL --retry 6 -o "$D/t.gguf" $H/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/main/Qwen3-4B-Instruct-2507-Q4_K_M.gguf
curl -sfL --retry 6 -o "$D/v.safetensors" $H/Comfy-Org/z_image_turbo/resolve/main/split_files/vae/ae.safetensors
curl -sfL --retry 6 -o "$D/sd.zip" https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1307-0a45f1e/sd-master-0a45f1e-bin-Linux-Ubuntu-24.04-x86_64.zip
unzip -qo "$D/sd.zip" -d "$D/o"; B=$(find "$D/o" -type f -name sd-cli); chmod +x "$B"; T=$(date +%s)
LD_LIBRARY_PATH=$(dirname "$B") "$B" --diffusion-model "$D/m.gguf" --vae "$D/v.safetensors" --llm "$D/t.gguf" --prompt-file /tmp/p.txt --cfg-scale 1.0 --steps 8 \
  -W "$(jq -r .l <<<"$P")" -H "$(jq -r .h <<<"$P")" --seed "$(jq -r '.graine // 7' <<<"$P")" -t 4 --diffusion-fa --vae-tiling -o "$S/$N.tmp.png" > /tmp/j.txt 2>&1 || { tail -15 /tmp/j.txt; exit 1; }
mv "$S/$N.tmp.png" "$S/$N.png"; echo "MESURE image $N : $(( $(date +%s) - T )) s"
