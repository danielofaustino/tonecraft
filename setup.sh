#!/bin/sh
# Ubuntu 24.04+ / PipeWire. Nada e instalado fora de .venv; nao usa sudo.
set -e
cd "$(dirname "$0")"
for c in ffmpeg pw-record pw-link pw-metadata amidi node cmake g++; do
  command -v "$c" >/dev/null || echo "falta: $c (apt: ffmpeg pipewire-bin alsa-utils nodejs cmake g++)"
done
python3 -m venv --without-pip .venv
P="python3 -m pip --python .venv/bin/python install -q"
$P torch torchaudio --index-url https://download.pytorch.org/whl/cpu
$P numpy demucs soundfile mido lzokay "yt-dlp[default]"
# --no-deps: uma dependencia declarada (tone-analyzer) e um repo privado e nao e usada aqui
$P --no-deps "git+https://github.com/jpfaria/hotone-ampero-2@9c868b04d90e4d5a33b3bd2cf7683dc2fedc18f3"
echo "pronto: ./guitarreel doctor"
