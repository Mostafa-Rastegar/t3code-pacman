#!/usr/bin/env bash
set -euo pipefail

THEMES_DIR="${T3_THEMES_DIR:-$HOME/.t3/userdata/themes}"
THEME_URL="https://raw.githubusercontent.com/mmahdishokri/t3code-pacman/main/pacman.json"

mkdir -p "$THEMES_DIR"
curl -fsSL "$THEME_URL" -o "$THEMES_DIR/pacman.json"

echo "Installed Pac-Man Arcade -> $THEMES_DIR/pacman.json"
echo "Open T3 Code -> Settings -> Appearance -> Pac-Man Arcade"
