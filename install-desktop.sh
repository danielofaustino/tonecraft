#!/bin/sh
# Coloca o ToneCraft no menu de aplicativos do Ubuntu (so para o seu usuario). Para remover:
#   rm ~/.local/share/applications/tonecraft.desktop
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"; mkdir -p "$APPS"
cat >"$APPS/tonecraft.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=ToneCraft
Comment=Timbres, gravação e vídeo com a Ampero II Stage
Exec=$DIR/tonecraft
Icon=$DIR/ui/icon.svg
Terminal=false
Categories=AudioVideo;Audio;Music;
StartupWMClass=ToneCraft
DESK
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" 2>/dev/null || true
echo "ToneCraft instalado no menu: $APPS/tonecraft.desktop"
