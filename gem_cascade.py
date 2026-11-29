"""Gem Cascade - a match-3 puzzle game built with pygame.

Swap two neighbouring gems to line up 3 or more of the same kind.
Matches clear, gems fall, and chain reactions earn combo bonuses.
You have a limited number of moves - get the highest score you can!

Controls:
    Mouse   click a gem, then a neighbour (or drag a gem onto a neighbour)
    H       show a hint
    R       restart
    Esc     quit
"""
import math
import os
import random
import sys

import pygame

# ---------------------------------------------------------------- settings
COLS, ROWS = 8, 8
TILE = 64
MARGIN = 20
TOP = 100                      # space for the score bar
WIDTH = COLS * TILE + MARGIN * 2
HEIGHT = TOP + ROWS * TILE + MARGIN
FPS = 60
START_MOVES = 30

SWAP_TIME = 0.15               # seconds
CLEAR_TIME = 0.22
FALL_SPEED = 900               # pixels per second

BG = (24, 26, 38)
BOARD_BG = (36, 39, 56)
CELL_DARK = (42, 45, 64)
CELL_LIGHT = (48, 52, 72)
TEXT = (235, 236, 245)
MUTED = (150, 154, 175)
SELECT = (255, 255, 255)
HINT = (255, 215, 90)

# Each gem kind has its own colour AND shape, so it's readable without colour.
GEM_COLORS = [
    (235, 87, 87),    # red circle
    (80, 160, 245),   # blue square
    (90, 205, 120),   # green diamond
    (245, 200, 70),   # yellow triangle
    (180, 110, 235),  # purple hexagon
    (245, 145, 60),   # orange star
]
KINDS = len(GEM_COLORS)

HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.txt")


# ---------------------------------------------------------------- board logic
def find_matches(grid):
    """Return the set of (row, col) cells that are part of a run of 3+."""
    matched = set()
    for r in range(ROWS):
        run = 1
        for c in range(1, COLS + 1):
            if c < COLS and grid[r][c] is not None and grid[r][c] == grid[r][c - 1]:
                run += 1
            else:
                if run >= 3:
                    matched.update((r, c - i) for i in range(1, run + 1))
                run = 1
    for c in range(COLS):
        run = 1
        for r in range(1, ROWS + 1):
            if r < ROWS and grid[r][c] is not None and grid[r][c] == grid[r - 1][c]:
                run += 1
            else:
                if run >= 3:
                    matched.update((r - i, c) for i in range(1, run + 1))
                run = 1
    return matched


def swap(grid, a, b):
    (r1, c1), (r2, c2) = a, b
    grid[r1][c1], grid[r2][c2] = grid[r2][c2], grid[r1][c1]


def find_valid_move(grid):
    """Return a swap ((r,c),(r,c)) that makes a match, or None."""
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in ((0, 1), (1, 0)):
                r2, c2 = r + dr, c + dc
                if r2 >= ROWS or c2 >= COLS:
                    continue
                swap(grid, (r, c), (r2, c2))
                ok = bool(find_matches(grid))
                swap(grid, (r, c), (r2, c2))
                if ok:
                    return (r, c), (r2, c2)
    return None


def new_board():
    """Make a board with no ready-made matches but at least one valid move."""
    while True:
        grid = [[None] * COLS for _ in range(ROWS)]
        for r in range(ROWS):
            for c in range(COLS):
                choices = list(range(KINDS))
                if c >= 2 and grid[r][c - 1] == grid[r][c - 2]:
                    choices.remove(grid[r][c - 1])
                if r >= 2 and grid[r - 1][c] == grid[r - 2][c] and grid[r - 1][c] in choices:
                    choices.remove(grid[r - 1][c])
                grid[r][c] = random.choice(choices)
        if find_valid_move(grid):
            return grid


def cell_at(pos):
    x, y = pos
    c = (x - MARGIN) // TILE
    r = (y - TOP) // TILE
    if 0 <= r < ROWS and 0 <= c < COLS:
        return int(r), int(c)
    return None


def cell_center(r, c):
    return MARGIN + c * TILE + TILE / 2, TOP + r * TILE + TILE / 2


def adjacent(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1


# ---------------------------------------------------------------- drawing
def regular_polygon(cx, cy, radius, sides, rotation=0.0):
    return [
        (cx + radius * math.cos(rotation + 2 * math.pi * i / sides),
         cy + radius * math.sin(rotation + 2 * math.pi * i / sides))
        for i in range(sides)
    ]


def star_points(cx, cy, outer, inner, points=5):
    pts = []
    for i in range(points * 2):
        rad = outer if i % 2 == 0 else inner
        ang = -math.pi / 2 + math.pi * i / points
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return pts


def shade(color, amount):
    return tuple(max(0, min(255, int(v * amount))) for v in color)


def gem_shape(kind, cx, cy, r):
    """Return ('circle', radius) or ('poly', points) for a gem kind."""
    if kind == 0:
        return "circle", r
    if kind == 1:
        s = r * 0.85
        return "poly", [(cx - s, cy - s), (cx + s, cy - s), (cx + s, cy + s), (cx - s, cy + s)]
    if kind == 2:
        return "poly", [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    if kind == 3:
        return "poly", regular_polygon(cx, cy + r * 0.15, r * 1.05, 3, -math.pi / 2)
    if kind == 4:
        return "poly", regular_polygon(cx, cy, r, 6)
    return "poly", star_points(cx, cy, r * 1.05, r * 0.5)


def draw_gem(surf, kind, cx, cy, scale=1.0):
    r = TILE * 0.36 * scale
    if r < 1:
        return
    base = GEM_COLORS[kind]
    dark, light = shade(base, 0.6), shade(base, 1.35)
    kind_type, data = gem_shape(kind, cx, cy, r)
    if kind_type == "circle":
        pygame.draw.circle(surf, dark, (cx, cy + 3), data)
        pygame.draw.circle(surf, base, (cx, cy), data)
        pygame.draw.circle(surf, light, (cx - r * 0.3, cy - r * 0.3), r * 0.25)
    else:
        pygame.draw.polygon(surf, dark, [(x, y + 3) for x, y in data])
        pygame.draw.polygon(surf, base, data)
        # small shine in the upper-left
        pygame.draw.circle(surf, light, (cx - r * 0.3, cy - r * 0.3), r * 0.18)


# ---------------------------------------------------------------- game
class Game:
    def __init__(self):
        self.font = pygame.font.SysFont("arialrounded,arial,helvetica", 26, bold=True)
        self.small = pygame.font.SysFont("arial,helvetica", 18)
        self.big = pygame.font.SysFont("arialrounded,arial,helvetica", 48, bold=True)
        self.highscore = self.load_highscore()
        self.reset()

    # -- persistence
    def load_highscore(self):
        try:
            with open(HIGHSCORE_FILE) as f:
                return int(f.read().strip() or 0)
        except (OSError, ValueError):
            return 0

    def save_highscore(self):
        try:
            with open(HIGHSCORE_FILE, "w") as f:
                f.write(str(self.highscore))
        except OSError:
            pass

    # -- state
    def reset(self):
        self.grid = new_board()
        self.offset = [[0.0] * COLS for _ in range(ROWS)]  # y offset while falling
        self.score = 0
        self.moves = START_MOVES
        self.state = "idle"          # idle | swap | unswap | clear | fall | over
        self.selected = None
        self.drag_start = None
        self.swap_cells = None
        self.timer = 0.0
        self.clearing = set()
        self.combo = 0
        self.message = ""
        self.message_timer = 0.0
        self.hint = None

    def flash(self, text, seconds=1.2):
        self.message = text
        self.message_timer = seconds

    def try_swap(self, a, b):
        if self.state != "idle" or not adjacent(a, b):
            return
        self.selected = None
        self.hint = None
        self.swap_cells = (a, b)
        self.state = "swap"
        self.timer = 0.0

    # -- input
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.reset()
            elif event.key == pygame.K_h and self.state == "idle":
                self.hint = find_valid_move(self.grid)
        if self.state == "over":
            if event.type == pygame.MOUSEBUTTONDOWN:
                self.reset()
            return
        if self.state != "idle":
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            cell = cell_at(event.pos)
            if cell is None:
                self.selected = None
                return
            if self.selected and adjacent(self.selected, cell):
                self.try_swap(self.selected, cell)
            else:
                self.selected = cell if cell != self.selected else None
                self.drag_start = (event.pos, cell)
        elif event.type == pygame.MOUSEMOTION and self.drag_start:
            (sx, sy), cell = self.drag_start
            dx, dy = event.pos[0] - sx, event.pos[1] - sy
            if max(abs(dx), abs(dy)) > TILE * 0.4:
                if abs(dx) > abs(dy):
                    target = (cell[0], cell[1] + (1 if dx > 0 else -1))
                else:
                    target = (cell[0] + (1 if dy > 0 else -1), cell[1])
                self.drag_start = None
                if 0 <= target[0] < ROWS and 0 <= target[1] < COLS:
                    self.try_swap(cell, target)
        elif event.type == pygame.MOUSEBUTTONUP:
            self.drag_start = None

    # -- update
    def update(self, dt):
        if self.message_timer > 0:
            self.message_timer -= dt

        if self.state in ("swap", "unswap"):
            self.timer += dt
            if self.timer >= SWAP_TIME:
                a, b = self.swap_cells
                swap(self.grid, a, b)
                if self.state == "unswap":
                    self.swap_cells = None
                    self.state = "idle"
                elif find_matches(self.grid):
                    self.moves -= 1
                    self.combo = 0
                    self.swap_cells = None
                    self.start_clear()
                else:
                    # not a match: animate it back
                    self.state = "unswap"
                    self.timer = 0.0

        elif self.state == "clear":
            self.timer += dt
            if self.timer >= CLEAR_TIME:
                for r, c in self.clearing:
                    self.grid[r][c] = None
                self.clearing = set()
                self.apply_gravity()
                self.state = "fall"

        elif self.state == "fall":
            moving = False
            for r in range(ROWS):
                for c in range(COLS):
                    if self.offset[r][c] < 0:
                        self.offset[r][c] = min(0.0, self.offset[r][c] + FALL_SPEED * dt)
                        moving = True
            if not moving:
                if find_matches(self.grid):
                    self.start_clear()
                else:
                    self.settle()

    def start_clear(self):
        self.clearing = find_matches(self.grid)
        self.combo += 1
        gained = len(self.clearing) * 10 * self.combo
        if len(self.clearing) >= 5:
            gained += 50
        self.score += gained
        if self.combo >= 2:
            self.flash("Combo x%d!  +%d" % (self.combo, gained))
        elif len(self.clearing) >= 5:
            self.flash("Big match!  +%d" % gained)
        self.state = "clear"
        self.timer = 0.0

    def apply_gravity(self):
        for c in range(COLS):
            gems = [self.grid[r][c] for r in range(ROWS) if self.grid[r][c] is not None]
            missing = ROWS - len(gems)
            new_col = [random.randrange(KINDS) for _ in range(missing)] + gems
            # work out how far each gem fell so we can animate it
            old_rows = [r for r in range(ROWS) if self.grid[r][c] is not None]
            for r in range(ROWS):
                self.grid[r][c] = new_col[r]
                if r < missing:
                    self.offset[r][c] = -missing * TILE
                else:
                    self.offset[r][c] = -(r - old_rows[r - missing]) * TILE

    def settle(self):
        if self.score > self.highscore:
            self.highscore = self.score
            self.save_highscore()
        if self.moves <= 0:
            self.state = "over"
            return
        self.state = "idle"
        if not find_valid_move(self.grid):
            self.flash("No moves left - shuffling!")
            self.grid = new_board()

    # -- draw
    def draw(self, screen):
        screen.fill(BG)
        self.draw_header(screen)

        board_rect = pygame.Rect(MARGIN - 6, TOP - 6, COLS * TILE + 12, ROWS * TILE + 12)
        pygame.draw.rect(screen, BOARD_BG, board_rect, border_radius=12)
        for r in range(ROWS):
            for c in range(COLS):
                color = CELL_LIGHT if (r + c) % 2 == 0 else CELL_DARK
                pygame.draw.rect(screen, color,
                                 (MARGIN + c * TILE + 2, TOP + r * TILE + 2, TILE - 4, TILE - 4),
                                 border_radius=8)

        if self.hint:
            for r, c in self.hint:
                pulse = 2 + int(2 * math.sin(pygame.time.get_ticks() / 120))
                pygame.draw.rect(screen, HINT,
                                 (MARGIN + c * TILE + 2, TOP + r * TILE + 2, TILE - 4, TILE - 4),
                                 width=pulse, border_radius=8)
        if self.selected:
            r, c = self.selected
            pygame.draw.rect(screen, SELECT,
                             (MARGIN + c * TILE + 2, TOP + r * TILE + 2, TILE - 4, TILE - 4),
                             width=3, border_radius=8)

        # gems are clipped to the board so new ones slide in from the top edge
        screen.set_clip(pygame.Rect(MARGIN, TOP, COLS * TILE, ROWS * TILE))
        swapping = {}
        if self.swap_cells:
            a, b = self.swap_cells
            t = min(1.0, self.timer / SWAP_TIME)
            t = t * t * (3 - 2 * t)  # smoothstep
            ax, ay = cell_center(*a)
            bx, by = cell_center(*b)
            swapping[a] = (ax + (bx - ax) * t, ay + (by - ay) * t)
            swapping[b] = (bx + (ax - bx) * t, by + (ay - by) * t)

        for r in range(ROWS):
            for c in range(COLS):
                kind = self.grid[r][c]
                if kind is None:
                    continue
                if (r, c) in swapping:
                    cx, cy = swapping[(r, c)]
                else:
                    cx, cy = cell_center(r, c)
                    cy += self.offset[r][c]
                scale = 1.0
                if (r, c) in self.clearing:
                    scale = max(0.0, 1 - self.timer / CLEAR_TIME)
                draw_gem(screen, kind, cx, cy, scale)
        screen.set_clip(None)

        if self.message_timer > 0:
            self.draw_banner(screen, self.message, self.font)
        if self.state == "over":
            self.draw_game_over(screen)

    def draw_header(self, screen):
        def stat(label, value, x, align="left"):
            lab = self.small.render(label, True, MUTED)
            val = self.font.render(str(value), True, TEXT)
            if align == "center":
                screen.blit(lab, lab.get_rect(midtop=(x, 18)))
                screen.blit(val, val.get_rect(midtop=(x, 42)))
            elif align == "right":
                screen.blit(lab, lab.get_rect(topright=(x, 18)))
                screen.blit(val, val.get_rect(topright=(x, 42)))
            else:
                screen.blit(lab, (x, 18))
                screen.blit(val, (x, 42))

        stat("SCORE", self.score, MARGIN)
        stat("MOVES", self.moves, WIDTH // 2, "center")
        stat("BEST", self.highscore, WIDTH - MARGIN, "right")

    def draw_banner(self, screen, text, font):
        surf = font.render(text, True, TEXT)
        rect = surf.get_rect(center=(WIDTH // 2, TOP + ROWS * TILE // 2))
        pad = rect.inflate(30, 18)
        overlay = pygame.Surface(pad.size, pygame.SRCALPHA)
        pygame.draw.rect(overlay, (0, 0, 0, 170), overlay.get_rect(), border_radius=12)
        screen.blit(overlay, pad)
        screen.blit(surf, rect)

    def draw_game_over(self, screen):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 10, 20, 200))
        screen.blit(overlay, (0, 0))
        cy = HEIGHT // 2
        lines = [
            (self.big, "Out of moves!", TEXT, -60),
            (self.font, "Score: %d" % self.score, TEXT, 0),
            (self.font, "Best: %d" % self.highscore, HINT, 36),
            (self.small, "Click or press R to play again", MUTED, 90),
        ]
        for font, text, color, dy in lines:
            surf = font.render(text, True, color)
            screen.blit(surf, surf.get_rect(center=(WIDTH // 2, cy + dy)))


def main():
    pygame.init()
    pygame.display.set_caption("Gem Cascade")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    game = Game()

    while True:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                pygame.quit()
                sys.exit()
            game.handle_event(event)
        game.update(dt)
        game.draw(screen)
        pygame.display.flip()


if __name__ == "__main__":
    main()
