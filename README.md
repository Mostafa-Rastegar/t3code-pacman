<p align="center">
  <img src="assets/pacman-live.svg" alt="Pac-Man Arcade for T3 Code" width="100%" />
</p>

# t3code-pacman

A living **Pac-Man arcade theme** for [T3 Code](https://t3.codes) — deep black CRT canvas, electric blue double-line maze borders, warm phosphor highlights, arcade menu sidebar, and real simulated Pac-Man gameplay running behind your chat with **zero JavaScript**.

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

- **Real 3-minute simulated match (180s):** Baked into pure CSS + SVG SMIL — **233/233 pellets**, **4/4 Power Pellets**, frightened ghosts with blue/white warning flashes, escalating score popups (`200` / `400`), eyes racing back to the Ghost House, and bonus fruits.
- **Zero illegal pass-throughs:** Verified across every tick (0 hostile collisions, 0 mid-tick edge swaps).
- **Minimal arcade menu sidebar:** Clean CRT scanline bezel, electric blue double-line frame, and glowing Pac-Man thread cursors on hover & active selection.
- **High-contrast reading scrim:** Translucent dark CRT backing behind messages so text stays razor-sharp over the live maze.

## Regenerate

```bash
python3 scripts/generate.py
```

Runs the simulator, verifies zero wall/ghost collisions, and regenerates `pacman.json` and `assets/pacman-live.svg`.
