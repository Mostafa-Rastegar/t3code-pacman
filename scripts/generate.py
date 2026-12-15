import math
import json
import urllib.parse
from collections import deque

CELL = 40
COLS = 28
ROWS = 21
W = COLS * CELL  # 1120
H = ROWS * CELL  # 840

wall_blocks = [
    (2, 2, 4, 2), (7, 2, 5, 2), (13, 1, 2, 3), (16, 2, 5, 2), (22, 2, 4, 2),
    (2, 5, 4, 1), (7, 5, 2, 3), (10, 5, 8, 1), (13, 6, 2, 2), (19, 5, 2, 3), (22, 5, 4, 1),
    (0, 7, 6, 2), (22, 7, 6, 2),
    (0, 10, 6, 3), (22, 10, 6, 3),
    (7, 9, 2, 4), (19, 9, 2, 4),
    (2, 14, 4, 1), (7, 14, 5, 1), (13, 13, 2, 2), (16, 14, 5, 1), (22, 14, 4, 1),
    (0, 16, 3, 1), (4, 16, 2, 1), (7, 16, 2, 1), (10, 16, 8, 1), (13, 17, 2, 2), (19, 16, 2, 1), (22, 16, 2, 1), (25, 16, 3, 1),
    (2, 18, 10, 1), (16, 18, 10, 1),
]

wall_cells = set()
for c, r, w, h in wall_blocks:
    for cc in range(c, c + w):
        for rr in range(r, r + h):
            wall_cells.add((cc, rr))
for cc in range(COLS):
    wall_cells.add((cc, 0))
    wall_cells.add((cc, ROWS - 1))
for rr in range(ROWS):
    if rr != 9:
        wall_cells.add((0, rr))
        wall_cells.add((COLS - 1, rr))

ghost_house_wall = set()
for cc in range(10, 18):
    for rr in range(9, 12):
        ghost_house_wall.add((cc, rr))

def is_open_pac(c, r):
    if not (0 <= c < COLS and 0 <= r < ROWS):
        return False
    return (c, r) not in wall_cells and (c, r) not in ghost_house_wall

def is_open_ghost(c, r, allow_house=False):
    if not (0 <= c < COLS and 0 <= r < ROWS):
        return False
    if (c, r) in wall_cells:
        return False
    if not allow_house and (c, r) in ghost_house_wall:
        return False
    if (c, r) in ghost_house_wall:
        if r == 9 and c in (13, 14):
            return True
        if r == 10 and 11 <= c <= 16:
            return True
        return False
    return True

def neighbors(c, r, allow_house=False, is_pac=False):
    res = []
    for dc, dr in [(1,0), (-1,0), (0,1), (0,-1)]:
        nc, nr = c + dc, r + dr
        # Classic Pac-Man Warp Tunnel on row 9!
        if r == 9 and dr == 0:
            if nc < 0:
                nc = COLS - 1
            elif nc >= COLS:
                nc = 0
        if is_pac:
            if is_open_pac(nc, nr):
                res.append((nc, nr))
        else:
            if is_open_ghost(nc, nr, allow_house=allow_house):
                res.append((nc, nr))
    return res

def bfs_dist(start, allow_house=False, is_pac=False):
    dist = {start: 0}
    q = deque([start])
    while q:
        u = q.popleft()
        for v in neighbors(u[0], u[1], allow_house=allow_house, is_pac=is_pac):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist

def bfs_next_step(start, goal, allow_house=False, is_pac=False):
    if start == goal:
        return start
    dist = bfs_dist(goal, allow_house=allow_house, is_pac=is_pac)
    best, best_d = start, 10**9
    for v in neighbors(start[0], start[1], allow_house=allow_house, is_pac=is_pac):
        d = dist.get(v, 10**9)
        if d < best_d:
            best_d, best = d, v
    return best

DT = 0.30
TICKS = 600
DURATION = TICKS * DT  # 180.0s (3 full minutes!)

power_pellets_init = {(1, 3), (26, 3), (1, 15), (26, 15)}
no_pellet_cells = {(14, 15), (13, 12), (14, 12), (0, 9), (27, 9)}

pellets = set()
for r in range(1, ROWS - 1):
    for c in range(1, COLS - 1):
        if (c, r) in wall_cells or (c, r) in ghost_house_wall or (c, r) in power_pellets_init or (c, r) in no_pellet_cells:
            continue
        if 9 <= c <= 18 and 8 <= r <= 12:
            continue
        pellets.add((c, r))

all_open = [(c, r) for r in range(ROWS) for c in range(COLS) if is_open_pac(c, r)]
dist_cache = {cell: bfs_dist(cell, allow_house=False, is_pac=True) for cell in all_open}

def get_dist(a, b):
    return dist_cache.get(a, {}).get(b, 999)

pac = (14, 15)
pac_prev = (15, 15)
remaining_pellets = set(pellets)
remaining_powers = set(power_pellets_init)

ghosts = [
    {"name": "blinky", "color": "#ff2e4c", "pos": (13, 8),  "prev": (14, 8),  "state": "normal", "timer": 0, "scatter": (26, 1),  "home": (13, 10)},
    {"name": "pinky",  "color": "#ffb8ff", "pos": (14, 8),  "prev": (13, 8),  "state": "normal", "timer": 0, "scatter": (1, 1),   "home": (14, 10)},
    {"name": "inky",   "color": "#00e5ff", "pos": (21, 13), "prev": (21, 14), "state": "normal", "timer": 0, "scatter": (26, 19), "home": (12, 10)},
    {"name": "clyde",  "color": "#ffb851", "pos": (6, 13),  "prev": (6, 14),  "state": "normal", "timer": 0, "scatter": (1, 19),  "home": (15, 10)},
]

fright_ticks = 0
combo_count = 0

pac_history = []
# Separate motion samples list (supports smooth half-ticks for eyes & 2-tick smooth glides for frightened ghosts!)
ghost_motion = {g["name"]: [(0.0, g["pos"][0], g["pos"][1])] for g in ghosts}
ghost_state_events = {g["name"]: [] for g in ghosts}
pellet_eat_tick = {}
power_eat_tick = {}
score_popups = []

cherry_spawn = 80
cherry_eaten = None
straw_spawn = 220
straw_eaten = None
orange_spawn = 380
orange_eaten = None
apple_spawn = 510
apple_eaten = None

for tick in range(TICKS + 1):
    pac_history.append((tick, pac[0], pac[1]))
    for g in ghosts:
        ghost_state_events[g["name"]].append((tick, g["state"], fright_ticks))

    if tick == TICKS:
        break

    pac_nbs = neighbors(pac[0], pac[1], is_pac=True)

    def score_pac_move(nc):
        min_h_dist = min((get_dist(nc, g["pos"]) for g in ghosts if g["state"] == "normal"), default=99)
        score = 0.0
        if min_h_dist == 0:
            return -1e9
        if min_h_dist == 1:
            score -= 6000.0
        elif min_h_dist == 2:
            score -= 800.0
        elif min_h_dist == 3:
            score -= 160.0

        fright_ghosts = [g for g in ghosts if g["state"] == "fright"]
        if fright_ghosts and fright_ticks > 4:
            nearest_fg = min(fright_ghosts, key=lambda g: get_dist(nc, g["pos"]))
            score -= get_dist(nc, nearest_fg["pos"]) * 38.0
        else:
            if cherry_spawn <= tick and cherry_eaten is None and tick < cherry_spawn + 55:
                score -= get_dist(nc, (14, 12)) * 22.0
            elif straw_spawn <= tick and straw_eaten is None and tick < straw_spawn + 55:
                score -= get_dist(nc, (14, 12)) * 22.0
            elif orange_spawn <= tick and orange_eaten is None and tick < orange_spawn + 55:
                score -= get_dist(nc, (14, 12)) * 22.0
            elif apple_spawn <= tick and apple_eaten is None and tick < apple_spawn + 55:
                score -= get_dist(nc, (14, 12)) * 22.0
            elif remaining_powers and (
                tick in range(25, 65)
                or tick in range(155, 200)
                or tick in range(305, 355)
                or tick in range(445, 495)
            ):
                nearest_p = min(remaining_powers, key=lambda p: get_dist(nc, p))
                score -= get_dist(nc, nearest_p) * 28.0
            elif remaining_pellets:
                nearest_dot = min(remaining_pellets, key=lambda p: get_dist(nc, p))
                score -= get_dist(nc, nearest_dot) * 18.0
                if nc in remaining_pellets:
                    score += 35.0
            else:
                # Board cleared! Patrol corners & dodge ghosts
                patrol = [(1, 1), (26, 1), (26, 19), (1, 19)][(tick // 40) % 4]
                score -= get_dist(nc, patrol) * 12.0

        if nc == pac_prev and min_h_dist > 2:
            score -= 14.0
        return score

    old_pac = pac
    next_pac = max(pac_nbs, key=score_pac_move)
    pac_prev = pac
    pac = next_pac

    if pac in remaining_pellets:
        remaining_pellets.remove(pac)
        pellet_eat_tick[pac] = tick + 1

    if pac in remaining_powers:
        remaining_powers.remove(pac)
        power_eat_tick[pac] = tick + 1
        fright_ticks = 30
        combo_count = 0
        for g in ghosts:
            if g["state"] == "normal":
                g["state"] = "fright"
                g["prev"] = g["pos"]

    if pac == (14, 12):
        if cherry_spawn <= tick and cherry_eaten is None and tick < cherry_spawn + 55:
            cherry_eaten = tick + 1
            score_popups.append((tick + 1, 14, 12, "100", "#ff5e7e"))
        elif straw_spawn <= tick and straw_eaten is None and tick < straw_spawn + 55:
            straw_eaten = tick + 1
            score_popups.append((tick + 1, 14, 12, "300", "#ff9e5e"))
        elif orange_spawn <= tick and orange_eaten is None and tick < orange_spawn + 55:
            orange_eaten = tick + 1
            score_popups.append((tick + 1, 14, 12, "500", "#ffb851"))
        elif apple_spawn <= tick and apple_eaten is None and tick < apple_spawn + 55:
            apple_eaten = tick + 1
            score_popups.append((tick + 1, 14, 12, "700", "#ff4d6d"))

    for g in ghosts:
        if g["state"] == "fright" and (g["pos"] == pac or g["pos"] == old_pac):
            g["state"] = "eyes"
            combo_count += 1
            pts = 200 * (2 ** (combo_count - 1))
            score_popups.append((tick + 1, pac[0], pac[1], str(pts), "#00e5ff"))

    for g in ghosts:
        if g["state"] == "fright" and (tick % 2 == 1):
            # Smooth half-speed glide: do NOT record a duplicate pause point;
            # the next even-tick arrival will interpolate smoothly over 2 ticks!
            continue

        steps = 2 if g["state"] == "eyes" else 1
        step_positions = []
        for step_idx in range(steps):
            gpos = g["pos"]
            gprev = g["prev"]

            if g["state"] == "house":
                g["timer"] -= 1
                if g["timer"] <= 0:
                    nxt = bfs_next_step(gpos, (13, 8), allow_house=True)
                    g["prev"] = gpos
                    g["pos"] = nxt
                    step_positions.append((tick + 1.0, nxt))
                    if nxt == (13, 8):
                        g["state"] = "normal"
                else:
                    step_positions.append((tick + 1.0, gpos))
                break

            elif g["state"] == "eyes":
                nxt = bfs_next_step(gpos, g["home"], allow_house=True)
                g["prev"] = gpos
                g["pos"] = nxt
                t_arr = tick + (0.5 if step_idx == 0 else 1.0)
                step_positions.append((t_arr, nxt))
                if nxt == g["home"]:
                    g["state"] = "house"
                    g["timer"] = 6
                    break

            elif g["state"] == "fright":
                nbs = neighbors(gpos[0], gpos[1], allow_house=False)
                valid = [v for v in nbs if v != gprev] or nbs
                nxt = max(valid, key=lambda v: get_dist(v, pac) + (0.2 if v == g["scatter"] else 0))
                g["prev"] = gpos
                g["pos"] = nxt
                step_positions.append((tick + 1.0, nxt))
                if nxt == pac or (nxt == old_pac and gpos == pac):
                    g["state"] = "eyes"
                    combo_count += 1
                    pts = 200 * (2 ** (combo_count - 1))
                    score_popups.append((tick + 1, pac[0], pac[1], str(pts), "#00e5ff"))
                    break

            else:
                in_scatter = ((tick // 36) % 4 == 0)
                if in_scatter:
                    target = g["scatter"]
                else:
                    if g["name"] == "blinky":
                        target = pac
                    elif g["name"] == "pinky":
                        dc, dr = pac[0] - pac_prev[0], pac[1] - pac_prev[1]
                        tc = max(1, min(COLS-2, pac[0] + dc*4))
                        tr = max(1, min(ROWS-2, pac[1] + dr*4))
                        target = min(all_open, key=lambda p: abs(p[0]-tc)+abs(p[1]-tr))
                    elif g["name"] == "inky":
                        tx, ty = 27 - pac[0], 20 - pac[1]
                        target = min(all_open, key=lambda p: abs(p[0]-tx)+abs(p[1]-ty))
                    else:
                        target = pac if get_dist(gpos, pac) > 7 else g["scatter"]

                nbs = neighbors(gpos[0], gpos[1], allow_house=False)
                safe_nbs = [v for v in nbs if v != pac and not (v == old_pac and gpos == pac)]
                if not safe_nbs:
                    safe_nbs = [gpos]
                non_rev = [v for v in safe_nbs if v != gprev]
                choices = non_rev if non_rev else safe_nbs
                nxt = min(choices, key=lambda v: get_dist(v, target))
                g["prev"] = gpos
                g["pos"] = nxt
                step_positions.append((tick + 1.0, nxt))

        for t_arr, pos_arr in step_positions:
            ghost_motion[g["name"]].append((t_arr, pos_arr[0], pos_arr[1]))

    if fright_ticks > 0:
        fright_ticks -= 1
        if fright_ticks == 0:
            for g in ghosts:
                if g["state"] == "fright":
                    g["state"] = "normal"

# Ensure every ghost motion list ends cleanly at TICKS
for g in ghosts:
    gm = ghost_motion[g["name"]]
    if gm[-1][0] < TICKS:
        gm.append((float(TICKS), gm[-1][1], gm[-1][2]))

# Helper: sample ghost grid pos at integer tick for strict collision check
def sample_pos_at_tick(motion_list, t):
    # Find latest entry with time <= t
    pos = (motion_list[0][1], motion_list[0][2])
    for mt, mc, mr in motion_list:
        if mt <= t + 1e-6:
            pos = (mc, mr)
        else:
            break
    return pos

# STRICT ASSERTIONS: ZERO hostile collisions AND ZERO mid-tick edge swaps!
hostile_same = 0
hostile_swap = 0
for t in range(TICKS):
    p0 = (pac_history[t][1], pac_history[t][2])
    p1 = (pac_history[t+1][1], pac_history[t+1][2])
    for g in ghosts:
        gm = ghost_motion[g["name"]]
        gs = ghost_state_events[g["name"]]
        g0, st0 = sample_pos_at_tick(gm, t), gs[t][1]
        g1, st1 = sample_pos_at_tick(gm, t + 1), gs[t+1][1]
        if st0 == "normal" and g0 == p0:
            hostile_same += 1
        if st0 == "normal" and st1 == "normal" and g0 == p1 and g1 == p0:
            hostile_swap += 1

assert hostile_same == 0 and hostile_swap == 0, f"Collision detected! same={hostile_same} swap={hostile_swap}"
print(f"VERIFIED: 0 hostile collisions, 0 mid-tick swaps across all {TICKS} ticks ({DURATION}s)!")

# --- Build Compressed SVG ---
def cx(col): return col * CELL + CELL // 2
def cy(row): return row * CELL + CELL // 2

def compress_motion(samples):
    """samples: list of (tick, col, row). Supports row-9 warp tunnel seamlessly!
    Returns (path_d, keyPoints, keyTimes, warp_intervals)."""
    # First expand any warp-tunnel wraps (0,9)<->(27,9) into clean off-edge exit + instant hidden jump + off-edge entry!
    expanded = [samples[0]]
    warp_intervals = []
    for i in range(1, len(samples)):
        t0, c0, r0 = expanded[-1]
        t1, c1, r1 = samples[i]
        if r0 == 9 and r1 == 9 and abs(c1 - c0) > 20:
            # Warp tunnel crossing!
            dt = t1 - t0
            exit_c = -0.6 if c0 == 0 else COLS - 0.4
            enter_c = COLS - 0.4 if c1 == COLS - 1 else -0.6
            t_out = t0 + dt * 0.48
            t_in = t0 + dt * 0.52
            expanded.append((t_out, exit_c, 9))
            expanded.append((t_in, enter_c, 9))
            warp_intervals.append((t_out / TICKS, t_in / TICKS))
        expanded.append((t1, c1, r1))

    kept = [expanded[0]]
    for i in range(1, len(expanded) - 1):
        t0, c0, r0 = kept[-1]
        t1, c1, r1 = expanded[i]
        t2, c2, r2 = expanded[i+1]
        dt1, dt2 = t1 - t0, t2 - t1
        if dt1 <= 0 or dt2 <= 0:
            continue
        # Never drop warp boundary points
        if c1 < 0 or c1 > COLS - 1 or abs(c1 - c0) > 20 or abs(c2 - c1) > 20:
            kept.append(expanded[i])
            continue
        vx1, vy1 = (c1 - c0) / dt1, (r1 - r0) / dt1
        vx2, vy2 = (c2 - c1) / dt2, (r2 - r1) / dt2
        if abs(vx1 - vx2) > 1e-6 or abs(vy1 - vy2) > 1e-6:
            kept.append(expanded[i])
    kept.append(expanded[-1])

    pts = [(round(c * CELL + CELL / 2, 1), round(r * CELL + CELL / 2, 1)) for _, c, r in kept]
    seg_lens = []
    total_len = 0.0
    for i in range(len(pts) - 1):
        d = math.hypot(pts[i+1][0] - pts[i][0], pts[i+1][1] - pts[i][1])
        seg_lens.append(d)
        total_len += d

    def fmt(n):
        return f"{n:.1f}".rstrip("0").rstrip(".") or "0"

    d_parts = [f"M{fmt(pts[0][0])},{fmt(pts[0][1])}"]
    for i in range(1, len(pts)):
        x0, y0 = pts[i-1]
        x1, y1 = pts[i]
        if x1 == x0 and y1 == y0:
            continue
        elif y1 == y0:
            d_parts.append(f"H{fmt(x1)}")
        elif x1 == x0:
            d_parts.append(f"V{fmt(y1)}")
        else:
            raise AssertionError(f"Diagonal jump detected: {(x0,y0)} -> {(x1,y1)}")
    path_str = "".join(d_parts)

    kps = [0.0]
    acc = 0.0
    for d in seg_lens:
        acc += d
        kps.append(acc / total_len if total_len > 0 else 0.0)
    kts = [t / TICKS for t, _, _ in kept]

    kp_str = ";".join(f"{v:.4f}".rstrip("0").rstrip(".") or "0" for v in kps)
    kt_str = ";".join(f"{v:.4f}".rstrip("0").rstrip(".") or "0" for v in kts)
    return path_str, kp_str, kt_str, warp_intervals

def build_warp_opacity_anim(warp_intervals):
    if not warp_intervals:
        return ""
    vals = ["1"]
    kts = ["0"]
    for t0, t1 in warp_intervals:
        vals.extend(["0", "1"])
        kts.extend([f"{t0:.4f}".rstrip("0").rstrip("."), f"{t1:.4f}".rstrip("0").rstrip(".")])
    return (
        f"<animate attributeName='opacity' calcMode='discrete' "
        f"values='{';'.join(vals)}' keyTimes='{';'.join(kts)}' dur='{DURATION:.0f}s' repeatCount='indefinite'/>"
    )

def compress_discrete_anim(vals_by_tick):
    """Compress per-tick discrete values into minimal (values, keyTimes) for calcMode='discrete'."""
    out_v = [vals_by_tick[0]]
    out_t = [0.0]
    for t in range(1, len(vals_by_tick)):
        if vals_by_tick[t] != out_v[-1]:
            out_v.append(vals_by_tick[t])
            out_t.append(t / TICKS)
    v_str = ";".join(out_v)
    t_str = ";".join(f"{v:.4f}".rstrip("0").rstrip(".") or "0" for v in out_t)
    return v_str, t_str

def render_board_svg(bright=False):
    w_outer = ".88" if bright else ".28"
    w_inner = ".45" if bright else ".15"
    b_outer = ".85" if bright else ".26"
    b_inner = ".40" if bright else ".14"
    gh_outer = ".92" if bright else ".34"
    gh_inner = ".48" if bright else ".17"
    gate_op = ".95" if bright else ".55"
    pel_op = ".90" if bright else ".36"
    pow_hi = "1" if bright else ".74"
    pow_lo = ".2" if bright else ".18"
    ghost_op = ".96" if bright else ".62"
    eyes_op_val = "1" if bright else ".85"
    fright_op_val = "1" if bright else ".82"
    pac_op = "1" if bright else ".70"
    fruit_op = "1" if bright else ".74"
    pop_op = "1" if bright else ".86"

    s = []
    if bright:
        # Framed live arcade cabinet SVG for GitHub README preview
        s.append(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H+64}' width='{W}' height='{H+64}'>")
        s.append(f"<rect width='{W}' height='{H+64}' rx='18' fill='#04040a'/>")
        s.append(
            f"<text x='36' y='40' font-family='monospace' font-size='18' font-weight='bold' fill='#ffda1a' letter-spacing='2'>1UP</text>"
            f"<text x='{W//2}' y='40' text-anchor='middle' font-family='monospace' font-size='18' font-weight='bold' fill='#fcfaf2' letter-spacing='3'>PAC-MAN ARCADE • T3 CODE</text>"
            f"<text x='{W-36}' y='40' text-anchor='end' font-family='monospace' font-size='18' font-weight='bold' fill='#00e5ff' letter-spacing='2'>HIGH SCORE 333360</text>"
            f"<g transform='translate(0,56)'>"
        )
    else:
        s.append(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' height='{H}'>")

    # Maze walls
    s.append("<g fill='none' stroke-linejoin='round' stroke-linecap='round'>")
    s.append(
        f"<path d='M8,354V20Q8,8 20,8H1100Q1112,8 1112,20V354M8,406V820Q8,832 20,832H1100Q1112,832 1112,820V406' stroke='#2b55ff' stroke-width='4' stroke-opacity='{w_outer}'/>"
        f"<path d='M16,354V24Q16,16 24,16H1096Q1104,16 1104,24V354M16,406V816Q16,824 24,824H1096Q1104,824 1104,816V406' stroke='#6690ff' stroke-width='1.5' stroke-opacity='{w_inner}'/>"
    )
    outer_r, inner_r = [], []
    for c, r, w, h in wall_blocks:
        x, y, bw, bh = c*CELL+6, r*CELL+6, w*CELL-12, h*CELL-12
        outer_r.append(f"<rect x='{x}' y='{y}' width='{bw}' height='{bh}' rx='10'/>")
        inner_r.append(f"<rect x='{x+5}' y='{y+5}' width='{bw-10}' height='{bh-10}' rx='6'/>")
    s.append(f"<g stroke='#2b55ff' stroke-width='3' stroke-opacity='{b_outer}'>{''.join(outer_r)}</g>")
    s.append(f"<g stroke='#6690ff' stroke-width='1.2' stroke-opacity='{b_inner}'>{''.join(inner_r)}</g>")

    # Ghost House + pink gate
    gx, gy, gw, gh = 10*CELL+6, 9*CELL+6, 8*CELL-12, 3*CELL-12
    s.append(
        f"<rect x='{gx}' y='{gy}' width='{gw}' height='{gh}' rx='10' stroke='#2b55ff' stroke-width='3.2' stroke-opacity='{gh_outer}'/>"
        f"<rect x='{gx+6}' y='{gy+6}' width='{gw-12}' height='{gh-12}' rx='6' stroke='#6690ff' stroke-width='1.2' stroke-opacity='{gh_inner}'/>"
        f"<line x1='{13*CELL}' y1='{gy}' x2='{15*CELL}' y2='{gy}' stroke='#ffb8de' stroke-width='5' stroke-opacity='{gate_op}'/>"
    )
    s.append("</g>")

    # Pellets
    s.append(f"<g fill='#ffb851' fill-opacity='{pel_op}'>")
    static_d = []
    for (c, r) in sorted(pellets):
        px, py = cx(c), cy(r)
        if (c, r) in pellet_eat_tick:
            ft = pellet_eat_tick[(c, r)] / TICKS
            s.append(
                f"<circle cx='{px}' cy='{py}' r='3.3'>"
                f"<animate attributeName='opacity' calcMode='discrete' values='1;0;1' keyTimes='0;{ft:.3f};.995' dur='{DURATION:.0f}s' repeatCount='indefinite'/>"
                f"</circle>"
            )
        else:
            static_d.append(f"M{px-3},{py}a3,3 0 1,0 6,0a3,3 0 1,0 -6,0")
    if static_d:
        s.append(f"<path d='{''.join(static_d)}' opacity='.72'/>")
    s.append("</g>")

    # 4 Flashing Power Pellets
    for c, r in sorted(power_pellets_init):
        px, py = cx(c), cy(r)
        if (c, r) in power_eat_tick:
            ft = power_eat_tick[(c, r)] / TICKS
            s.append(
                f"<g><circle cx='{px}' cy='{py}' r='8.5' fill='#ffda1a'>"
                f"<animate attributeName='fill-opacity' values='{pow_hi};{pow_lo};{pow_hi}' dur='.5s' repeatCount='indefinite'/>"
                f"</circle>"
                f"<animate attributeName='opacity' calcMode='discrete' values='1;0;1' keyTimes='0;{ft:.4f};.992' dur='{DURATION:.0f}s' repeatCount='indefinite'/></g>"
            )
        else:
            s.append(
                f"<circle cx='{px}' cy='{py}' r='8.5' fill='#ffda1a'>"
                f"<animate attributeName='fill-opacity' values='{pow_hi};{pow_lo};{pow_hi}' dur='.5s' repeatCount='indefinite'/>"
                f"</circle>"
            )

    # Bonus Fruits
    fx, fy = cx(14), cy(12)
    if cherry_eaten:
        s0, s1 = cherry_spawn / TICKS, cherry_eaten / TICKS
        s.append(
            f"<g transform='translate({fx},{fy})' opacity='0'>"
            f"<path d='M-5,4Q-2,-8 6,-11M6,5Q7,-5 6,-11' fill='none' stroke='#7cff6b' stroke-width='2' stroke-opacity='{fruit_op}'/>"
            f"<circle cx='-5' cy='5' r='5.5' fill='#ff2e4c' fill-opacity='{fruit_op}'/>"
            f"<circle cx='6' cy='6' r='5.5' fill='#ff2e4c' fill-opacity='{fruit_op}'/>"
            f"<animate attributeName='opacity' calcMode='discrete' values='0;1;0' keyTimes='0;{s0:.4f};{s1:.4f}' dur='{DURATION:.0f}s' repeatCount='indefinite'/></g>"
        )
    if straw_eaten:
        s0, s1 = straw_spawn / TICKS, straw_eaten / TICKS
        s.append(
            f"<g transform='translate({fx},{fy})' opacity='0'>"
            f"<path d='M0,10Q-9,4 -8,-4Q-7,-9 0,-8Q7,-9 8,-4Q9,4 0,10Z' fill='#ff2e4c' fill-opacity='{fruit_op}'/>"
            f"<path d='M-5,-8Q0,-12 5,-8' fill='none' stroke='#7cff6b' stroke-width='2.5' stroke-opacity='{fruit_op}'/>"
            f"<circle cx='-3' cy='-2' r='1' fill='#fff'/><circle cx='3' cy='-1' r='1' fill='#fff'/><circle cx='0' cy='4' r='1' fill='#fff'/>"
            f"<animate attributeName='opacity' calcMode='discrete' values='0;1;0' keyTimes='0;{s0:.4f};{s1:.4f}' dur='{DURATION:.0f}s' repeatCount='indefinite'/></g>"
        )
    if orange_eaten:
        s0, s1 = orange_spawn / TICKS, orange_eaten / TICKS
        s.append(
            f"<g transform='translate({fx},{fy})' opacity='0'>"
            f"<circle cx='0' cy='2' r='8.5' fill='#ff9f1c' fill-opacity='{fruit_op}'/>"
            f"<path d='M0,-6Q4,-12 7,-9' fill='none' stroke='#7cff6b' stroke-width='2.2' stroke-opacity='{fruit_op}'/>"
            f"<animate attributeName='opacity' calcMode='discrete' values='0;1;0' keyTimes='0;{s0:.4f};{s1:.4f}' dur='{DURATION:.0f}s' repeatCount='indefinite'/></g>"
        )
    if apple_eaten:
        s0, s1 = apple_spawn / TICKS, apple_eaten / TICKS
        s.append(
            f"<g transform='translate({fx},{fy})' opacity='0'>"
            f"<path d='M0,10Q-9,9 -9,0Q-9,-8 -3,-7Q0,-5 3,-7Q9,-8 9,0Q9,9 0,10Z' fill='#ff2e4c' fill-opacity='{fruit_op}'/>"
            f"<path d='M0,-6Q2,-12 6,-11' fill='none' stroke='#7cff6b' stroke-width='2.2' stroke-opacity='{fruit_op}'/>"
            f"<animate attributeName='opacity' calcMode='discrete' values='0;1;0' keyTimes='0;{s0:.4f};{s1:.4f}' dur='{DURATION:.0f}s' repeatCount='indefinite'/></g>"
        )

    # Score popups
    for t_pop, col, row, txt, clr in score_popups:
        px, py = cx(col), cy(row)
        f0 = t_pop / TICKS
        f1 = min(0.99, (t_pop + 5) / TICKS)
        s.append(
            f"<text x='{px}' y='{py+5}' text-anchor='middle' font-family='monospace' font-size='15' font-weight='bold' fill='{clr}' opacity='0'>{txt}"
            f"<animate attributeName='opacity' calcMode='discrete' values='0;{pop_op};0' keyTimes='0;{f0:.4f};{f1:.4f}' dur='{DURATION:.0f}s' repeatCount='indefinite'/></text>"
        )

    # Entities wrapper
    s.append(f"<g><animate attributeName='opacity' values='1;1;0;1' keyTimes='0;.985;.994;1' dur='{DURATION:.0f}s' repeatCount='indefinite'/>")

    skirt1 = "M-13,13V-2A13,13 0 0,1 13,-2V13L9,9L4.5,13L0,9L-4.5,13L-9,9Z"
    skirt2 = "M-13,13V-2A13,13 0 0,1 13,-2V13L10,10L6.5,13L2.5,9L-2.5,13L-6.5,9L-10,13Z"

    for g in ghosts:
        p_str, kp_str, kt_str, g_warps = compress_motion(ghost_motion[g["name"]])
        gs = ghost_state_events[g["name"]]

        body_colors, body_op, fright_op, eyes_op = [], [], [], []
        for t, st, ft in gs:
            if st == "eyes":
                body_colors.append(g["color"]); body_op.append("0"); fright_op.append("0"); eyes_op.append(eyes_op_val)
            elif st == "fright":
                body_colors.append("#e8ecff" if (ft <= 8 and t % 2 == 0) else "#2138ff")
                body_op.append(ghost_op); fright_op.append(fright_op_val); eyes_op.append("0")
            else:
                body_colors.append(g["color"]); body_op.append(ghost_op); fright_op.append("0"); eyes_op.append(eyes_op_val)

        bc_v, bc_t = compress_discrete_anim(body_colors)
        bo_v, bo_t = compress_discrete_anim(body_op)
        fo_v, fo_t = compress_discrete_anim(fright_op)
        eo_v, eo_t = compress_discrete_anim(eyes_op)

        s.append(
            f"<g>{build_warp_opacity_anim(g_warps)}"
            f"<path d='{skirt1}' fill='{g['color']}' fill-opacity='{ghost_op}'>"
            f"<animate attributeName='d' values='{skirt1};{skirt2};{skirt1}' dur='.3s' repeatCount='indefinite'/>"
            f"<animate attributeName='fill' calcMode='discrete' values='{bc_v}' keyTimes='{bc_t}' dur='{DURATION:.0f}s' repeatCount='indefinite'/>"
            f"<animate attributeName='fill-opacity' calcMode='discrete' values='{bo_v}' keyTimes='{bo_t}' dur='{DURATION:.0f}s' repeatCount='indefinite'/>"
            f"</path>"
            f"<g opacity='{eyes_op_val}'>"
            f"<animate attributeName='opacity' calcMode='discrete' values='{eo_v}' keyTimes='{eo_t}' dur='{DURATION:.0f}s' repeatCount='indefinite'/>"
            f"<ellipse cx='-4.5' cy='-3' rx='3.2' ry='4.2' fill='#fff8e8'/>"
            f"<ellipse cx='4.5' cy='-3' rx='3.2' ry='4.2' fill='#fff8e8'/>"
            f"<circle cx='-3.5' cy='-3' r='1.7' fill='#1028ff'/>"
            f"<circle cx='5.5' cy='-3' r='1.7' fill='#1028ff'/>"
            f"</g>"
            f"<g opacity='0'>"
            f"<animate attributeName='opacity' calcMode='discrete' values='{fo_v}' keyTimes='{fo_t}' dur='{DURATION:.0f}s' repeatCount='indefinite'/>"
            f"<circle cx='-4.5' cy='-3' r='2' fill='#ffd6c2'/>"
            f"<circle cx='4.5' cy='-3' r='2' fill='#ffd6c2'/>"
            f"<path d='M-8,5L-5,2.5L-2,5L1,2.5L4,5L7,2.5' fill='none' stroke='#ffd6c2' stroke-width='1.8' stroke-linecap='round'/>"
            f"</g>"
            f"<animateMotion dur='{DURATION:.0f}s' repeatCount='indefinite' calcMode='linear' path='{p_str}' keyPoints='{kp_str}' keyTimes='{kt_str}'/>"
            f"</g>"
        )

    pac_p, pac_kp, pac_kt, pac_warps = compress_motion(pac_history)
    m_open = "M0,0L12,-8.5A14.5,14.5 0 1,0 12,8.5Z"
    m_mid  = "M0,0L14,-3.5A14.5,14.5 0 1,0 14,3.5Z"
    m_shut = "M0,0L14.5,-.4A14.5,14.5 0 1,0 14.5,.4Z"
    s.append(
        f"<g>{build_warp_opacity_anim(pac_warps)}<path d='{m_open}' fill='#ffda1a' fill-opacity='{pac_op}'>"
        f"<animate attributeName='d' values='{m_open};{m_mid};{m_shut};{m_mid};{m_open}' dur='.24s' repeatCount='indefinite'/>"
        f"</path>"
        f"<animateMotion dur='{DURATION:.0f}s' repeatCount='indefinite' rotate='auto' calcMode='linear' path='{pac_p}' keyPoints='{pac_kp}' keyTimes='{pac_kt}'/>"
        f"</g>"
    )

    s.append("</g>")
    if bright:
        s.append("</g>")
    s.append("</svg>")
    return "".join(s)

board_svg = render_board_svg(bright=False)
banner_svg = render_board_svg(bright=True)
board_uri = urllib.parse.quote(board_svg, safe=":/,;=()'-")

# Mini Pac-Man cursor SVG for active/hovered sidebar menu item!
pac_cursor_svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' width='14' height='14'><path d='M8,8L14,3.5A7,7 0 1,0 14,12.5Z' fill='#ffda1a'/></svg>"
pac_cursor_uri = urllib.parse.quote(pac_cursor_svg, safe=":/,;=()'-")


def _encode_inline_svg(svg: str) -> str:
    import re
    compact = re.sub(r"<!--.*?-->", "", svg, flags=re.S)
    compact = re.sub(r"\s+", " ", compact).replace("> <", "><").strip()
    return urllib.parse.quote(compact, safe=":/,;=!$&()*+-._~'")


def _minify_css(raw_css: str) -> str:
    import re
    out = re.sub(r"/\*.*?\*/", "", raw_css, flags=re.S)
    out = re.sub(r"\s+", " ", out)
    # Preserve descendant spaces before pseudo-classes (:not) and pseudo-elements (::-webkit-scrollbar)
    out = re.sub(r"\s*([{};,>+~])\s*", r"\1", out)
    out = re.sub(r":\s+", ":", out)
    out = re.sub(r"\b0\.(\d+)", r".\1", out)
    out = out.replace(" !important", "!important")
    return out.replace(";}", "}").strip()


# Classic arcade footer HUD (3 Pac-Man lives + READY! + strawberry & cherries)
footer_hud_svg = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 28" width="260" height="28">
  <rect x=".5" y=".5" width="259" height="27" rx="6" fill="#070a18" stroke="#2444e8" stroke-opacity=".55" stroke-width="1"/>
  <g transform="translate(17,14)"><path d="M0,0L5.4,-3.4A6.4,6.4 0 1,0 5.4,3.4Z" fill="#ffda1a"/></g>
  <g transform="translate(34,14)"><path d="M0,0L5.4,-3.4A6.4,6.4 0 1,0 5.4,3.4Z" fill="#ffda1a"/></g>
  <g transform="translate(51,14)"><path d="M0,0L5.4,-3.4A6.4,6.4 0 1,0 5.4,3.4Z" fill="#ffda1a" fill-opacity=".85"/></g>
  <circle cx="69" cy="14" r="1.6" fill="#f5c276" fill-opacity=".55"/><circle cx="79" cy="14" r="1.6" fill="#f5c276" fill-opacity=".55"/>
  <text x="130" y="18" text-anchor="middle" font-family="ui-monospace,Menlo,monospace" font-weight="800" font-size="11" letter-spacing="2.2" fill="#ffda1a">READY!</text>
  <circle cx="181" cy="14" r="1.6" fill="#f5c276" fill-opacity=".55"/><circle cx="191" cy="14" r="1.6" fill="#f5c276" fill-opacity=".55"/>
  <g transform="translate(210,15)"><path d="M0,6.5Q-5,2.8-4.5,-2Q-4,-5 0,-4.5Q4,-5 4.5,-2Q5,2.8 0,6.5Z" fill="#ff2e4c"/><path d="M-3,-4.5Q0,-7.5 3,-4.5" fill="none" stroke="#68cc78" stroke-width="1.6" stroke-linecap="round"/><circle cx="-1.8" cy="-.8" r=".7" fill="#ffe6c0"/><circle cx="1.8" cy="-.4" r=".7" fill="#ffe6c0"/><circle cx="0" cy="2.2" r=".7" fill="#ffe6c0"/></g>
  <g transform="translate(232,15)"><path d="M-4,-1Q-1,-8.5 6.5,-9.5M4.5,0Q5.5,-6.5 6.5,-9.5" fill="none" stroke="#68cc78" stroke-width="1.6" stroke-linecap="round"/><circle cx="-4.2" cy="2.8" r="4.3" fill="#ff2e4c"/><circle cx="4.2" cy="3.8" r="4.3" fill="#d9203d"/></g>
</svg>
"""

# Peeking Blinky ghost (normal idle state) + Frightened blue ghost (Power Pellet mode on composer focus)
ghost_idle_svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 22 20' width='22' height='20'><path d='M2,19L2,9A9,9 0 0,1 20,9L20,19L17,16.5L14,19L11,16.5L8,19L5,16.5Z' fill='#ff2e4c'/><circle cx='7.5' cy='8.5' r='2.5' fill='#fff8ee'/><circle cx='14.5' cy='8.5' r='2.5' fill='#fff8ee'/><circle cx='6.8' cy='8.8' r='1.2' fill='#1c347a'/><circle cx='13.8' cy='8.8' r='1.2' fill='#1c347a'/></svg>"
ghost_scared_svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 22 20' width='22' height='20'><path d='M2,19L2,9A9,9 0 0,1 20,9L20,19L17,16.5L14,19L11,16.5L8,19L5,16.5Z' fill='#2f5bff'/><circle cx='7.8' cy='8.5' r='1.5' fill='#f5d9c6'/><circle cx='14.2' cy='8.5' r='1.5' fill='#f5d9c6'/><path d='M5,13.5L7.5,11.8L10,13.5L12.5,11.8L15,13.5L17,12' fill='none' stroke='#f5d9c6' stroke-width='1.5' stroke-linecap='round'/></svg>"

footer_hud_uri = _encode_inline_svg(footer_hud_svg)
ghost_idle_uri = _encode_inline_svg(ghost_idle_svg)
ghost_scared_uri = _encode_inline_svg(ghost_scared_svg)


raw_css = f"""@keyframes pacman-crt-glow {{
  0%, 100% {{
    box-shadow:
      inset 0 0 0 1px rgba(92, 136, 255, 0.36),
      0 6px 24px rgba(0, 0, 0, 0.55),
      0 0 16px rgba(41, 82, 255, 0.28);
  }}
  50% {{
    box-shadow:
      inset 0 0 0 1px rgba(255, 218, 26, 0.34),
      0 6px 26px rgba(0, 0, 0, 0.58),
      0 0 20px rgba(47, 91, 255, 0.36);
  }}
}}

@keyframes pacman-ghost-bob {{
  0%, 100% {{ transform: translateY(0); }}
  50% {{ transform: translateY(-2.5px); }}
}}

@keyframes pacman-ghost-scared {{
  0%, 100% {{ transform: translateY(-3px) scale(1.04); filter: drop-shadow(0 0 6px rgba(47, 91, 255, 0.70)); }}
  50% {{ transform: translateY(-1px) scale(0.98); filter: drop-shadow(0 0 8px rgba(255, 218, 26, 0.55)); }}
}}

@keyframes pacman-score-pop {{
  0% {{ opacity: 0; transform: translateY(4px) scale(0.85); }}
  25% {{ opacity: 1; transform: translateY(-4px) scale(1.04); }}
  100% {{ opacity: 0; transform: translateY(-14px) scale(1); }}
}}

@keyframes pacman-pellet-march {{
  from {{ background-position: 0 50%; }}
  to {{ background-position: -24px 50%; }}
}}

/* Balanced 180s Pac-Man Arcade Gameplay Backdrop + Subtle CRT Veil */
.dark [data-workspace-area="conversation"] {{
  background-color: #05060d !important;
  background-image:
    linear-gradient(
      180deg,
      rgba(5, 6, 13, 0.24) 0%,
      rgba(5, 6, 13, 0.14) 48%,
      rgba(5, 6, 13, 0.24) 100%
    ),
    repeating-linear-gradient(
      0deg,
      rgba(255, 236, 185, 0.013) 0px,
      rgba(255, 236, 185, 0.013) 1px,
      transparent 1px,
      transparent 3px
    ),
    radial-gradient(
      ellipse 86% 68% at 50% 45%,
      transparent 42%,
      rgba(4, 5, 11, 0.30) 100%
    ),
    url("data:image/svg+xml,{board_uri}") !important;
  background-repeat: no-repeat, repeat, no-repeat, no-repeat !important;
  background-position: 0 0, 0 0, center center, center center !important;
  background-size: 100% 100%, auto, 100% 100%, contain !important;
  animation: none !important;
}}

/* Refined Electric-Blue Pac-Man CRT Sidebar */
.dark [data-slot="sidebar-inner"] {{
  background-color: #05060d !important;
  background-image:
    repeating-linear-gradient(
      0deg,
      rgba(255, 232, 168, 0.014) 0px,
      rgba(255, 232, 168, 0.014) 1px,
      transparent 1px,
      transparent 3px
    ),
    linear-gradient(
      180deg,
      rgba(44, 82, 212, 0.12) 0%,
      rgba(5, 6, 13, 0) 18%,
      rgba(5, 6, 13, 0) 82%,
      rgba(44, 82, 212, 0.10) 100%
    ) !important;
  background-repeat: repeat, no-repeat !important;
  background-position: 0 0, 0 0 !important;
  background-size: auto, 100% 100% !important;
  border-right: 1.5px solid rgba(56, 100, 232, 0.56) !important;
  box-shadow:
    inset -1px 0 0 rgba(102, 144, 255, 0.16),
    inset 0 1px 0 rgba(255, 218, 26, 0.12),
    2px 0 16px rgba(20, 42, 140, 0.24) !important;
}}

/* Pac-Man Menu Thread Rows */
.dark [data-thread-item] {{
  position: relative !important;
  border: 1px solid rgba(56, 98, 224, 0.22) !important;
  background: rgba(9, 12, 26, 0.84) !important;
  border-radius: 10px !important;
  margin-bottom: 4px !important;
  padding-left: 22px !important;
  transition: background-color 140ms ease, border-color 140ms ease, box-shadow 140ms ease !important;
}}

.dark [data-thread-item]::before {{
  content: "" !important;
  position: absolute !important;
  left: 7px !important;
  top: 50% !important;
  width: 5.5px !important;
  height: 5.5px !important;
  transform: translateY(-50%) !important;
  border-radius: 999px !important;
  background: rgba(245, 194, 118, 0.48) !important;
  transition: all 140ms ease !important;
}}

.dark [data-thread-item]:hover {{
  background: linear-gradient(90deg, rgba(44, 78, 196, 0.26) 0%, rgba(12, 16, 36, 0.90) 100%) !important;
  border-color: rgba(82, 124, 240, 0.54) !important;
  box-shadow:
    inset 0 0 0 1px rgba(120, 160, 255, 0.12),
    0 2px 10px rgba(0, 0, 0, 0.35) !important;
}}

.dark [data-thread-item]:hover::before {{
  width: 12px !important;
  height: 12px !important;
  left: 5px !important;
  border-radius: 0 !important;
  background: url("data:image/svg+xml,{pac_cursor_uri}") center / contain no-repeat !important;
}}

.dark [data-thread-item][data-active="true"],
.dark [data-thread-item][aria-current="page"],
.dark [data-thread-item][data-selected="true"] {{
  background: linear-gradient(90deg, rgba(48, 86, 212, 0.38) 0%, rgba(15, 22, 52, 0.92) 100%) !important;
  border-color: rgba(86, 130, 248, 0.72) !important;
  box-shadow:
    inset 0 0 0 1px rgba(255, 218, 26, 0.24),
    0 3px 12px rgba(32, 64, 180, 0.24) !important;
}}

.dark [data-thread-item][data-active="true"]::before,
.dark [data-thread-item][aria-current="page"]::before,
.dark [data-thread-item][data-selected="true"]::before {{
  width: 13px !important;
  height: 13px !important;
  left: 5px !important;
  border-radius: 0 !important;
  background: url("data:image/svg+xml,{pac_cursor_uri}") center / contain no-repeat !important;
  filter: drop-shadow(0 0 4px rgba(255, 218, 26, 0.65)) !important;
}}

.dark [data-slot="project-monogram"] {{
  border: 1px solid rgba(76, 118, 236, 0.50) !important;
  box-shadow: 0 0 8px rgba(41, 82, 220, 0.22), inset 0 1px 0 rgba(255, 218, 26, 0.22) !important;
}}

/* Working / Loading Pac-Man Pellet-Chomp Progress Bar */
.dark [data-sidebar-row="shelf:working"],
.dark [data-timeline-loading] {{
  position: relative !important;
}}

.dark [data-sidebar-row="shelf:working"]::after,
.dark [data-timeline-loading]::after {{
  content: "" !important;
  position: absolute !important;
  left: 12px !important;
  right: 12px !important;
  bottom: 2px !important;
  height: 3px !important;
  border-radius: 999px !important;
  background-image: radial-gradient(circle, rgba(255, 218, 26, 0.78) 1.4px, transparent 1.6px) !important;
  background-size: 12px 3px !important;
  animation: pacman-pellet-march 0.9s linear infinite !important;
  pointer-events: none !important;
}}

/* Interactive Arcade Footer HUD + Hover +200 Score Popup */
.dark [data-slot="sidebar-footer"] {{
  position: relative !important;
  border-top: 1px solid rgba(56, 100, 232, 0.32) !important;
  background: linear-gradient(180deg, rgba(10, 14, 34, 0.86) 0%, rgba(5, 6, 13, 0.96) 100%) !important;
}}

.dark [data-slot="sidebar-footer"]::before {{
  content: "" !important;
  display: block !important;
  width: 100% !important;
  height: 28px !important;
  margin: 2px 0 6px 0 !important;
  background: url("data:image/svg+xml,{footer_hud_uri}") center / contain no-repeat !important;
  transition: transform 160ms ease !important;
  pointer-events: none !important;
}}

.dark [data-slot="sidebar-footer"]:hover::before {{
  transform: scale(1.015) !important;
}}

.dark [data-slot="sidebar-footer"]::after {{
  content: "+200" !important;
  position: absolute !important;
  right: 18px !important;
  top: 2px !important;
  font: 800 10px/1 ui-monospace, Menlo, monospace !important;
  letter-spacing: 0.08em !important;
  color: #00e5ff !important;
  text-shadow: 0 1px 6px rgba(0, 0, 0, 0.85) !important;
  opacity: 0 !important;
  pointer-events: none !important;
}}

.dark [data-slot="sidebar-footer"]:hover::after {{
  animation: pacman-score-pop 0.85s ease-out forwards !important;
}}

/* Chat Header */
.dark [data-chat-header] {{
  background: rgba(8, 10, 20, 0.92) !important;
  backdrop-filter: blur(12px) !important;
  -webkit-backdrop-filter: blur(12px) !important;
  border-bottom: 1px solid rgba(58, 100, 226, 0.46) !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 218, 26, 0.10),
    0 2px 12px rgba(0, 0, 0, 0.36) !important;
}}

/* Refined Maze-Framed Composer Card + Reactive Power-Pellet Peeking Ghost */
.dark [data-slot="composer-host"] {{
  position: relative !important;
  background: rgba(9, 12, 24, 0.94) !important;
  backdrop-filter: blur(14px) !important;
  -webkit-backdrop-filter: blur(14px) !important;
  border: 1px solid rgba(64, 108, 232, 0.50) !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.05),
    0 8px 24px rgba(0, 0, 0, 0.46),
    0 0 12px rgba(36, 72, 212, 0.16) !important;
  transition: border-color 160ms ease, box-shadow 160ms ease !important;
}}

.dark [data-slot="composer-host"]::before {{
  content: "" !important;
  position: absolute !important;
  top: -17px !important;
  right: 18px !important;
  width: 20px !important;
  height: 18px !important;
  background: url("data:image/svg+xml,{ghost_idle_uri}") center / contain no-repeat !important;
  opacity: 0.86 !important;
  animation: pacman-ghost-bob 2.8s ease-in-out infinite !important;
  transition: transform 180ms ease, opacity 180ms ease !important;
  pointer-events: none !important;
}}

.dark [data-slot="composer-host"]:hover::before {{
  transform: translateY(3px) !important;
  opacity: 0.96 !important;
}}

.dark [data-slot="composer-host"]:focus-within {{
  border-color: rgba(255, 218, 26, 0.58) !important;
  animation: pacman-crt-glow 4.2s ease-in-out infinite !important;
}}

.dark [data-slot="composer-host"]:focus-within::before {{
  background: url("data:image/svg+xml,{ghost_scared_uri}") center / contain no-repeat !important;
  opacity: 1 !important;
  animation: pacman-ghost-scared 1.6s ease-in-out infinite !important;
}}

/* User Message Bubble */
.dark [data-user-message-bubble] {{
  background: rgba(15, 23, 52, 0.92) !important;
  backdrop-filter: blur(14px) !important;
  -webkit-backdrop-filter: blur(14px) !important;
  border: 1px solid rgba(74, 118, 234, 0.48) !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.07),
    0 6px 20px rgba(0, 0, 0, 0.40) !important;
  color: #f6f4ec !important;
}}

/* Frosted-Glass Assistant Message Cards */
.dark [data-message-role="assistant"] {{
  background: transparent !important;
  box-shadow: none !important;
}}

.dark [data-message-role="assistant"] .chat-markdown {{
  background: rgba(9, 11, 21, 0.91) !important;
  backdrop-filter: blur(15px) !important;
  -webkit-backdrop-filter: blur(15px) !important;
  border: 1px solid rgba(72, 112, 224, 0.26) !important;
  border-radius: 14px !important;
  padding: 15px 19px !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.04),
    0 8px 26px rgba(0, 0, 0, 0.50) !important;
  color: #f3f1e9 !important;
  line-height: 1.65 !important;
}}

.dark [data-timeline-row-kind="work"] {{
  background: rgba(10, 12, 22, 0.87) !important;
  backdrop-filter: blur(12px) !important;
  -webkit-backdrop-filter: blur(12px) !important;
  border: 1px solid rgba(68, 106, 214, 0.22) !important;
  border-radius: 10px !important;
  padding: 4px 10px !important;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.36) !important;
}}

.dark .chat-markdown h1,
.dark .chat-markdown h2,
.dark .chat-markdown h3 {{
  color: #faeec4 !important;
  text-shadow: none !important;
}}

.dark .chat-markdown strong {{
  color: #faf7ee !important;
}}

.dark .chat-markdown a {{
  color: #79d8f0 !important;
  text-decoration-color: rgba(121, 216, 240, 0.4) !important;
}}

.dark .chat-markdown a:hover {{
  color: #f5ce47 !important;
  text-decoration-color: rgba(245, 206, 71, 0.72) !important;
}}

.dark .chat-markdown :not(pre) > code {{
  background: rgba(24, 34, 62, 0.86) !important;
  color: #f3cf78 !important;
  border: 1px solid rgba(98, 132, 204, 0.30) !important;
  border-radius: 5px !important;
  padding: 1px 5px !important;
}}

.dark .chat-markdown-codeblock {{
  background: rgba(8, 10, 18, 0.96) !important;
  border: 1px solid rgba(88, 120, 192, 0.32) !important;
  border-radius: 10px !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.04),
    0 4px 14px rgba(0, 0, 0, 0.38) !important;
}}

/* Popups, dialogs, menus, details cards, terminal drawer */
.dark [data-slot="dialog-popup"],
.dark [data-slot="popover-popup"],
.dark [data-slot="menu-popup"],
.dark [data-slot="tooltip-popup"],
.dark [data-thread-details-card] {{
  background: rgba(13, 15, 27, 0.96) !important;
  backdrop-filter: blur(14px) !important;
  -webkit-backdrop-filter: blur(14px) !important;
  border: 1px solid rgba(96, 128, 198, 0.34) !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.05),
    0 10px 30px rgba(0, 0, 0, 0.62) !important;
}}

.dark [data-thread-terminal-drawer] {{
  border-top: 1px solid rgba(88, 122, 196, 0.34) !important;
  box-shadow: 0 -4px 18px rgba(0, 0, 0, 0.42) !important;
}}

/* Interactive controls */
.dark [data-slot="input"],
.dark [data-slot="select-trigger"] {{
  border-color: rgba(92, 124, 196, 0.38) !important;
}}

.dark [data-slot="input"]:focus,
.dark [data-slot="select-trigger"]:focus-visible,
.dark [data-slot="button"]:focus-visible,
.dark [data-slot="switch"]:focus-visible {{
  outline-color: #f2cb3d !important;
  box-shadow: 0 0 0 2px rgba(242, 203, 61, 0.24) !important;
}}

.dark [data-slot="button"]:hover {{
  box-shadow: 0 0 8px rgba(92, 124, 196, 0.18) !important;
}}

/* Calm arcade scrollbars */
.dark ::-webkit-scrollbar {{
  width: 8px;
  height: 8px;
}}

.dark ::-webkit-scrollbar-thumb {{
  background: rgba(88, 118, 188, 0.40) !important;
  border-radius: 999px;
}}

.dark ::-webkit-scrollbar-thumb:hover {{
  background: rgba(242, 203, 61, 0.70) !important;
}}

.dark [data-slot="scroll-area-thumb"] {{
  background: rgba(88, 118, 188, 0.42) !important;
}}

.dark [data-slot="scroll-area-thumb"]:hover {{
  background: rgba(242, 203, 61, 0.72) !important;
}}

.dark svg.lucide {{
  stroke-width: 1.8;
}}

@media (prefers-reduced-motion: reduce) {{
  .dark [data-workspace-area="conversation"] {{
    background-image:
      repeating-linear-gradient(
        0deg,
        rgba(255, 236, 185, 0.011) 0px,
        rgba(255, 236, 185, 0.011) 1px,
        transparent 1px,
        transparent 3px
      ),
      radial-gradient(
        ellipse 80% 55% at 50% 0%,
        rgba(77, 116, 201, 0.14) 0%,
        rgba(242, 203, 61, 0.03) 45%,
        transparent 78%
      ) !important;
    background-repeat: repeat, no-repeat !important;
    background-size: auto, 100% 100% !important;
  }}

  .dark [data-slot="composer-host"]:focus-within,
  .dark [data-slot="composer-host"]::before,
  .dark [data-slot="sidebar-footer"]:hover::after,
  .dark [data-timeline-loading]::after,
  .dark [data-sidebar-row="shelf:working"]::after {{
    animation: none !important;
  }}
}}
"""

css = _minify_css(raw_css)

print(f"Board SVG: {len(board_svg)} raw -> {len(board_uri)} encoded")
print(f"Total CSS length: {len(css)} chars (limit: 100000)")
print(f"Pellets eaten: {len(pellet_eat_tick)}/{len(pellets)}, Power pellets: {len(power_eat_tick)}/4, Popups: {len(score_popups)}")
assert len(css) < 100000, f"CSS too large: {len(css)}"

from pathlib import Path

p = Path(__file__).resolve().parent.parent / "pacman.json"
banner_p = Path(__file__).resolve().parent.parent / "assets" / "pacman-live.svg"
banner_p.parent.mkdir(parents=True, exist_ok=True)
banner_p.write_text(banner_svg)
data = json.load(open(p))
data["canvas"] = "#04040a"
data["accent"] = "#2f5bff"
# Bold authentic Pac-Man CRT palette: deep obsidian black + electric arcade blue + warm phosphor text
data["colors"].update({
    "accent": "#2f5bff",
    "accentForeground": "#f8fbff",
    "accentSurface": "#101b52",
    "accentSurfaceForeground": "#c8daff",
    "border": "#2444e8",
    "canvas": "#04040a",
    "chrome": "#060711",
    "codeBackground": "#050612",
    "codeForeground": "#f6f4ec",
    "error": "#ff2e4c",
    "errorForeground": "#fff5f7",
    "errorSurface": "#2e0812",
    "focus": "#ffda1a",
    "iconMuted": "#98a8e0",
    "input": "#080a1c",
    "messageAction": "#11183d",
    "messageActionForeground": "#d8e2ff",
    "messageActionHover": "#1c2969",
    "messageForeground": "#ffffff",
    "messageSurface": "#0a102e",
    "muted": "#0a0c1f",
    "mutedForeground": "#bcc2d8",
    "placeholder": "#969ebc",
    "searchMatchActiveBackground": "#ffda1a",
    "searchMatchActiveForeground": "#05050a",
    "searchMatchBackground": "#3d3105",
    "searchMatchForeground": "#ffe75e",
    "secondary": "#0e1330",
    "secondaryForeground": "#f5f2e6",
    "secondaryLabel": "#d4d8ea",
    "sidebar": "#05050e",
    "sidebarBorder": "#2444e8",
    "sidebarControlSurface": "#0c112e",
    "sidebarForeground": "#faf8f0",
    "sidebarMutedForeground": "#b6bdd8",
    "sidebarRowActive": "#142057",
    "sidebarRowHover": "#0e153b",
    "sidebarRowSelected": "#19286e",
    "surface": "#070917",
    "surfaceOverlay": "#0b0e24",
    "surfaceRaised": "#0d1129",
    "terminalBackground": "#030308",
    "terminalCursor": "#ffda1a",
    "terminalForeground": "#faf8f0",
    "terminalScrollbar": "#2444e8",
    "terminalScrollbarHover": "#4570ff",
    "terminalSelection": "#1f39b8",
    "text": "#fcfaf2",
    "textMuted": "#c8cde0",
    "toolbar": "#060711",
    "toolbarBorder": "#2444e8",
    "toolbarControl": "#0c1233",
    "toolbarControlForeground": "#f2f5ff",
    "toolbarControlHover": "#182561",
    "toolbarForeground": "#fcfaf2",
    "update": "#00e5ff",
    "updateForeground": "#031018",
    "updateSurface": "#062533",
    "warning": "#ffda1a",
    "warningForeground": "#07070f",
    "warningSurface": "#2b2205",
})
data["css"] = css
json.dump(data, open(p, "w"), indent=2)
print("Successfully wrote upgraded 180s high-contrast pacman.json!")
