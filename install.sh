#!/usr/bin/env bash
# Install gnome-bg-clock: script + fonts + systemd user timer.
set -euo pipefail

DSEG_URL="https://github.com/keshikan/DSEG/releases/download/v0.46/fonts-DSEG_v046.zip"
FONT_DIR="$HOME/.local/share/fonts/dseg"

cd "$(dirname "$0")"

install -Dm755 deskclock-wallpaper.py "$HOME/.local/bin/deskclock-wallpaper.py"
install -Dm644 systemd/deskclock-wallpaper.service \
               systemd/deskclock-wallpaper.timer -t "$HOME/.config/systemd/user/"

mkdir -p "$FONT_DIR" /tmp/dseg-fetch
curl -fsSL -o /tmp/dseg-fetch/dseg.zip "$DSEG_URL"
unzip -o -j /tmp/dseg-fetch/dseg.zip \
  '*/DSEG7-Classic/DSEG7Classic-Bold.ttf' \
  '*/DSEG14-Classic/DSEG14Classic-Regular.ttf' \
  -d "$FONT_DIR"
fc-cache -f "$FONT_DIR" 2>/dev/null || true

systemctl --user daemon-reload
systemctl --user enable --now deskclock-wallpaper.timer

echo "Done. Clock should appear at the next minute boundary."
