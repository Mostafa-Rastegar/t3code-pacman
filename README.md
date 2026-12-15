<p align="center">
  <img src="assets/banner.svg" alt="Pac-Man Arcade for T3 Code" width="100%" />
</p>

# t3code-pacman

A living **180-second Pac-Man arcade theme** for [T3 Code](https://t3.codes) — deep black CRT canvas, electric blue double-line maze borders, warm phosphor highlights, arcade menu sidebar, and a real simulated Pac-Man match running behind your chat with **zero JavaScript**.

## Install

### macOS / Linux

```bash
curl -fsSL https://raw.githubusercontent.com/mmahdishokri/t3code-pacman/main/install.sh | bash
```

### Windows (PowerShell)

```powershell
New-Item -ItemType Directory -Force "$HOME\.t3\userdata\themes" | Out-Null
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/mmahdishokri/t3code-pacman/main/pacman.json" -OutFile "$HOME\.t3\userdata\themes\pacman.json"
```

### Manual (UI)

Download [`pacman.json`](https://raw.githubusercontent.com/mmahdishokri/t3code-pacman/main/pacman.json) and import it in **T3 Code → Settings → Appearance → Add a theme**.

## Highlights

- **Real 3-minute match (180s):** Simulated in Python and baked into pure CSS + SVG SMIL — **233/233 pellets**, **4/4 Power Pellets**, frightened ghosts with blue/white warning flashes, escalating score popups (`200` / `400`), eyes racing back to the Ghost House, and bonus fruits.
- **Zero illegal pass-throughs:** Verified across all 600 ticks (0 hostile collisions, 0 mid-tick edge swaps).
- **Arcade menu sidebar:** CRT bezel, `1UP / HIGH SCORE` cabinet footer, and glowing Pac-Man thread cursors on hover & active selection.
- **High-contrast reading scrim:** Translucent dark CRT backing behind messages so text stays razor-sharp over the live maze.

## Regenerate

```bash
python3 scripts/generate.py
```

Runs the 180s simulator, verifies zero wall/ghost collisions, and outputs `pacman.json`.
