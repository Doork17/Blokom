# БЛОКОЛОМ — арканоид для Pydroid 3 (нужен pygame: меню → Pip → pygame)
# 25 карт + свой редактор карт; серые блоки неразрушаемые; бонусы: сердце (+1 жизнь), +3 мячика.
# Управление: перед запуском (и после потери жизни) палец только целит мячик, платформа стоит. В игре: внизу палец двигает платформу, выше — ведёт мячики.
import array
import json
import math
import os
import random
import pygame
pygame.init(); screen = pygame.display.set_mode((0, 0)); W, H = screen.get_size()
clock = pygame.time.Clock(); font = pygame.font.Font(None, max(36, W // 15))
small = pygame.font.Font(None, max(30, W // 20)); big = pygame.font.Font(None, max(60, W // 9))
tiny = pygame.font.Font(None, max(22, W // 32))
E, B, G = 0, 1, 2  # пусто, разрушаемый блок, серый (неразрушаемый)
COLS = 30  # блоков в ряду (больше число = мельче блоки)
CELL = W // COLS; GX = (W - COLS * CELL) // 2; GY = H // 10; ROWS = int(H * 0.5) // CELL
FIELD_W, FIELD_H = COLS * CELL, ROWS * CELL; PW, PH = W // 5, max(10, H // 90); PY = H - H // 8
R = max(5, int(CELL * 0.42))  # радиус мячика (чуть меньше клетки, чтобы пролезать в проходы)
GRAY = (140, 140, 140)
BLOCK_COLORS = [(40, 100, 200), (200, 70, 70), (60, 170, 90), (160, 90, 200), (230, 150, 40), (40, 170, 180)]
DIFFS = [("Лёгкая", 3, 0.85), ("Нормальная", 2, 1.0), ("Хардкор", 1, 1.2)]
def m_classic(c, r, C, N): return B
def m_chess(c, r, C, N): return B if (c + r) % 2 == 0 else E
def m_stripes(c, r, C, N): return G if c % 6 == 3 else B
def m_beams(c, r, C, N):
    if r % 6 == 3: return E if c % 9 in (3, 4) else G
    return B
def m_pyramid(c, r, C, N): return B if abs(c - (C - 1) / 2) <= (r + 1) * (C / 2) / N else E
def m_funnel(c, r, C, N): return B if abs(c - (C - 1) / 2) <= (N - r) * (C / 2) / N else E
def _xy(c, r, C, N): return (c - (C - 1) / 2) / (C / 2), (r - (N - 1) / 2) / (N / 2)
def m_diamond(c, r, C, N):
    x, y = _xy(c, r, C, N)
    return B if abs(x) + abs(y) <= 0.95 else E
def m_circle(c, r, C, N):
    x, y = _xy(c, r, C, N)
    return B if x * x + y * y <= 0.9 else E
def m_ring(c, r, C, N):
    x, y = _xy(c, r, C, N); d = x * x + y * y
    if d < 0.1: return G
    return B if 0.35 <= d <= 0.9 else E
def m_heart(c, r, C, N):
    x, y = _xy(c, r, C, N); x, y = x * 1.25, -y * 1.25 + 0.15
    return B if (x * x + y * y - 1) ** 3 - x * x * y ** 3 <= 0 else E
def m_cross(c, r, C, N): return B if abs(c - (C - 1) / 2) < C * 0.12 or abs(r - (N - 1) / 2) < N * 0.1 else E
def m_x(c, r, C, N):
    u, v = c / (C - 1), r / (N - 1)
    return B if abs(u - v) < 0.09 or abs(u + v - 1) < 0.09 else E
def m_zigzag(c, r, C, N):
    if r % 8 == 4:
        gap = (c < 7) if (r // 8) % 2 == 0 else (c > C - 8)
        return E if gap else G
    return B
def m_pillars(c, r, C, N): return G if (c % 5 == 2 and r % 5 == 2) else B
def m_stairs(c, r, C, N):
    t = c - r * C / N
    if abs(t) < 1: return G
    return B if t < 0 else E
def m_wave(c, r, C, N):
    y = N * 0.45 + math.sin(c * 0.45) * N * 0.18; d = abs(r - y)
    if d < 0.8 and c % 6 != 0: return G
    return B if d < 3.5 else E
def m_windows(c, r, C, N):
    if r % 8 == 0: return E if c % 8 == 4 else G
    if c % 8 == 0: return E if r % 8 == 4 else G
    return B
def m_frames(c, r, C, N): return G if min(c, C - 1 - c, r) % 5 == 4 else B
def m_teeth(c, r, C, N): return G if (c % 4 == 2 and 1 <= r < N * 0.45) else B
def m_maze(c, r, C, N):
    if c % 6 == 3:
        gap = (r >= N * 0.7) if (c // 6) % 2 == 0 else (r < 4)
        return E if gap else G
    return B
def m_target(c, r, C, N):
    x, y = _xy(c, r, C, N); d = math.sqrt(x * x + y * y)
    if d < 0.18: return G
    return B if d < 1.0 and int(d * 8) % 2 == 0 else E
def m_rain(c, r, C, N): return G if (c * 7919 + r * 104729) % 100 < 9 else B
def m_diag(c, r, C, N):
    k = (c + r) % 12
    if k == 0: return G
    return B if k < 7 else E
def m_islands(c, r, C, N):
    u, v = c / C, r / N
    for u0, v0, u1, v1 in (
        (0.10, 0.08, 0.45, 0.28),
        (0.55, 0.08, 0.90, 0.28),
        (0.10, 0.38, 0.40, 0.62),
        (0.60, 0.38, 0.90, 0.62),
        (0.30, 0.72, 0.70, 0.95),
    ):
        if u0 <= u <= u1 and v0 <= v <= v1: return G if (c + r) % 11 == 0 else B
    return E
def m_bunker(c, r, C, N):
    u, v = c / C, r / N
    if not (0.2 <= u <= 0.8 and 0.25 <= v <= 0.7): return B if v < 0.9 else E
    if u < 0.25 or u > 0.75 or v < 0.3 or v > 0.65: return E if (v > 0.65 and 0.45 < u < 0.55) else G
    return B
MAPS = [
    ("Классика", m_classic), ("Шахматы", m_chess), ("Полосы", m_stripes),
    ("Балки", m_beams), ("Пирамида", m_pyramid), ("Воронка", m_funnel),
    ("Ромб", m_diamond), ("Круг", m_circle), ("Кольцо", m_ring),
    ("Сердце", m_heart), ("Крест", m_cross), ("Икс", m_x),
    ("Зигзаг", m_zigzag), ("Колонны", m_pillars), ("Лесенка", m_stairs),
    ("Волна", m_wave), ("Окна", m_windows), ("Рамки", m_frames),
    ("Гребёнка", m_teeth), ("Лабиринт", m_maze), ("Мишень", m_target),
    ("Дождь", m_rain), ("Диагонали", m_diag), ("Острова", m_islands),
    ("Бункер", m_bunker),
]
def total_maps(): return len(MAPS) + len(cfg["custom"])
def map_name(i): return MAPS[i][0] if i < len(MAPS) else f"Моя карта {i - len(MAPS) + 1}"
def map_color(i): return i if i < len(MAPS) else int(cfg["custom"][i - len(MAPS)].get("color", 0))
CH = {".": E, "o": B, "#": G}
def rows_to_grid(rows):
    grid = []
    for r in range(ROWS):
        line = rows[r] if r < len(rows) else ""
        grid.append([CH.get(line[c], E) if c < len(line) else E for c in range(COLS)])
    return grid
def grid_to_rows(grid): return ["".join(".o#"[v] for v in row) for row in grid]
def border_grid():
    grid = [[E] * COLS for _ in range(ROWS)]
    for r in range(ROWS):
        grid[r][0] = G; grid[r][COLS - 1] = G
    for c in range(COLS): grid[0][c] = G
    return grid
def build_grid(i):
    if i < len(MAPS):
        f = MAPS[i][1]; grid = [[f(c, r, COLS, ROWS) for c in range(COLS)] for r in range(ROWS)]
    else: grid = rows_to_grid(cfg["custom"][i - len(MAPS)]["rows"])
    # серая рамка слева, справа и сверху (снизу открыто)
    for r in range(ROWS):
        grid[r][0] = G; grid[r][COLS - 1] = G
    for c in range(COLS): grid[0][c] = G
    # убираем блоки, до которых мячик не может добраться (наглухо закрыты серыми)
    seen = [[False] * COLS for _ in range(ROWS)]
    stack = [(ROWS - 1, c) for c in range(COLS) if grid[ROWS - 1][c] != G]
    for r, c in stack: seen[r][c] = True
    while stack:
        r, c = stack.pop()
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < ROWS and 0 <= nc < COLS and not seen[nr][nc] and grid[nr][nc] != G:
                seen[nr][nc] = True; stack.append((nr, nc))
    left = 0
    for r in range(ROWS):
        for c in range(COLS):
            if grid[r][c] == B:
                if seen[r][c]: left += 1
                else: grid[r][c] = E
    if left == 0:
        grid[ROWS // 2][COLS // 2] = B; left = 1
    return grid, left
def paint_cell(surf, v, r, c, color, editor=False):
    surf.fill((0, 0, 0), (c * CELL, r * CELL, CELL, CELL))
    rect = (c * CELL + 1, r * CELL + 1, CELL - 1, CELL - 1)
    if v == G: pygame.draw.rect(surf, GRAY, rect)
    elif v == B: pygame.draw.rect(surf, color, rect)
    elif editor: pygame.draw.rect(surf, (30, 30, 36), rect)  # пустая клетка видна в редакторе
def render_field(grid, color, editor=False):
    surf = pygame.Surface((FIELD_W, FIELD_H)); surf.fill((0, 0, 0))
    for r in range(ROWS):
        for c in range(COLS):
            if grid[r][c] != E or editor: paint_cell(surf, grid[r][c], r, c, color, editor)
    return surf
try:
    SAVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arkanoid_karty_save.json")
except NameError:
    SAVE = "arkanoid_karty_save.json"
cfg = {"map": 0, "diff": 1, "best": 0, "custom": [], "opt": {}}
try:
    with open(SAVE) as f:
        cfg.update(json.load(f))
except Exception:
    pass
cfg["custom"] = [m for m in cfg.get("custom", []) if isinstance(m, dict) and isinstance(m.get("rows"), list)]
cfg["map"] = max(0, min(total_maps() - 1, int(cfg["map"])))
if not isinstance(cfg["opt"], dict): cfg["opt"] = {}
GAME_NAME = "БЛОКОЛОМ"
OPTS = [  # ключ, название, варианты (подпись, значение)
    ("ball", "Мячик", [("белый", (255, 255, 255)), ("жёлтый", (255, 215, 0)), ("голубой", (0, 200, 255)), ("розовый", (255, 105, 180)), ("зелёный", (80, 230, 120)), ("красный", (255, 80, 80))]),
    ("pad", "Платформа", [("оранжевая", (255, 140, 80)), ("голубая", (0, 200, 255)), ("зелёная", (80, 230, 120)), ("розовая", (255, 105, 180)), ("белая", (240, 240, 240)), ("золотая", (255, 215, 0))]),
    ("padw", "Ширина платформы", [("узкая", .14), ("обычная", .2), ("широкая", .28)]),
    ("ballsz", "Размер мячика", [("маленький", .3), ("обычный", .42), ("большой", .45)]),
    ("spd", "Скорость мячика", [("медленно", .8), ("обычно", 1.0), ("быстро", 1.25)]),
    ("bg", "Фон", [("тёмный", (36, 36, 40)), ("ночь", (14, 18, 40)), ("лес", (18, 40, 28)), ("бордо", (44, 18, 28)), ("фиолет", (34, 22, 54))]),
    ("gray", "Серые блоки", [("серые", (140, 140, 140)), ("стальные", (110, 130, 160)), ("каменные", (150, 130, 110))]),
    ("trail", "Хвост мячика", [("выкл", 0), ("короткий", 6), ("длинный", 14)]),
    ("aim", "Линия прицела", [("вкл", 1), ("выкл", 0)]),
    ("snd", "Звук", [("вкл", 1), ("выкл", 0)]),
    ("steer", "Сила управления", [("слабая", .03), ("средняя", .06), ("сильная", .12)]),
    ("pctl", "Движение платформы", [("пальцем", 2), ("сама", 1), ("стоит", 0)]),
]
DEF = {"ball": 0, "pad": 0, "padw": 1, "ballsz": 1, "spd": 1, "bg": 0, "gray": 0, "trail": 1, "aim": 0, "snd": 0, "steer": 1, "pctl": 0}
OD, OL = {k: v for k, _, v in OPTS}, {k: n for k, n, _ in OPTS}
def opt(k): return OD[k][cfg["opt"].get(k, DEF[k]) % len(OD[k])][1]
def apply_opts():
    global PW, R, GRAY, BG
    PW, R, GRAY, BG = int(W * opt("padw")), max(5, int(CELL * opt("ballsz"))), opt("gray"), opt("bg")
apply_opts()
def save():
    try:
        with open(SAVE, "w") as f:
            json.dump(cfg, f)
    except Exception:
        pass
def reset_ball(g):
    g["px"] = W // 2; g["balls"] = [{"x": W // 2, "y": PY - R, "dx": 0.0, "dy": 0.0, "t": 0}]
    g["state"] = "ready"  # ready / playing / levelclear / lost / won
def load_map(g, i):
    g["map"] = i; g["grid"], g["left"] = build_grid(i)
    g["color"] = BLOCK_COLORS[map_color(i) % len(BLOCK_COLORS)]
    g["surf"] = render_field(g["grid"], g["color"]); g["drops"] = []; reset_ball(g)
def start_run(i):
    g = {"score": 0, "lives": DIFFS[cfg["diff"]][1], "px": W // 2, "paused": False, "aim": 0.3, "aiming": False, "touch": None, "pz": False}
    load_map(g, i)
    return g
def hit_cells(g, x, y):
    c0, c1 = int((x - R - GX) // CELL), int((x + R - GX) // CELL)
    r0, r1 = int((y - R - GY) // CELL), int((y + R - GY) // CELL); out = []
    for r in range(max(r0, 0), min(r1, ROWS - 1) + 1):
        row = g["grid"][r]
        for c in range(max(c0, 0), min(c1, COLS - 1) + 1):
            if row[c] != E: out.append((r, c))
    return out
try: pygame.mixer.init(22050, -16, 1, 512)  # ничего не делает, если звук уже запущен
except Exception: pass
def snd(notes, dur=0.07, vol=0.3, sq=False):
    """Мини-синтезатор: звук из последовательности нот, без файлов."""
    info = pygame.mixer.get_init()
    if not info or info[1] not in (-16, 32784): return None
    rate, ch, buf = info[0], info[2], array.array("h")
    for fr in notes:
        n = int(rate * dur)
        for i in range(n):
            v = math.sin(2 * math.pi * fr * i / rate)
            buf.extend([int(32767 * vol * ((1 if v > 0 else -1) if sq else v) * (1 - i / n))] * ch)
    try: return pygame.mixer.Sound(buffer=buf.tobytes())
    except Exception: return None
S = {"paddle": snd([330], .06), "brick": snd([700], .05, .22, True), "wall": snd([150], .06, .5),
     "multi": snd([392, 523, 659, 784, 1047], .045), "heart": snd([784, 1047, 1568], .08), "lose": snd([392, 330, 262], .12),
     "clear": snd([523, 659, 784, 1047], .12), "over": snd([262, 220, 175, 131], .16), "click": snd([440], .03, .25)}
def play(k):
    if opt("snd") and S.get(k): S[k].play()
def damage(g, cells):
    broke = False
    for r, c in cells:
        if g["grid"][r][c] == B:
            g["grid"][r][c] = E; g["left"] -= 1; broke = True; g["score"] += 10
            g["surf"].fill((0, 0, 0), (c * CELL, r * CELL, CELL, CELL))
            if random.random() < 0.025:
                kind = random.choices(("multi", "life"), weights=(4, 1))[0]  # сердце редко
                g["drops"].append({"x": GX + c * CELL + CELL // 2, "y": GY + r * CELL + CELL // 2, "kind": kind})
    play("brick" if broke else "wall")
def text(txt, f, color, center=None, topleft=None):
    s = f.render(txt, True, color)
    r = s.get_rect(center=center) if center else s.get_rect(topleft=topleft); screen.blit(s, r)
def draw_heart(cx, cy, s, color):
    r = s // 4; pygame.draw.circle(screen, color, (cx - r, cy - r // 2), r)
    pygame.draw.circle(screen, color, (cx + r, cy - r // 2), r)
    pygame.draw.polygon(screen, color, [(cx - 2 * r, cy - r // 2 + r // 3), (cx + 2 * r, cy - r // 2 + r // 3), (cx, cy + 2 * r)])
DR = max(24, int(CELL * 0.9)); bubble_font = pygame.font.Font(None, int(DR * 1.2))
def draw_bubble(kind, cx, cy, r):
    if kind == "life":
        pygame.draw.circle(screen, (255, 170, 190), (cx, cy), r)
        draw_heart(cx, cy - r // 10, int(r * 1.3), (255, 255, 255))
    else:
        pygame.draw.circle(screen, (0, 200, 220), (cx, cy), r)
        t = bubble_font.render("+3", True, (255, 255, 255))
        screen.blit(t, t.get_rect(center=(cx, cy)))
BTN = (60, 60, 70); BTN_H, BTN_GAP = H // 17, H // 70; BW_ALL = int(W * 0.84)
bx = (W - BW_ALL) // 2; HALF = BW_ALL // 2 - BTN_GAP // 2; PV_W = int(W * 0.6)
PV_H = PV_W * FIELD_H // FIELD_W; PV_Y = H // 11; row1 = PV_Y + PV_H + H // 18 + BTN_GAP
def row_y(k): return row1 + k * (BTN_H + BTN_GAP)
buttons = {
    "prev": pygame.Rect(bx, row_y(0), HALF, BTN_H),
    "next": pygame.Rect(bx + HALF + BTN_GAP, row_y(0), HALF, BTN_H),
    "diff": pygame.Rect(bx, row_y(1), BW_ALL, BTN_H),
    "play": pygame.Rect(bx, row_y(2), BW_ALL, BTN_H),
    "new": pygame.Rect(bx, row_y(3), HALF, BTN_H),
    "set": pygame.Rect(bx + HALF + BTN_GAP, row_y(3), HALF, BTN_H),
    "edit": pygame.Rect(bx, row_y(4), HALF, BTN_H),  # только для своих карт
    "delete": pygame.Rect(bx + HALF + BTN_GAP, row_y(4), HALF, BTN_H),
}
previews = {}; menu_state = {"confirm": False}
def get_preview(i):
    if i not in previews:
        grid, _ = build_grid(i)
        surf = render_field(grid, BLOCK_COLORS[map_color(i) % len(BLOCK_COLORS)])
        previews[i] = pygame.transform.scale(surf, (PV_W, PV_H))
    return previews[i]
def is_custom(): return cfg["map"] >= len(MAPS)
def draw_menu():
    screen.fill(BG); text(GAME_NAME, big, (255, 255, 255), center=(W // 2, H // 22))
    screen.blit(get_preview(cfg["map"]), ((W - PV_W) // 2, PV_Y))
    name = f"Карта {cfg['map'] + 1}/{total_maps()}: {map_name(cfg['map'])}"
    text(name, small, (255, 255, 255), center=(W // 2, PV_Y + PV_H + H // 36))
    d = DIFFS[cfg["diff"]]
    labels = {
        "prev": "< Назад",
        "next": "Дальше >",
        "diff": f"Сложность: {d[0]} ({d[1]} ж.)",
        "play": "ИГРАТЬ",
        "new": "+ Создать карту",
        "set": "Настройки",
        "edit": "Изменить",
        "delete": "Точно удалить?" if menu_state["confirm"] else "Удалить",
    }
    for key, rect in buttons.items():
        if key in ("edit", "delete") and not is_custom(): continue
        if key == "play": color = (0, 160, 90)
        elif key == "delete" and menu_state["confirm"]: color = (170, 50, 50)
        else: color = BTN
        pygame.draw.rect(screen, color, rect, border_radius=16)
        text(labels[key], small, (255, 255, 255), center=rect.center)
    text(f"Рекорд: {cfg['best']}", small, (200, 200, 200), center=(W // 2, row_y(5) + BTN_H // 3))
def menu_tap(pos):
    """Возвращает 'play' / 'new' / 'edit', если надо сменить экран, иначе None."""
    for key, rect in buttons.items():
        if key in ("edit", "delete") and not is_custom(): continue
        if not rect.collidepoint(pos): continue
        play("click")
        if key != "delete": menu_state["confirm"] = False
        if key == "prev": cfg["map"] = (cfg["map"] - 1) % total_maps()
        elif key == "next": cfg["map"] = (cfg["map"] + 1) % total_maps()
        elif key == "diff": cfg["diff"] = (cfg["diff"] + 1) % len(DIFFS)
        elif key == "delete":
            if not menu_state["confirm"]:
                menu_state["confirm"] = True
                return None
            cfg["custom"].pop(cfg["map"] - len(MAPS)); cfg["map"] = max(0, cfg["map"] - 1)
            for k in [k for k in previews if k >= len(MAPS)]: del previews[k]
            menu_state["confirm"] = False
        else: return key
        save()
        return None
    menu_state["confirm"] = False
    return None
OB_H, OB_G = H // 24, H // 120; OY = H // 11 + H // 12 + 2 * OB_G
opt_btns = [(k, pygame.Rect(bx, OY + i * (OB_H + OB_G), BW_ALL, OB_H)) for i, (k, _, _) in enumerate(OPTS)]
opt_btns.append(("back", pygame.Rect(bx, OY + len(OPTS) * (OB_H + OB_G) + 2 * OB_G, BW_ALL, OB_H)))
def draw_opts():
    screen.fill(BG); text("НАСТРОЙКИ", big, (255, 255, 255), center=(W // 2, H // 22))
    pr = pygame.Rect(bx, H // 11, BW_ALL, H // 12)  # предпросмотр: блоки, мячик с хвостом, платформа
    pygame.draw.rect(screen, (0, 0, 0), pr, border_radius=12)
    pygame.draw.rect(screen, GRAY, (pr.x + CELL, pr.centery - CELL // 2, CELL, CELL))
    pygame.draw.rect(screen, BLOCK_COLORS[0], (pr.x + 2 * CELL + 4, pr.centery - CELL // 2, CELL, CELL))
    n = opt("trail")
    for k in range(n): pygame.draw.circle(screen, opt("ball"), (pr.centerx - (n - k) * R, pr.centery), max(2, R * (k + 1) // (n + 2)))
    pygame.draw.circle(screen, opt("ball"), pr.center, R)
    pygame.draw.rect(screen, opt("pad"), (pr.right - CELL - PW, pr.centery - PH // 2, PW, PH), border_radius=PH // 2)
    for k, rect in opt_btns:
        pygame.draw.rect(screen, BTN, rect, border_radius=14)
        if k == "back": text("Назад", small, (255, 255, 255), center=rect.center); continue
        v = OD[k][cfg["opt"].get(k, DEF[k]) % len(OD[k])]
        text(f"{OL[k]}: {v[0]}", small, (255, 255, 255), center=rect.center)
        if isinstance(v[1], tuple): pygame.draw.circle(screen, v[1], (rect.right - OB_H // 2, rect.centery), OB_H // 4)
def opts_tap(pos):
    for k, rect in opt_btns:
        if not rect.collidepoint(pos): continue
        play("click")
        if k == "back": return "menu"
        cfg["opt"][k] = (cfg["opt"].get(k, DEF[k]) + 1) % len(OD[k]); apply_opts()
        if k == "gray": previews.clear()
        save()
    return None
PAUSE_SZ = H // 22; pause_btn = pygame.Rect(W - PAUSE_SZ - 15, 15, PAUSE_SZ, PAUSE_SZ)
resume_btn = pygame.Rect(bx, H // 2 - BTN_H - BTN_GAP, BW_ALL, BTN_H)
menu_btn = pygame.Rect(bx, H // 2 + BTN_GAP, BW_ALL, BTN_H); HEART_S = max(24, H // 30)
LINE = H // 34; ed = None; EB_H = H // 19; ey0 = GY + FIELD_H + H // 60
def _row(n, y):
    w = (BW_ALL - (n - 1) * BTN_GAP) // n
    return [pygame.Rect(bx + i * (w + BTN_GAP), y, w, EB_H) for i in range(n)]
_r1, _r2, _r3 = _row(3, ey0), _row(2, ey0 + EB_H + BTN_GAP), _row(3, ey0 + 2 * (EB_H + BTN_GAP))
ed_buttons = {
    "tool_b": _r1[0], "tool_g": _r1[1], "tool_e": _r1[2],
    "color": _r2[0], "clear": _r2[1],
    "back": _r3[0], "save": _r3[1], "play": _r3[2],
}
def open_editor(i):
    global ed
    if i is None: grid, color, index = border_grid(), 0, None
    else:
        index = i - len(MAPS); grid = rows_to_grid(cfg["custom"][index]["rows"])
        color = int(cfg["custom"][index].get("color", 0)) % len(BLOCK_COLORS)
        for r in range(ROWS):  # рамка всегда серая
            grid[r][0] = grid[r][COLS - 1] = G
        for c in range(COLS): grid[0][c] = G
    ed = {
        "grid": grid, "color": color, "index": index, "tool": B,
        "painting": False, "last": None, "msg": "", "msg_t": 0,
        "surf": render_field(grid, BLOCK_COLORS[color], True),
    }
def editor_paint_at(pos):
    c, r = int((pos[0] - GX) // CELL), int((pos[1] - GY) // CELL)
    if not (0 <= c < COLS and 0 <= r < ROWS): return
    if r == 0 or c == 0 or c == COLS - 1:  # рамку менять нельзя
        return
    if ed["grid"][r][c] != ed["tool"]:
        ed["grid"][r][c] = ed["tool"]
        paint_cell(ed["surf"], ed["tool"], r, c, BLOCK_COLORS[ed["color"]], True)
def editor_paint(pos):
    # закрашиваем всё между прошлой и текущей точкой пальца, чтобы не было дырок
    last = ed["last"] or pos
    dist = math.hypot(pos[0] - last[0], pos[1] - last[1]); steps = max(1, int(dist / (CELL / 2)))
    for k in range(1, steps + 1):
        t = k / steps
        editor_paint_at((last[0] + (pos[0] - last[0]) * t, last[1] + (pos[1] - last[1]) * t))
    ed["last"] = pos
def editor_save():
    if not any(v == B for row in ed["grid"] for v in row):
        ed["msg"], ed["msg_t"] = "Поставь хотя бы один цветной блок", 150
        return False
    entry = {"rows": grid_to_rows(ed["grid"]), "color": ed["color"]}
    if ed["index"] is None:
        cfg["custom"].append(entry); ed["index"] = len(cfg["custom"]) - 1
    else: cfg["custom"][ed["index"]] = entry
    cfg["map"] = len(MAPS) + ed["index"]; previews.pop(cfg["map"], None); save()
    return True
def editor_button(key):
    if key == "tool_b": ed["tool"] = B
    elif key == "tool_g": ed["tool"] = G
    elif key == "tool_e": ed["tool"] = E
    elif key == "color":
        ed["color"] = (ed["color"] + 1) % len(BLOCK_COLORS)
        ed["surf"] = render_field(ed["grid"], BLOCK_COLORS[ed["color"]], True)
    elif key == "clear":
        ed["grid"] = border_grid()
        ed["surf"] = render_field(ed["grid"], BLOCK_COLORS[ed["color"]], True)
    elif key == "back": return "menu"
    elif key == "save": return "menu" if editor_save() else None
    elif key == "play": return "play" if editor_save() else None
    return None
def editor_event(event):
    """Возвращает 'menu' / 'play', если надо сменить экран, иначе None."""
    if event.type == pygame.MOUSEBUTTONDOWN:
        for key, rect in ed_buttons.items():
            if rect.collidepoint(event.pos):
                play("click")
                return editor_button(key)
        ed["painting"], ed["last"] = True, None; editor_paint(event.pos)
    elif event.type == pygame.MOUSEMOTION and ed["painting"]: editor_paint(event.pos)
    elif event.type == pygame.MOUSEBUTTONUP: ed["painting"], ed["last"] = False, None
    return None
def draw_editor():
    screen.fill(BG); text("РЕДАКТОР КАРТЫ", font, (255, 255, 255), center=(W // 2, H // 36))
    text("Рисуй пальцем. Цветные блоки, закрытые серыми, пропадут.", tiny, (200, 200, 200), center=(W // 2, H // 36 + H // 26))
    screen.blit(ed["surf"], (GX, GY))
    labels = {
        "tool_b": "Блок", "tool_g": "Серый", "tool_e": "Ластик",
        "color": "Цвет блоков", "clear": "Очистить",
        "back": "Назад", "save": "Сохранить", "play": "Играть",
    }
    tools = {"tool_b": B, "tool_g": G, "tool_e": E}
    for key, rect in ed_buttons.items():
        pygame.draw.rect(screen, (0, 160, 90) if key == "play" else BTN, rect, border_radius=14)
        text(labels[key], small, (255, 255, 255), center=(rect.centerx + (EB_H // 4 if key in tools else 0), rect.centery))
        if key in tools:
            sw = pygame.Rect(rect.left + EB_H // 4, rect.centery - EB_H // 5, EB_H // 2.5, EB_H // 2.5)
            col = {B: BLOCK_COLORS[ed["color"]], G: GRAY, E: (30, 30, 36)}[tools[key]]
            pygame.draw.rect(screen, col, sw)
            if ed["tool"] == tools[key]: pygame.draw.rect(screen, (255, 255, 255), rect, 4, border_radius=14)
        if key == "color":
            pygame.draw.rect(screen, BLOCK_COLORS[ed["color"]],
                             (rect.left + EB_H // 4, rect.centery - EB_H // 5, EB_H // 2.5, EB_H // 2.5))
    if ed["msg_t"] > 0:
        ed["msg_t"] -= 1
        text(ed["msg"], small, (255, 120, 120), center=(W // 2, ed_buttons["back"].bottom + H // 30))
mode = "menu"; g = None; running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT: running = False
        elif mode == "menu":
            if event.type == pygame.MOUSEBUTTONDOWN:
                act = menu_tap(event.pos)
                if act == "play":
                    g = start_run(cfg["map"]); mode = "game"
                elif act == "new":
                    open_editor(None); mode = "editor"
                elif act == "edit":
                    open_editor(cfg["map"]); mode = "editor"
                elif act == "set": mode = "opts"
        elif mode == "opts":
            if event.type == pygame.MOUSEBUTTONDOWN and opts_tap(event.pos) == "menu": mode = "menu"
        elif mode == "editor":
            act = editor_event(event)
            if act == "menu": mode = "menu"
            elif act == "play":
                g = start_run(cfg["map"]); mode = "game"
        elif event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP):
            if g["paused"]:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if resume_btn.collidepoint(event.pos):
                        g["paused"] = False; play("click")
                    elif menu_btn.collidepoint(event.pos):
                        save(); mode = "menu"
                continue
            if (event.type == pygame.MOUSEBUTTONDOWN and g["state"] in ("ready", "playing") and pause_btn.collidepoint(event.pos)):
                g["paused"] = True; play("click")
                continue
            up, ready = event.type == pygame.MOUSEBUTTONUP, g["state"] == "ready"
            if event.type == pygame.MOUSEBUTTONDOWN:
                g["pz"] = opt("pctl") == 2 and g["state"] == "playing" and event.pos[1] >= PY - H // 7  # в игре: палец в зоне платформы двигает её
                g["touch"] = None if g["pz"] else event.pos  # иначе палец целится и ведёт мячики
            elif up: g["pz"], g["touch"] = False, None
            elif g["touch"]: g["touch"] = event.pos
            if g["pz"] and g["state"] == "playing": g["px"] = max(PW / 2, min(W - PW / 2, event.pos[0]))
            if ready and g["touch"] and (event.type == pygame.MOUSEBUTTONDOWN or g["aiming"]):
                g["aiming"] = True
                g["aim"] = max(-1.3, min(1.3, math.atan2(g["touch"][0] - g["balls"][0]["x"], g["balls"][0]["y"] - g["touch"][1])))
            if up and g["aiming"]:  # отпустил палец: мячик летит по линии прицела
                g["aiming"], g["state"] = False, "playing"
                g["balls"][0]["dx"], g["balls"][0]["dy"] = math.sin(g["aim"]), -math.cos(g["aim"])
                play("paddle")
            if event.type == pygame.MOUSEBUTTONDOWN:
                if g["state"] == "levelclear": load_map(g, g["map"] + 1)
                elif g["state"] in ("lost", "won"): mode = "menu"
    if mode != "game":
        {"menu": draw_menu, "editor": draw_editor, "opts": draw_opts}[mode](); pygame.display.flip()
        clock.tick(60)
        continue
    if opt("pctl") == 1 and g["state"] == "playing" and g["balls"] and not g["paused"]:  # платформа сама едет за нижним мячиком
        g["px"] = max(PW / 2, min(W - PW / 2, g["px"] + max(-W / 60, min(W / 60, max(g["balls"], key=lambda b: b["y"])["x"] - g["px"]))))
    paddle = pygame.Rect(int(g["px"] - PW / 2), PY, PW, PH)
    if g["state"] == "ready": g["balls"] = [{"x": g["px"], "y": PY - R, "dx": 0.0, "dy": 0.0, "t": 0}]
    elif g["state"] == "playing" and not g["paused"]:
        speed = H / 115 * DIFFS[cfg["diff"]][2] * opt("spd")
        n = int(speed / (CELL * 0.3)) + 1  # маленькие шаги, чтобы не пролетать сквозь блоки
        for bl in g["balls"][:]:
            if g["touch"] and math.hypot(g["touch"][0] - bl["x"], g["touch"][1] - bl["y"]) > CELL * 1.5:  # палец ведёт мячик
                cur = math.atan2(bl["dx"], -bl["dy"])
                dif = (math.atan2(g["touch"][0] - bl["x"], bl["y"] - g["touch"][1]) - cur + math.pi) % (2 * math.pi) - math.pi
                cur += max(-opt("steer"), min(opt("steer"), dif)); bl["dx"], bl["dy"] = math.sin(cur), -math.cos(cur)
            nb = 1 if bl["y"] - R - speed > GY + FIELD_H else n  # далеко под блоками: один шаг вместо нескольких
            sx, sy = bl["dx"] * speed / nb, bl["dy"] * speed / nb
            for _ in range(nb):
                bl["x"] += sx; cells = hit_cells(g, bl["x"], bl["y"])
                if cells:
                    bl["x"] -= sx; bl["dx"], sx = -bl["dx"], -sx; damage(g, cells)
                bl["y"] += sy; cells = hit_cells(g, bl["x"], bl["y"])
                if cells:
                    bl["y"] -= sy; bl["dy"], sy = -bl["dy"], -sy; damage(g, cells)
            if bl["x"] < R: bl["x"], bl["dx"] = R, abs(bl["dx"])
            if bl["x"] > W - R: bl["x"], bl["dx"] = W - R, -abs(bl["dx"])
            ball = pygame.Rect(int(bl["x"] - R), int(bl["y"] - R), 2 * R, 2 * R); bl["t"] += 1
            if opt("trail"): bl["tr"] = (bl.get("tr", []) + [(bl["x"], bl["y"])])[-opt("trail"):] if len(g["balls"]) < 30 else []
            if bl["dy"] > 0 and ball.colliderect(paddle):
                off = max(-1, min(1, (bl["x"] - g["px"]) / (PW / 2))); ang = off * math.radians(60)
                if abs(ang) < 0.12:  # чтобы мячик не летал строго вертикально
                    ang = random.choice((-0.12, 0.12))
                bl["dx"], bl["dy"] = math.sin(ang), -math.cos(ang); bl["y"] = PY - R; bl["t"] = 0
                play("paddle")
            elif bl["t"] > 900:  # мячик давно не возвращался: слегка подталкиваем
                ang = math.atan2(bl["dx"], -bl["dy"]) + random.uniform(-0.3, 0.3)
                bl["dx"], bl["dy"] = math.sin(ang), -math.cos(ang); bl["t"] = 0
            if bl["y"] - R > H: g["balls"].remove(bl)
        if g["left"] <= 0:
            g["score"] += 200; cfg["map"] = min(total_maps() - 1, g["map"] + 1)
            g["state"] = "won" if g["map"] >= total_maps() - 1 else "levelclear"; play("clear")
        elif not g["balls"]:
            g["lives"] -= 1; play("lose" if g["lives"] > 0 else "over")
            if g["lives"] > 0: reset_ball(g)
            else: g["state"] = "lost"
    # пузыри-бонусы падают и ловятся платформой
    for d in ([] if g["paused"] else g["drops"][:]):
        d["y"] += H / 220
        if paddle.collidepoint(d["x"], d["y"] + DR):
            if d["kind"] == "multi":
                play("multi")
                if g["state"] == "playing" and g["balls"]:
                    src = random.choice(g["balls"])
                    for a in (-0.6, 0.0, 0.6):
                        g["balls"].append({"x": src["x"], "y": src["y"], "dx": math.sin(a), "dy": -math.cos(a), "t": 0})
            else:
                g["lives"] = min(5, g["lives"] + 1); play("heart")
            g["drops"].remove(d)
        elif d["y"] > H: g["drops"].remove(d)
    if g["score"] > cfg["best"]:
        cfg["best"] = g["score"]
        if g["state"] in ("lost", "won"): save()
    screen.fill(BG); screen.blit(g["surf"], (GX, GY))
    for d in g["drops"]: draw_bubble(d["kind"], int(d["x"]), int(d["y"]), DR)
    pygame.draw.rect(screen, opt("pad"), paddle, border_radius=PH // 2)
    if g["state"] != "lost":
        for bl in g["balls"]:
            tr = bl.get("tr", [])
            for k, (tx, ty) in enumerate(tr): pygame.draw.circle(screen, opt("ball"), (int(tx), int(ty)), max(2, R * (k + 1) // (len(tr) + 2)))
            pygame.draw.circle(screen, opt("ball"), (int(bl["x"]), int(bl["y"])), R)
    if g["touch"] and g["state"] == "playing": pygame.draw.circle(screen, (255, 255, 255), g["touch"], CELL, 2)
    text(f"Очки: {g['score']}", small, (255, 255, 255), topleft=(20, 15))
    text(f"Карта {g['map'] + 1}/{total_maps()}: {map_name(g['map'])}", small, (255, 255, 255), topleft=(20, 15 + LINE))
    ly = 15 + 2 * LINE; text("Жизни:", small, (255, 255, 255), topleft=(20, ly))
    hx = 20 + small.size("Жизни:")[0] + HEART_S
    for i in range(g["lives"]): draw_heart(hx + i * int(HEART_S * 1.3), ly + small.get_height() // 2, HEART_S, (255, 70, 90))
    pc = opt("pctl") == 2
    if pc and g["state"] == "playing": pygame.draw.line(screen, (90, 90, 100), (0, PY - H // 7), (W, PY - H // 7), 2)
    if g["state"] == "ready":
        text("Целься пальцем и отпусти", small, (255, 255, 255), center=(W // 2, H // 2 + H // 8))
        text("Внизу — платформа, выше — мячики" if pc else "В полёте мячики летят за пальцем", small, (255, 255, 255), center=(W // 2, H // 2 + H // 8 + LINE))
        if opt("aim"):
            for k in range(1, 12): pygame.draw.circle(screen, opt("ball"), (int(g["balls"][0]["x"] + math.sin(g["aim"]) * k * H / 60), int(g["balls"][0]["y"] - math.cos(g["aim"]) * k * H / 60)), max(3, R // 3))
    elif g["state"] == "levelclear":
        text("Карта пройдена!", big, (255, 255, 255), center=(W // 2, H // 2 + H // 8))
        text("Тапни для следующей карты", small, (255, 255, 255), center=(W // 2, H // 2 + H // 5))
    elif g["state"] == "won":
        text("Все карты пройдены!", big, (255, 255, 255), center=(W // 2, H // 2 + H // 8))
        text("Тапни, чтобы вернуться в меню", small, (255, 255, 255), center=(W // 2, H // 2 + H // 5))
    elif g["state"] == "lost":
        text("Игра окончена", big, (255, 255, 255), center=(W // 2, H // 2 + H // 8))
        text(f"Очки: {g['score']}   Рекорд: {cfg['best']}", small, (255, 255, 255), center=(W // 2, H // 2 + H // 5))
        text("Тапни, чтобы вернуться в меню", small, (255, 255, 255), center=(W // 2, H // 2 + H // 4))
    if g["state"] in ("ready", "playing"):
        pygame.draw.rect(screen, BTN, pause_btn, border_radius=10)
        bar_w, bar_h = PAUSE_SZ // 5, PAUSE_SZ // 2
        for dx in (-PAUSE_SZ // 6, PAUSE_SZ // 6):
            pygame.draw.rect(
                screen, (255, 255, 255), (pause_btn.centerx + dx - bar_w // 2, pause_btn.centery - bar_h // 2, bar_w, bar_h)
            )
    if g["paused"]:
        shade = pygame.Surface((W, H), pygame.SRCALPHA); shade.fill((0, 0, 0, 170))
        screen.blit(shade, (0, 0))
        text("Пауза", big, (255, 255, 255), center=(W // 2, resume_btn.top - H // 12))
        pygame.draw.rect(screen, (0, 160, 90), resume_btn, border_radius=16)
        text("Продолжить", small, (255, 255, 255), center=resume_btn.center)
        pygame.draw.rect(screen, BTN, menu_btn, border_radius=16)
        text("В меню", small, (255, 255, 255), center=menu_btn.center)
    pygame.display.flip(); clock.tick(60)
pygame.quit()

