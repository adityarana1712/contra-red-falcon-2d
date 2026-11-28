import pygame
import math
import random
import sys
from array import array

# --- AUDIO & ENGINE INITIALIZATION ---
SAMPLE_RATE = 22050
try:
    pygame.mixer.pre_init(SAMPLE_RATE, -16, 1, 512)
except Exception:
    pass

pygame.init()
WIDTH, HEIGHT = 1000, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN | pygame.SCALED)
pygame.display.set_caption("Contra: Operation Red Falcon (HD 2D)")
clock = pygame.time.Clock()
pygame.mouse.set_visible(False)

# Fonts
font_title = pygame.font.SysFont("consolas", 44, bold=True)
font_med = pygame.font.SysFont("consolas", 20, bold=True)
font_small = pygame.font.SysFont("consolas", 15, bold=True)
font_dmg = pygame.font.SysFont("consolas", 14, bold=True)

# Colors
BLACK = (8, 12, 20)
WHITE = (245, 248, 255)
RED = (240, 50, 65)
ORANGE = (255, 140, 30)
YELLOW = (255, 235, 90)
CYAN = (40, 235, 255)
MAGENTA = (255, 55, 195)
PURPLE = (145, 50, 220)
GREEN = (55, 225, 115)
DARK_GREEN = (12, 36, 24)
JUNGLE_MID = (20, 56, 38)
JUNGLE_LIGHT = (32, 82, 52)
STEEL = (68, 78, 94)
STEEL_DARK = (28, 34, 44)
STEEL_LIGHT = (118, 134, 156)


# --- SYNTHESIZED RETRO SOUND EFFECTS ---
class SoundFX:
    def __init__(self):
        self.enabled = False
        self.muted = False
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(SAMPLE_RATE, -16, 1, 512)
            self.enabled = True
            self._build_all()
        except Exception:
            self.enabled = False

    def _make_sound(self, samples):
        buf = array('h', (max(-32767, min(32767, int(s * 32767))) for s in samples))
        return pygame.mixer.Sound(buffer=buf)

    def _sweep(self, duration, f_start, f_end, vol=0.25, wave="square"):
        n = int(SAMPLE_RATE * duration)
        phase = 0.0
        out = []
        for i in range(n):
            t = i / n
            freq = f_start + (f_end - f_start) * t
            phase += 2 * math.pi * freq / SAMPLE_RATE
            if wave == "square":
                val = 1.0 if math.sin(phase) >= 0 else -1.0
            elif wave == "saw":
                val = 2.0 * ((phase / (2 * math.pi)) % 1.0) - 1.0
            else:
                val = math.sin(phase)
            env = (1.0 - t) ** 1.4
            out.append(val * env * vol)
        return self._make_sound(out)

    def _noise(self, duration, vol=0.3, decay=1.8, rumble=False):
        n = int(SAMPLE_RATE * duration)
        out = []
        last = 0.0
        for i in range(n):
            t = i / n
            raw = random.uniform(-1.0, 1.0)
            if rumble:
                last = last * 0.82 + raw * 0.18
                val = last * 2.2
            else:
                val = raw
            env = (1.0 - t) ** decay
            out.append(val * env * vol)
        return self._make_sound(out)

    def _arpeggio(self, notes, note_dur=0.065, vol=0.22):
        out = []
        for freq in notes:
            n = int(SAMPLE_RATE * note_dur)
            for i in range(n):
                t = i / n
                val = 1.0 if math.sin(2 * math.pi * freq * i / SAMPLE_RATE) >= 0 else -1.0
                out.append(val * (1.0 - t * 0.4) * vol)
        return self._make_sound(out)

    def _build_all(self):
        self.sounds["rifle"] = self._sweep(0.09, 760, 180, 0.18, "square")
        self.sounds["mg"] = self._sweep(0.06, 980, 260, 0.14, "square")
        self.sounds["spread"] = self._sweep(0.13, 440, 95, 0.22, "saw")
        self.sounds["laser"] = self._sweep(0.18, 1500, 320, 0.20, "saw")
        self.sounds["hit"] = self._noise(0.07, 0.20, 2.5, rumble=False)
        self.sounds["explosion"] = self._noise(0.32, 0.35, 1.6, rumble=True)
        self.sounds["boss_boom"] = self._noise(0.65, 0.42, 1.3, rumble=True)
        self.sounds["dash"] = self._noise(0.12, 0.16, 2.0, rumble=False)
        self.sounds["powerup"] = self._arpeggio([523, 659, 784, 1046], 0.06, 0.20)
        self.sounds["stage_clear"] = self._arpeggio([523, 659, 784, 659, 1046], 0.09, 0.22)
        self.sounds["hurt"] = self._sweep(0.20, 220, 65, 0.30, "saw")

    def play(self, name):
        if self.enabled and not self.muted and name in self.sounds:
            self.sounds[name].play()

sfx = SoundFX()


# --- DYNAMIC 2D LIGHTMAP & GLOW ENGINE ---
LIGHT_SCALE = 4
lightmap = pygame.Surface((WIDTH // LIGHT_SCALE, HEIGHT // LIGHT_SCALE))
glow_cache = {}
light_cache = {}

def get_glow_surf(radius, color):
    key = (radius, color)
    if key not in glow_cache:
        surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for r in range(radius, 0, -2):
            alpha = int(46 * (1 - r / radius) ** 1.5)
            pygame.draw.circle(surf, (*color, alpha), (radius, radius), r)
        glow_cache[key] = surf
    return glow_cache[key]

def draw_glow(surf, x, y, radius, color):
    g = get_glow_surf(radius, color)
    surf.blit(g, (int(x - radius), int(y - radius)), special_flags=pygame.BLEND_RGBA_ADD)

def add_light(x, y, radius, color):
    """Adds a dynamic light source to the quarter-res 2D lightmap."""
    lr = max(4, radius // LIGHT_SCALE)
    key = (lr, color)
    if key not in light_cache:
        s = pygame.Surface((lr * 2, lr * 2))
        s.fill((0, 0, 0))
        for r in range(lr, 0, -1):
            t = (1.0 - r / lr) ** 1.6
            c = (int(color[0] * t), int(color[1] * t), int(color[2] * t))
            pygame.draw.circle(s, c, (lr, lr), r)
        light_cache[key] = s
    lx = int(x / LIGHT_SCALE) - lr
    ly = int(y / LIGHT_SCALE) - lr
    lightmap.blit(light_cache[key], (lx, ly), special_flags=pygame.BLEND_RGB_ADD)


# --- PROCEDURAL TEXTURE GENERATOR ---
def build_platform_texture(w, h, stage):
    """Generates a detailed, textured platform surface with grain, rivets, moss/veins."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    if stage == 1:
        # Base dark military steel
        pygame.draw.rect(surf, (24, 30, 38), (0, 0, w, h), border_radius=4)
        pygame.draw.rect(surf, (44, 54, 68), (0, 6, w, h - 10))
        # Brushed metal / stone noise grain
        for _ in range((w * h) // 28):
            nx = random.randint(2, w - 3)
            ny = random.randint(6, h - 4)
            shade = random.randint(-14, 16)
            col = (max(0, min(255, 48 + shade)), max(0, min(255, 58 + shade)), max(0, min(255, 72 + shade)))
            surf.set_at((nx, ny), col)
        # Armor panel seams & rivets
        for px in range(0, w, 48):
            pygame.draw.line(surf, (20, 26, 34), (px, 6), (px, h - 2), 2)
            if px + 10 < w:
                pygame.draw.circle(surf, (110, 128, 148), (px + 10, 14), 2)
                pygame.draw.circle(surf, (20, 26, 34), (px + 10, 15), 1)
        # Lush jungle moss top trim + grass blades
        pygame.draw.rect(surf, (32, 130, 68), (0, 0, w, 7), border_radius=2)
        pygame.draw.rect(surf, (75, 220, 120), (0, 0, w, 3), border_radius=2)
        for gx in range(4, w - 4, 7):
            gh = random.randint(3, 7)
            pygame.draw.line(surf, (45, 175, 90), (gx, 6), (gx + random.randint(-2, 2), 6 + gh), 2)
    else:
        # Stage 2: Biomechanical Alien Plating
        pygame.draw.rect(surf, (26, 10, 30), (0, 0, w, h), border_radius=4)
        pygame.draw.rect(surf, (48, 20, 56), (0, 6, w, h - 10))
        for _ in range((w * h) // 26):
            nx = random.randint(2, w - 3)
            ny = random.randint(6, h - 4)
            shade = random.randint(-12, 18)
            col = (max(0, min(255, 55 + shade)), max(0, min(255, 22 + shade // 2)), max(0, min(255, 65 + shade)))
            surf.set_at((nx, ny), col)
        # Organic ribs & glowing alien veins
        for px in range(12, w - 12, 40):
            pygame.draw.arc(surf, (92, 34, 104), (px - 12, 6, 24, max(12, h - 10)), 0, math.pi, 2)
        pygame.draw.rect(surf, (125, 38, 185), (0, 0, w, 6), border_radius=2)
        pygame.draw.rect(surf, MAGENTA, (0, 0, w, 2), border_radius=2)
    return surf


# --- PRE-RENDERED BACKGROUNDS, VIGNETTE & MIST ---
vignette_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
for i in range(44):
    alpha = int((44 - i) * 2.5)
    pygame.draw.rect(vignette_surf, (0, 0, 0, alpha), (i * 3, i * 2, WIDTH - i * 6, HEIGHT - i * 4), 4)

sky_stage1 = pygame.Surface((WIDTH, HEIGHT))
sky_stage2 = pygame.Surface((WIDTH, HEIGHT))
for y in range(HEIGHT):
    t = y / HEIGHT
    pygame.draw.line(sky_stage1, (int(6 + 18 * t), int(12 + 32 * t), int(28 + 42 * t)), (0, y), (WIDTH, y))
    pygame.draw.line(sky_stage2, (int(24 + 34 * t), int(5 + 10 * t), int(22 + 30 * t)), (0, y), (WIDTH, y))

# Pre-rendered soft mist puffs
mist_s1 = pygame.Surface((260, 70), pygame.SRCALPHA)
mist_s2 = pygame.Surface((260, 70), pygame.SRCALPHA)
for r in range(35, 0, -2):
    a = int(14 * (1 - r / 35))
    pygame.draw.ellipse(mist_s1, (110, 175, 200, a), (130 - r * 3.5, 35 - r, r * 7, r * 2))
    pygame.draw.ellipse(mist_s2, (190, 60, 150, a), (130 - r * 3.5, 35 - r, r * 7, r * 2))

stars = [(random.randint(0, WIDTH), random.randint(10, 240), random.uniform(0, 6.28), random.randint(1, 2)) for _ in range(75)]
embers = [[random.randint(0, WIDTH), random.randint(100, HEIGHT - 80), random.uniform(0.3, 1.2)] for _ in range(35)]
rain_drops = [[random.randint(0, WIDTH + 160), random.randint(0, HEIGHT), random.uniform(11, 17)] for _ in range(95)]
rain_splashes = []
mist_clouds = [[random.randint(-100, WIDTH), random.randint(455, 490), random.uniform(0.3, 0.8)] for _ in range(10)]


# --- VISUAL EFFECTS ---
class Particle:
    def __init__(self, x, y, color, speed_range=(2, 7), size_range=(2, 6), life_range=(15, 35), gravity=0.18, glow=False):
        self.x = x
        self.y = y
        angle = random.uniform(0, math.pi * 2)
        speed = random.uniform(*speed_range)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.color = color
        self.size = random.randint(*size_range)
        self.life = random.randint(*life_range)
        self.max_life = self.life
        self.gravity = gravity
        self.glow = glow

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        self.vx *= 0.98
        self.life -= 1

    def draw(self, surf, cam_x):
        if self.life > 0:
            sx, sy = int(self.x - cam_x), int(self.y)
            ratio = self.life / self.max_life
            radius = max(1, int(self.size * ratio))
            if self.glow and radius >= 2:
                draw_glow(surf, sx, sy, radius * 3, self.color)
            pygame.draw.circle(surf, self.color, (sx, sy), radius)


class Shockwave:
    def __init__(self, x, y, max_radius, color):
        self.x = x
        self.y = y
        self.radius = 6
        self.max_radius = max_radius
        self.color = color
        self.alive = True

    def update(self):
        self.radius += (self.max_radius - self.radius) * 0.22 + 2
        if self.radius >= self.max_radius:
            self.alive = False

    def draw(self, surf, cam_x):
        if self.alive:
            alpha = max(0, int(210 * (1 - self.radius / self.max_radius)))
            r = int(self.radius)
            temp = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(temp, (*self.color, alpha), (r + 2, r + 2), r, 3)
            surf.blit(temp, (int(self.x - cam_x - r - 2), int(self.y - r - 2)))
            add_light(self.x - cam_x, self.y, int(self.radius * 1.6), self.color)


class ShellCasing:
    def __init__(self, x, y, facing_right):
        self.x = x
        self.y = y
        self.vx = (-1 if facing_right else 1) * random.uniform(2, 4.5)
        self.vy = random.uniform(-4.5, -2.0)
        self.life = 45

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.35
        if self.y > 518:
            self.y = 518
            self.vy *= -0.4
            self.vx *= 0.7
        self.life -= 1

    def draw(self, surf, cam_x):
        pygame.draw.rect(surf, YELLOW, (int(self.x - cam_x), int(self.y), 4, 2))


class FloatingText:
    def __init__(self, x, y, text, color):
        self.x = x + random.randint(-10, 10)
        self.y = y
        self.text = text
        self.color = color
        self.life = 28

    def update(self):
        self.y -= 1.2
        self.life -= 1

    def draw(self, surf, cam_x):
        if self.life > 0:
            txt = font_dmg.render(self.text, True, self.color)
            txt.set_alpha(min(255, self.life * 10))
            surf.blit(txt, (int(self.x - cam_x), int(self.y)))


# --- BULLET ---
class Bullet:
    def __init__(self, x, y, angle, speed, color, is_enemy=False, damage=1, piercing=False, is_laser=False):
        self.x = x
        self.y = y
        self.angle = angle
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.color = color
        self.is_enemy = is_enemy
        self.damage = damage
        self.piercing = piercing
        self.is_laser = is_laser
        self.hit_ids = set()
        self.radius = 5 if is_laser else (4 if not is_enemy else 6)
        self.trail = []
        self.alive = True

    def update(self, cam_x):
        self.trail.append((self.x, self.y))
        if len(self.trail) > (8 if self.is_laser else 6):
            self.trail.pop(0)
        self.x += self.vx
        self.y += self.vy
        if self.x < cam_x - 120 or self.x > cam_x + WIDTH + 120 or self.y < -60 or self.y > HEIGHT + 60:
            self.alive = False

    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)

    def draw(self, surf, cam_x):
        sx, sy = int(self.x - cam_x), int(self.y)
        # Dynamic light cast onto world
        add_light(sx, sy, 85 if self.is_laser else 65, self.color)

        # Wet ground reflection when near floor
        if 340 < sy < 520:
            refl_y = 524 + int((520 - sy) * 0.25)
            draw_glow(surf, sx, refl_y, 14, self.color)

        if self.is_laser:
            ex = int(sx - math.cos(self.angle) * 38)
            ey = int(sy - math.sin(self.angle) * 38)
            draw_glow(surf, sx, sy, 26, self.color)
            pygame.draw.line(surf, self.color, (ex, ey), (sx, sy), 8)
            pygame.draw.line(surf, WHITE, (ex, ey), (sx, sy), 3)
            return

        if len(self.trail) > 1:
            pts = [(int(px - cam_x), int(py)) for px, py in self.trail] + [(sx, sy)]
            pygame.draw.lines(surf, self.color, False, pts, 3)
        draw_glow(surf, sx, sy, 20, self.color)
        pygame.draw.circle(surf, self.color, (sx, sy), self.radius + 1)
        pygame.draw.circle(surf, WHITE, (sx, sy), max(2, self.radius - 1))


# --- POWER-UP ---
class PowerUp:
    COLORS = {'S': ORANGE, 'M': YELLOW, 'L': MAGENTA, 'H': GREEN}

    def __init__(self, x, y, kind):
        self.rect = pygame.Rect(x, y, 30, 30)
        self.kind = kind
        self.bob = 0
        self.alive = True

    def update(self):
        self.bob += 0.1

    def draw(self, surf, cam_x):
        draw_y = self.rect.y + math.sin(self.bob) * 6
        r = pygame.Rect(self.rect.x - cam_x, draw_y, self.rect.w, self.rect.h)
        col = self.COLORS.get(self.kind, CYAN)
        add_light(r.centerx, r.centery, 90, col)
        draw_glow(surf, r.centerx, r.centery, 32, col)
        pygame.draw.rect(surf, STEEL_DARK, r, border_radius=6)
        pygame.draw.rect(surf, col, r, 3, border_radius=6)
        txt = font_med.render(self.kind, True, WHITE)
        surf.blit(txt, (r.centerx - txt.get_width() // 2, r.centery - txt.get_height() // 2))


# --- PLAYER ---
class Player:
    def __init__(self, weapon_type="RIFLE"):
        self.rect = pygame.Rect(120, 350, 32, 54)
        self.vx = 0
        self.vy = 0
        self.speed = 5.6
        self.jump_power = -14.2
        self.gravity = 0.7
        self.on_ground = False
        self.facing_right = True

        self.max_hp = 100
        self.hp = 100
        self.invincible_timer = 0
        self.run_cycle = 0
        self.muzzle_flash = 0

        self.dash_timer = 0
        self.dash_cooldown = 0
        self.afterimages = []

        self.shoot_cooldown = 0
        self.weapon_type = weapon_type
        self.aim_angle = 0

    def update(self, keys, platforms, cam_x, particles, level_width):
        move = 0
        if keys[pygame.K_a]:
            move -= 1
        if keys[pygame.K_d]:
            move += 1

        if keys[pygame.K_LSHIFT] and self.dash_cooldown <= 0 and move != 0:
            self.dash_timer = 10
            self.dash_cooldown = 45
            self.invincible_timer = max(self.invincible_timer, 13)
            sfx.play("dash")
            for _ in range(10):
                particles.append(Particle(self.rect.centerx, self.rect.centery, CYAN, (1, 5), (2, 5), (10, 22), glow=True))

        if self.dash_timer > 0:
            self.vx = (1 if self.facing_right else -1) * 14
            self.vy = 0
            self.dash_timer -= 1
            self.afterimages.append([self.rect.x, self.rect.y, 12])
        else:
            self.vx = move * self.speed
            self.vy += self.gravity

        for img in self.afterimages:
            img[2] -= 1
        self.afterimages = [img for img in self.afterimages if img[2] > 0]

        if self.dash_cooldown > 0:
            self.dash_cooldown -= 1
        if self.invincible_timer > 0:
            self.invincible_timer -= 1
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1
        if self.muzzle_flash > 0:
            self.muzzle_flash -= 1

        if (keys[pygame.K_w] or keys[pygame.K_SPACE]) and self.on_ground:
            self.vy = self.jump_power
            self.on_ground = False
            for _ in range(6):
                particles.append(Particle(self.rect.centerx, self.rect.bottom, STEEL_LIGHT, (1, 3), (2, 4), (10, 18)))

        self.rect.x += int(self.vx)
        self.rect.x = max(0, min(level_width - self.rect.w, self.rect.x))

        self.rect.y += int(self.vy)
        self.on_ground = False
        for plat in platforms:
            if self.rect.colliderect(plat) and self.vy >= 0:
                if self.rect.bottom - self.vy <= plat.top + 12:
                    self.rect.bottom = plat.top
                    self.vy = 0
                    self.on_ground = True

        if move != 0 and self.on_ground:
            self.run_cycle += 0.3
        else:
            self.run_cycle = 0

        mx, my = pygame.mouse.get_pos()
        dx = (mx + cam_x) - self.rect.centerx
        dy = my - (self.rect.centery - 6)
        self.aim_angle = math.atan2(dy, dx)
        self.facing_right = dx >= 0

    def shoot(self, bullets, particles, shells):
        if self.shoot_cooldown > 0:
            return
        gun_x = self.rect.centerx + math.cos(self.aim_angle) * 30
        gun_y = (self.rect.centery - 6) + math.sin(self.aim_angle) * 30
        self.muzzle_flash = 3

        if self.weapon_type == "SPREAD":
            for offset in [-0.22, -0.11, 0, 0.11, 0.22]:
                bullets.append(Bullet(gun_x, gun_y, self.aim_angle + offset, 15, ORANGE, False, damage=1))
            self.shoot_cooldown = 16
            sfx.play("spread")
            shells.append(ShellCasing(self.rect.centerx, self.rect.centery - 6, self.facing_right))

        elif self.weapon_type == "MACHINE GUN":
            jitter = random.uniform(-0.04, 0.04)
            bullets.append(Bullet(gun_x, gun_y, self.aim_angle + jitter, 20, YELLOW, False, damage=1))
            self.shoot_cooldown = 5
            sfx.play("mg")
            shells.append(ShellCasing(self.rect.centerx, self.rect.centery - 6, self.facing_right))

        elif self.weapon_type == "LASER":
            bullets.append(Bullet(gun_x, gun_y, self.aim_angle, 23, MAGENTA, False, damage=3, piercing=True, is_laser=True))
            self.shoot_cooldown = 14
            sfx.play("laser")

        else:
            bullets.append(Bullet(gun_x, gun_y, self.aim_angle, 18, CYAN, False, damage=1))
            self.shoot_cooldown = 9
            sfx.play("rifle")
            shells.append(ShellCasing(self.rect.centerx, self.rect.centery - 6, self.facing_right))

        flash_col = MAGENTA if self.weapon_type == "LASER" else YELLOW
        for _ in range(4):
            particles.append(Particle(gun_x, gun_y, flash_col, (2, 6), (2, 4), (5, 10), gravity=0.05, glow=True))

    def draw(self, surf, cam_x, tick):
        for ax, ay, life in self.afterimages:
            ghost = pygame.Surface((32, 54), pygame.SRCALPHA)
            pygame.draw.rect(ghost, (40, 235, 255, int(life * 14)), (4, 4, 24, 48), border_radius=5)
            surf.blit(ghost, (int(ax - cam_x), int(ay)))

        if self.invincible_timer > 0 and (self.invincible_timer // 3) % 2 == 0:
            return

        rx = int(self.rect.x - cam_x)
        ry = int(self.rect.y)

        # Player personal ambient aura on lightmap
        add_light(rx + 16, ry + 26, 150, (120, 175, 210))

        # Ground contact shadow
        if self.on_ground:
            pygame.draw.ellipse(surf, (4, 8, 14), (rx + 2, ry + 50, 28, 7))

        stride = math.sin(self.run_cycle) * 7 if self.on_ground else 5
        pygame.draw.line(surf, (35, 65, 130), (rx + 11, ry + 32), (rx + 11 - stride, ry + 52), 7)
        pygame.draw.line(surf, (50, 85, 160), (rx + 21, ry + 32), (rx + 21 + stride, ry + 52), 7)
        pygame.draw.rect(surf, STEEL_DARK, (rx + 7 - stride, ry + 48, 9, 6), border_radius=2)
        pygame.draw.rect(surf, STEEL_DARK, (rx + 17 + stride, ry + 48, 9, 6), border_radius=2)

        # Shaded tactical vest
        pygame.draw.rect(surf, (185, 200, 220), (rx + 4, ry + 15, 24, 20), border_radius=4)
        pygame.draw.rect(surf, STEEL_DARK, (rx + 6, ry + 17, 20, 14), border_radius=3)
        pygame.draw.rect(surf, CYAN, (rx + 13, ry + 21, 6, 4))
        draw_glow(surf, rx + 16, ry + 23, 12, CYAN)

        # Head + flowing red headband
        pygame.draw.rect(surf, (235, 190, 155), (rx + 7, ry, 18, 16), border_radius=4)
        pygame.draw.rect(surf, RED, (rx + 6, ry + 3, 20, 4))
        tail_dir = -1 if self.facing_right else 1
        wave = math.sin(tick * 0.25) * 4
        tail_start = (rx + (6 if self.facing_right else 26), ry + 5)
        tail_end = (tail_start[0] + tail_dir * 14, tail_start[1] + 4 + wave)
        pygame.draw.line(surf, RED, tail_start, tail_end, 3)

        # Rifle
        cx = rx + self.rect.w // 2
        cy = ry + 22
        gx = cx + math.cos(self.aim_angle) * 30
        gy = cy + math.sin(self.aim_angle) * 30
        pygame.draw.line(surf, STEEL_DARK, (cx, cy), (gx, gy), 8)
        pygame.draw.line(surf, STEEL_LIGHT, (cx, cy), (gx, gy), 3)

        if self.muzzle_flash > 0:
            flash_col = MAGENTA if self.weapon_type == "LASER" else YELLOW
            add_light(gx, gy, 190, flash_col)
            draw_glow(surf, gx, gy, 32, flash_col)
            pygame.draw.circle(surf, WHITE, (int(gx), int(gy)), 6)


# --- ENEMIES ---
class Enemy:
    def __init__(self, x, y, kind="TROOPER"):
        self.kind = kind
        self.base_y = y
        self.phase = random.uniform(0, 6.28)
        if kind == "BOSS":
            self.rect = pygame.Rect(x, y, 120, 160)
            self.max_hp = 60
        elif kind == "ALIEN_BOSS":
            self.rect = pygame.Rect(x, y, 140, 190)
            self.max_hp = 115
        elif kind == "TURRET":
            self.rect = pygame.Rect(x, y, 42, 38)
            self.max_hp = 6
        elif kind == "DRONE":
            self.rect = pygame.Rect(x, y, 40, 30)
            self.max_hp = 4
        else:
            self.rect = pygame.Rect(x, y, 34, 52)
            self.max_hp = 3

        self.hp = self.max_hp
        self.shoot_timer = random.randint(40, 90)
        self.burst_left = 0
        self.hit_flash = 0
        self.walk_cycle = 0
        self.aim_angle = math.pi
        self.alive = True

    def is_boss(self):
        return self.kind in ("BOSS", "ALIEN_BOSS")

    def update(self, player, bullets, particles, tick):
        if self.hit_flash > 0:
            self.hit_flash -= 1
        dist = player.rect.centerx - self.rect.centerx
        if abs(dist) > 820:
            return

        self.aim_angle = math.atan2(player.rect.centery - self.rect.centery, dist)

        if self.kind == "TROOPER":
            if abs(dist) > 220:
                self.rect.x += 2 if dist > 0 else -2
                self.walk_cycle += 0.25
            self.shoot_timer -= 1
            if self.shoot_timer <= 0:
                bullets.append(Bullet(self.rect.centerx, self.rect.centery, self.aim_angle, 7.5, RED, True, damage=12))
                self.shoot_timer = random.randint(70, 115)

        elif self.kind == "TURRET":
            self.shoot_timer -= 1
            if self.shoot_timer <= 0:
                bullets.append(Bullet(self.rect.centerx, self.rect.centery - 4, self.aim_angle, 8.5, ORANGE, True, damage=12))
                if self.burst_left > 0:
                    self.burst_left -= 1
                    self.shoot_timer = 12
                else:
                    self.burst_left = 1
                    self.shoot_timer = 85

        elif self.kind == "DRONE":
            self.rect.y = int(self.base_y + math.sin(tick * 0.07 + self.phase) * 32)
            if abs(dist) > 160:
                self.rect.x += 2 if dist > 0 else -2
            self.shoot_timer -= 1
            if self.shoot_timer <= 0:
                bullets.append(Bullet(self.rect.centerx, self.rect.bottom, self.aim_angle, 7.5, MAGENTA, True, damage=11))
                self.shoot_timer = random.randint(65, 100)

        elif self.kind == "BOSS":
            if self.hp < self.max_hp * 0.5 and random.random() < 0.25:
                particles.append(Particle(
                    random.randint(self.rect.left, self.rect.right),
                    random.randint(self.rect.top, self.rect.bottom),
                    ORANGE, (1, 4), (2, 5), (12, 24), glow=True
                ))
            self.shoot_timer -= 1
            if self.shoot_timer <= 0:
                spreads = [-0.28, -0.14, 0, 0.14, 0.28] if self.hp < self.max_hp * 0.5 else [-0.24, 0, 0.24]
                for sp in spreads:
                    bullets.append(Bullet(self.rect.left + 20, self.rect.centery, self.aim_angle + sp, 8, RED, True, damage=14))
                self.shoot_timer = 50

        elif self.kind == "ALIEN_BOSS":
            if self.hp < self.max_hp * 0.5 and random.random() < 0.35:
                particles.append(Particle(
                    random.randint(self.rect.left, self.rect.right),
                    random.randint(self.rect.top, self.rect.bottom),
                    MAGENTA, (1, 5), (2, 6), (14, 28), glow=True
                ))
            self.shoot_timer -= 1
            if self.shoot_timer <= 0:
                enraged = self.hp < self.max_hp * 0.5
                if (tick // 40) % 2 == 0:
                    spreads = [-0.36, -0.18, 0, 0.18, 0.36] if enraged else [-0.26, 0, 0.26]
                    for sp in spreads:
                        bullets.append(Bullet(self.rect.left + 24, self.rect.centery, self.aim_angle + sp, 8.5, MAGENTA, True, damage=15))
                else:
                    count = 10 if enraged else 7
                    for i in range(count):
                        ang = math.pi * 0.65 + (i / (count - 1)) * (math.pi * 0.7)
                        bullets.append(Bullet(self.rect.left + 24, self.rect.centery, ang, 6.8, RED, True, damage=13))
                self.shoot_timer = 38 if enraged else 48

    def draw(self, surf, cam_x, tick):
        rx = int(self.rect.x - cam_x)
        ry = int(self.rect.y)

        if self.kind == "BOSS":
            base_col = WHITE if self.hit_flash > 0 else STEEL_DARK
            pygame.draw.rect(surf, base_col, (rx, ry, self.rect.w, self.rect.h), border_radius=10)
            pygame.draw.rect(surf, STEEL_LIGHT, (rx, ry, self.rect.w, self.rect.h), 3, border_radius=10)
            for vy in range(ry + 18, ry + self.rect.h - 18, 28):
                pygame.draw.rect(surf, BLACK, (rx + 78, vy, 28, 12), border_radius=3)
            cx, cy = rx + 42, ry + self.rect.h // 2
            pulse = int(math.sin(tick * 0.15) * 5)
            add_light(cx, cy, 240 + pulse * 4, ORANGE)
            draw_glow(surf, cx, cy, 62 + pulse, RED)
            pygame.draw.circle(surf, RED, (cx, cy), 30 + pulse // 2, 3)
            pygame.draw.circle(surf, ORANGE, (cx, cy), 22 + pulse // 2)
            pygame.draw.circle(surf, YELLOW, (cx, cy), 10)

        elif self.kind == "ALIEN_BOSS":
            shell_col = WHITE if self.hit_flash > 0 else (58, 18, 52)
            pygame.draw.rect(surf, shell_col, (rx + 20, ry, self.rect.w - 20, self.rect.h), border_radius=16)
            pygame.draw.rect(surf, PURPLE, (rx + 20, ry, self.rect.w - 20, self.rect.h), 4, border_radius=16)
            for i in range(4):
                rib_y = ry + 26 + i * 44
                pygame.draw.arc(surf, (130, 40, 110), (rx - 10, rib_y - 12, 95, 36), 0.3, 2.8, 5)
            cx, cy = rx + 58, ry + self.rect.h // 2
            beat = int(abs(math.sin(tick * 0.14)) * 9)
            add_light(cx, cy, 270 + beat * 4, MAGENTA)
            draw_glow(surf, cx, cy, 78 + beat, MAGENTA)
            pygame.draw.circle(surf, PURPLE, (cx, cy), 38 + beat // 2, 4)
            pygame.draw.circle(surf, MAGENTA, (cx, cy), 28 + beat // 2)
            pygame.draw.circle(surf, WHITE, (cx, cy), 11 + beat // 4)

        elif self.kind == "TURRET":
            col = WHITE if self.hit_flash > 0 else STEEL
            pygame.draw.rect(surf, STEEL_DARK, (rx, ry + 18, self.rect.w, 20), border_radius=4)
            pygame.draw.circle(surf, col, (rx + 21, ry + 18), 15)
            pygame.draw.circle(surf, ORANGE, (rx + 21, ry + 18), 6)
            add_light(rx + 21, ry + 18, 70, ORANGE)
            draw_glow(surf, rx + 21, ry + 18, 18, ORANGE)
            bx = rx + 21 + math.cos(self.aim_angle) * 24
            by = ry + 18 + math.sin(self.aim_angle) * 24
            pygame.draw.line(surf, STEEL_LIGHT, (rx + 21, ry + 18), (bx, by), 6)

        elif self.kind == "DRONE":
            col = WHITE if self.hit_flash > 0 else (95, 30, 120)
            cx, cy = rx + self.rect.w // 2, ry + self.rect.h // 2
            add_light(cx, cy, 85, MAGENTA)
            draw_glow(surf, cx, cy, 26, MAGENTA)
            pygame.draw.ellipse(surf, col, (rx, ry + 4, self.rect.w, 22))
            pygame.draw.ellipse(surf, MAGENTA, (rx, ry + 4, self.rect.w, 22), 2)
            pygame.draw.circle(surf, YELLOW, (cx, cy), 6)
            pygame.draw.circle(surf, CYAN, (cx, ry + 28), 3)

        else:
            stride = math.sin(self.walk_cycle) * 5
            body_col = WHITE if self.hit_flash > 0 else (150, 32, 44)
            pygame.draw.line(surf, STEEL_DARK, (rx + 12, ry + 34), (rx + 12 - stride, ry + 50), 6)
            pygame.draw.line(surf, STEEL_DARK, (rx + 22, ry + 34), (rx + 22 + stride, ry + 50), 6)
            pygame.draw.rect(surf, body_col, (rx + 4, ry + 14, 26, 22), border_radius=4)
            pygame.draw.rect(surf, STEEL, (rx + 7, ry, 20, 16), border_radius=4)
            pygame.draw.rect(surf, RED, (rx + 9, ry + 5, 16, 4))
            add_light(rx + 17, ry + 7, 55, RED)
            draw_glow(surf, rx + 17, ry + 7, 14, RED)

        # Health bar
        bar_w = self.rect.w
        hp_ratio = max(0, self.hp / self.max_hp)
        pygame.draw.rect(surf, BLACK, (rx, ry - 14, bar_w, 7), border_radius=2)
        bar_col = MAGENTA if self.kind == "ALIEN_BOSS" else (RED if self.kind == "BOSS" else ORANGE)
        pygame.draw.rect(surf, bar_col, (rx + 1, ry - 13, int((bar_w - 2) * hp_ratio), 5), border_radius=2)


# --- HQ RADIO COMMS ---
class RadioComms:
    def __init__(self, stage):
        if stage == 1:
            self.messages = [
                (50, "HQ: Bill Rizer, you're on the Galuga coast. Red Falcon troops ahead. Move out!"),
                (620, "HQ: Grab that 'M' pod for rapid fire, or climb up for the Spread Gun!"),
                (1550, "HQ: Intel confirmed: the 2631 meteorite was an alien hive. Red Falcon is just a front."),
                (2250, "HQ: WARNING! Massive energy spike ahead. Destroy the Red Falcon Defense Core!")
            ]
        else:
            self.messages = [
                (50, "HQ: STAGE 2 — ALIEN LAIR! Watch out for automated turrets and bio-drones."),
                (900, "HQ: Prototype 'L' Laser pod detected ahead—its beam pierces straight through armor!"),
                (1900, "HQ: Bio-readings are off the charts. The Alien Heart is just beyond this ridge!"),
                (2500, "HQ: FINAL TARGET LOCKED! Destroy the Red Falcon Alien Heart and end the invasion!")
            ]
        self.triggered = set()
        self.current_text = ""
        self.timer = 0

    def update(self, player_x):
        for trigger_x, msg in self.messages:
            if player_x >= trigger_x and trigger_x not in self.triggered:
                self.triggered.add(trigger_x)
                self.current_text = msg
                self.timer = 240
        if self.timer > 0:
            self.timer -= 1

    def draw(self, surf):
        if self.timer > 0:
            box = pygame.Rect(50, HEIGHT - 72, WIDTH - 100, 48)
            panel = pygame.Surface((box.w, box.h), pygame.SRCALPHA)
            panel.fill((8, 16, 28, 225))
            surf.blit(panel, box.topleft)
            pygame.draw.rect(surf, CYAN, box, 2, border_radius=6)
            txt = font_small.render(self.current_text, True, WHITE)
            surf.blit(txt, (box.x + 16, box.centery - txt.get_height() // 2))


# --- LEVEL BUILDER ---
def build_level(stage):
    if stage == 1:
        level_width = 3200
        platforms = [
            pygame.Rect(0, 520, level_width, 80),
            pygame.Rect(350, 410, 180, 24),
            pygame.Rect(650, 330, 200, 24),
            pygame.Rect(1020, 420, 220, 24),
            pygame.Rect(1380, 340, 180, 24),
            pygame.Rect(1720, 420, 240, 24),
            pygame.Rect(2100, 350, 200, 24),
        ]
        enemies = [
            Enemy(520, 468, "TROOPER"),
            Enemy(720, 278, "TROOPER"),
            Enemy(950, 468, "TROOPER"),
            Enemy(1120, 368, "TROOPER"),
            Enemy(1450, 288, "TROOPER"),
            Enemy(1650, 468, "TROOPER"),
            Enemy(1820, 368, "TROOPER"),
            Enemy(2180, 298, "TROOPER"),
            Enemy(2350, 468, "TROOPER"),
            Enemy(2750, 360, "BOSS"),
        ]
        powerups = [
            PowerUp(420, 365, 'M'),
            PowerUp(730, 285, 'S'),
            PowerUp(1810, 375, 'H'),
        ]
    else:
        level_width = 3400
        platforms = [
            pygame.Rect(0, 520, level_width, 80),
            pygame.Rect(320, 420, 200, 24),
            pygame.Rect(680, 340, 210, 24),
            pygame.Rect(1050, 430, 220, 24),
            pygame.Rect(1420, 330, 200, 24),
            pygame.Rect(1800, 410, 220, 24),
            pygame.Rect(2180, 330, 210, 24),
            pygame.Rect(2560, 420, 180, 24),
        ]
        enemies = [
            Enemy(450, 382, "TURRET"),
            Enemy(650, 220, "DRONE"),
            Enemy(820, 468, "TROOPER"),
            Enemy(1140, 392, "TURRET"),
            Enemy(1280, 200, "DRONE"),
            Enemy(1500, 278, "TROOPER"),
            Enemy(1720, 210, "DRONE"),
            Enemy(1880, 372, "TURRET"),
            Enemy(2120, 468, "TROOPER"),
            Enemy(2280, 292, "TURRET"),
            Enemy(2450, 195, "DRONE"),
            Enemy(2620, 368, "TROOPER"),
            Enemy(2950, 330, "ALIEN_BOSS"),
        ]
        powerups = [
            PowerUp(760, 295, 'L'),
            PowerUp(1490, 285, 'H'),
            PowerUp(2260, 285, 'S'),
            PowerUp(2620, 375, 'H'),
        ]

    # Pre-bake procedural textures for every platform
    plat_textures = [build_platform_texture(p.w, p.h, stage) for p in platforms]
    return level_width, platforms, plat_textures, enemies, powerups


def draw_background(surf, cam_x, tick, stage, lightning_alpha):
    if stage == 1:
        surf.blit(sky_stage1, (0, 0))
        if lightning_alpha > 0:
            flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash.fill((180, 215, 255, lightning_alpha))
            surf.blit(flash, (0, 0))

        for sx, sy, phase, size in stars:
            b = int(140 + 115 * math.sin(tick * 0.04 + phase))
            pygame.draw.circle(surf, (b, b, min(255, b + 20)), (sx, sy), size)

        moon_x, moon_y = WIDTH - 150, 95
        draw_glow(surf, moon_x, moon_y, 96, (120, 170, 255))
        pygame.draw.circle(surf, (230, 240, 255), (moon_x, moon_y), 42)
        pygame.draw.circle(surf, (205, 220, 240), (moon_x - 10, moon_y - 8), 10)

        for i in range(-1, 8):
            mx = i * 320 - int(cam_x * 0.15) % 320
            pygame.draw.polygon(surf, (14, 24, 38), [(mx, 520), (mx + 160, 220), (mx + 320, 520)])
        for i in range(-1, 14):
            tx = i * 150 - int(cam_x * 0.4) % 150
            pygame.draw.rect(surf, DARK_GREEN, (tx + 24, 340, 22, 180))
            pygame.draw.circle(surf, JUNGLE_MID, (tx + 35, 330), 58)
            pygame.draw.circle(surf, JUNGLE_LIGHT, (tx + 22, 315), 32)
        ember_col = (80, 255, 160)
    else:
        surf.blit(sky_stage2, (0, 0))
        for i in range(-1, 9):
            px = i * 240 - int(cam_x * 0.2) % 240
            pygame.draw.rect(surf, (38, 12, 36), (px + 40, 0, 56, 520))
            pygame.draw.line(surf, (95, 25, 85), (px + 68, 0), (px + 68, 520), 4)
        pulse = int(abs(math.sin(tick * 0.06)) * 38)
        for i in range(-1, 10):
            ax = i * 200 - int(cam_x * 0.45) % 200
            pygame.draw.arc(surf, (65 + pulse, 18, 55), (ax, 120, 180, 440), 0, math.pi, 10)
            pygame.draw.circle(surf, (125 + pulse, 25, 95), (ax + 90, 130), 10)
        ember_col = (255, 70, 160)

    # Drifting low-lying atmospheric mist
    mist_img = mist_s1 if stage == 1 else mist_s2
    for m in mist_clouds:
        m[0] -= m[2]
        if m[0] < -260:
            m[0] = WIDTH + 40
        surf.blit(mist_img, (int(m[0]), int(m[1])))

    for e in embers:
        e[0] -= e[2]
        e[1] += math.sin(tick * 0.05 + e[0] * 0.02) * 0.4
        if e[0] < 0:
            e[0] = WIDTH
            e[1] = random.randint(120, HEIGHT - 90)
        draw_glow(surf, e[0], e[1], 8, ember_col)
        pygame.draw.circle(surf, WHITE, (int(e[0]), int(e[1])), 1)


def draw_weather(surf, stage):
    if stage == 1:
        for r in rain_drops:
            r[0] -= 3.4
            r[1] += r[2]
            if r[1] > 520 or r[0] < -20:
                if r[1] > 520 and random.random() < 0.35:
                    rain_splashes.append([r[0], 520, 6])
                r[0] = random.randint(0, WIDTH + 160)
                r[1] = random.randint(-40, 0)
            pygame.draw.line(surf, (115, 165, 215), (int(r[0]), int(r[1])), (int(r[0] - 4), int(r[1] + 13)), 1)

        for sp in rain_splashes:
            sp[2] -= 1
            pygame.draw.circle(surf, (150, 200, 235), (int(sp[0]), int(sp[1])), max(1, 7 - sp[2]), 1)
        rain_splashes[:] = [sp for sp in rain_splashes if sp[2] > 0]


# --- MAIN GAME LOOP ---
def main():
    state = "BRIEFING"
    stage = 1
    player = Player()
    level_width, platforms, plat_textures, enemies, powerups = build_level(stage)
    bullets, particles, shockwaves, shells, dmg_texts = [], [], [], [], []
    radio = RadioComms(stage)
    cam_x, shake, score, tick = 0, 0, 0, 0
    screen_flash_alpha, screen_flash_col = 0, RED
    lightning_alpha = 0

    def start_stage(new_stage, keep_weapon="RIFLE", keep_score=0):
        nonlocal stage, player, level_width, platforms, plat_textures, enemies, powerups
        nonlocal bullets, particles, shockwaves, shells, dmg_texts, radio, cam_x, shake, score, state
        stage = new_stage
        player = Player(weapon_type=keep_weapon)
        level_width, platforms, plat_textures, enemies, powerups = build_level(stage)
        bullets, particles, shockwaves, shells, dmg_texts = [], [], [], [], []
        radio = RadioComms(stage)
        cam_x, shake, score = 0, 0, keep_score
        state = "PLAYING"

    while True:
        clock.tick(60)
        tick += 1

        if stage == 1 and random.random() < 0.003:
            lightning_alpha = 110
        if lightning_alpha > 0:
            lightning_alpha = max(0, lightning_alpha - 6)
        if screen_flash_alpha > 0:
            screen_flash_alpha = max(0, screen_flash_alpha - 10)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if event.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                if event.key == pygame.K_m:
                    sfx.muted = not sfx.muted
                if event.key == pygame.K_RETURN:
                    if state in ("BRIEFING", "GAMEOVER", "VICTORY"):
                        start_stage(1, "RIFLE", 0)
                    elif state == "STAGE_CLEAR":
                        start_stage(2, player.weapon_type, score)

        if state == "BRIEFING":
            draw_background(screen, tick * 0.6, tick, 1, lightning_alpha)
            draw_weather(screen, 1)
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((6, 10, 18, 195))
            screen.blit(overlay, (0, 0))
            lines = [
                ("CONTRA: OPERATION RED FALCON", font_title, RED, 55),
                ("YEAR 2633  |  GALUGA ARCHIPELAGO", font_med, ORANGE, 120),
                ("Two years ago, a massive meteorite crashed into the Galuga Islands.", font_small, WHITE, 180),
                ("The militant Red Falcon Organization has turned it into an alien fortress.", font_small, WHITE, 210),
                ("OPERATIVE: BILL RIZER  |  2 STAGES: JUNGLE OUTPOST -> ALIEN LAIR", font_small, YELLOW, 265),
                ("WEAPONS: [M] Machine Gun  |  [S] Spread Gun  |  [L] Piercing Laser", font_small, MAGENTA, 310),
                ("CONTROLS: A/D Move | W/Space Jump | Shift Dash | Mouse Aim & Shoot", font_small, CYAN, 375),
                ("SHORTCUTS: [F11] Fullscreen Toggle  |  [M] Mute Audio  |  [ESC] Quit", font_small, STEEL_LIGHT, 405),
                ("PRESS [ENTER] TO DROP INTO GALUGA", font_med, GREEN, 475),
            ]
            for text, fnt, col, y in lines:
                r = fnt.render(text, True, col)
                screen.blit(r, (WIDTH // 2 - r.get_width() // 2, y))
            screen.blit(vignette_surf, (0, 0))
            pygame.display.flip()
            continue

        if state == "PLAYING":
            keys = pygame.key.get_pressed()
            player.update(keys, platforms, cam_x, particles, level_width)
            radio.update(player.rect.x)

            if pygame.mouse.get_pressed()[0]:
                player.shoot(bullets, particles, shells)

            target_cam = max(0, min(level_width - WIDTH, player.rect.centerx - WIDTH // 3))
            cam_x += (target_cam - cam_x) * 0.1

            for b in bullets:
                b.update(cam_x)
                b_rect = b.get_rect()
                if b.is_enemy:
                    if b_rect.colliderect(player.rect) and player.invincible_timer <= 0:
                        player.hp -= b.damage
                        player.invincible_timer = 30
                        shake = 10
                        screen_flash_alpha, screen_flash_col = 90, RED
                        b.alive = False
                        sfx.play("hurt")
                        shockwaves.append(Shockwave(player.rect.centerx, player.rect.centery, 45, RED))
                        for _ in range(12):
                            particles.append(Particle(player.rect.centerx, player.rect.centery, RED, glow=True))
                else:
                    for e in enemies:
                        if e.alive and id(e) not in b.hit_ids and b_rect.colliderect(e.rect):
                            e.hp -= b.damage
                            e.hit_flash = 3
                            b.hit_ids.add(id(e))
                            dmg_texts.append(FloatingText(b.x, b.y - 10, f"-{b.damage}", YELLOW if b.damage > 1 else WHITE))
                            if not b.piercing:
                                b.alive = False
                            sfx.play("hit")
                            for _ in range(6):
                                particles.append(Particle(b.x, b.y, b.color, (1, 5), (2, 4), (8, 16), glow=True))
                            if e.hp <= 0:
                                e.alive = False
                                score += 1500 if e.kind == "ALIEN_BOSS" else (1000 if e.kind == "BOSS" else 150)
                                shake = 22 if e.is_boss() else 7
                                if e.is_boss():
                                    screen_flash_alpha, screen_flash_col = 140, WHITE
                                sfx.play("boss_boom" if e.is_boss() else "explosion")
                                shockwaves.append(Shockwave(e.rect.centerx, e.rect.centery, 160 if e.is_boss() else 55, ORANGE))
                                for _ in range(48 if e.is_boss() else 18):
                                    particles.append(Particle(e.rect.centerx, e.rect.centery, random.choice([RED, ORANGE, YELLOW, MAGENTA]), (2, 9), (3, 7), (18, 42), glow=True))
                                if e.kind == "BOSS":
                                    sfx.play("stage_clear")
                                    state = "STAGE_CLEAR"
                                elif e.kind == "ALIEN_BOSS":
                                    sfx.play("stage_clear")
                                    state = "VICTORY"
                            if not b.piercing:
                                break

            bullets = [b for b in bullets if b.alive]

            for e in enemies:
                if e.alive:
                    e.update(player, bullets, particles, tick)
            enemies = [e for e in enemies if e.alive]

            for p in powerups:
                p.update()
                if p.alive and player.rect.colliderect(p.rect):
                    if p.kind == 'S':
                        player.weapon_type = "SPREAD"
                    elif p.kind == 'M':
                        player.weapon_type = "MACHINE GUN"
                    elif p.kind == 'L':
                        player.weapon_type = "LASER"
                    elif p.kind == 'H':
                        player.hp = min(player.max_hp, player.hp + 45)
                    sfx.play("powerup")
                    dmg_texts.append(FloatingText(p.rect.centerx, p.rect.top, f"+{p.kind}", GREEN))
                    shockwaves.append(Shockwave(p.rect.centerx, p.rect.centery, 55, PowerUp.COLORS.get(p.kind, CYAN)))
                    p.alive = False
            powerups = [p for p in powerups if p.alive]

            for pt in particles:
                pt.update()
            particles = [pt for pt in particles if pt.life > 0]

            for sw in shockwaves:
                sw.update()
            shockwaves = [sw for sw in shockwaves if sw.alive]

            for sh in shells:
                sh.update()
            shells = [sh for sh in shells if sh.life > 0]

            for dt in dmg_texts:
                dt.update()
            dmg_texts = [dt for dt in dmg_texts if dt.life > 0]

            if player.hp <= 0:
                state = "GAMEOVER"

            sx = random.randint(-shake, shake) if shake > 0 else 0
            sy = random.randint(-shake, shake) if shake > 0 else 0
            if shake > 0:
                shake -= 1

            # --- RESET 2D LIGHTMAP WITH AMBIENT DARKNESS ---
            if stage == 1:
                amb = min(230, 125 + lightning_alpha)
                lightmap.fill((amb, min(240, amb + 12), min(255, amb + 28)))
            else:
                lightmap.fill((118, 82, 130))

            # --- RENDER WORLD ---
            draw_background(screen, cam_x + sx, tick, stage, lightning_alpha)

            # Textured platforms + swaying jungle vines
            for idx, plat in enumerate(platforms):
                px = int(plat.x - cam_x + sx)
                py = int(plat.y + sy)
                if px + plat.w >= -40 and px <= WIDTH + 40:
                    screen.blit(plat_textures[idx], (px, py))
                    if stage == 1 and idx > 0:
                        for vx in range(px + 22, px + plat.w - 16, 46):
                            sway = math.sin(tick * 0.05 + vx * 0.03) * 6
                            pygame.draw.line(screen, (28, 105, 52), (vx, py + plat.h), (vx + sway, py + plat.h + 26), 2)

            for sh in shells:
                sh.draw(screen, cam_x - sx)
            for p in powerups:
                p.draw(screen, cam_x - sx)
            for e in enemies:
                e.draw(screen, cam_x - sx, tick)
            player.draw(screen, cam_x - sx, tick)
            for b in bullets:
                b.draw(screen, cam_x - sx)
            for sw in shockwaves:
                sw.draw(screen, cam_x - sx)
            for pt in particles:
                pt.draw(screen, cam_x - sx)

            # Apply Real-Time 2D Lightmap over the scene
            scaled_light = pygame.transform.smoothscale(lightmap, (WIDTH, HEIGHT))
            screen.blit(scaled_light, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

            # Render crisp foreground elements AFTER lighting
            draw_weather(screen, stage)
            for dt in dmg_texts:
                dt.draw(screen, cam_x - sx)
            screen.blit(vignette_surf, (0, 0))

            if screen_flash_alpha > 0:
                fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                fl.fill((*screen_flash_col, screen_flash_alpha))
                screen.blit(fl, (0, 0))

            # Sci-Fi HUD
            hud_bg = pygame.Surface((505, 68), pygame.SRCALPHA)
            hud_bg.fill((8, 14, 24, 200))
            screen.blit(hud_bg, (14, 14))
            pygame.draw.rect(screen, PURPLE if stage == 2 else STEEL, (14, 14, 505, 68), 2, border_radius=6)

            pygame.draw.rect(screen, BLACK, (24, 24, 204, 18), border_radius=3)
            hp_col = GREEN if player.hp > 35 else RED
            pygame.draw.rect(screen, hp_col, (26, 26, int(200 * max(0, player.hp / player.max_hp)), 14), border_radius=2)

            dash_ready = 1.0 - (player.dash_cooldown / 45.0)
            pygame.draw.rect(screen, BLACK, (240, 24, 120, 18), border_radius=3)
            pygame.draw.rect(screen, CYAN if dash_ready >= 1.0 else STEEL_LIGHT, (242, 26, int(116 * dash_ready), 14), border_radius=2)

            stage_label = "STAGE 1: JUNGLE" if stage == 1 else "STAGE 2: ALIEN LAIR"
            screen.blit(font_small.render(stage_label, True, ORANGE if stage == 1 else MAGENTA), (370, 25))
            mute_txt = " [MUTED]" if sfx.muted else ""
            screen.blit(font_small.render(f"HP:{max(0, player.hp)} | WPN:{player.weapon_type} | SCORE:{score}{mute_txt}", True, WHITE), (24, 52))

            # Boss health banner
            for e in enemies:
                if e.is_boss() and abs(player.rect.centerx - e.rect.centerx) < 800:
                    bw = 360
                    bx = WIDTH - bw - 20
                    pygame.draw.rect(screen, (10, 14, 24), (bx - 4, 18, bw + 8, 36), border_radius=5)
                    pygame.draw.rect(screen, RED if stage == 1 else MAGENTA, (bx - 4, 18, bw + 8, 36), 2, border_radius=5)
                    boss_name = "RED FALCON CORE" if stage == 1 else "ALIEN HEART"
                    screen.blit(font_small.render(boss_name, True, WHITE), (bx + 6, 20))
                    pygame.draw.rect(screen, BLACK, (bx + 6, 38, bw - 12, 10), border_radius=2)
                    pygame.draw.rect(screen, RED if stage == 1 else MAGENTA, (bx + 6, 38, int((bw - 12) * max(0, e.hp / e.max_hp)), 10), border_radius=2)
                    break

            radio.draw(screen)

            # Crosshair
            mx, my = pygame.mouse.get_pos()
            draw_glow(screen, mx, my, 14, CYAN)
            pygame.draw.circle(screen, CYAN, (mx, my), 10, 2)
            pygame.draw.line(screen, WHITE, (mx - 14, my), (mx - 6, my), 2)
            pygame.draw.line(screen, WHITE, (mx + 6, my), (mx + 14, my), 2)
            pygame.draw.line(screen, WHITE, (mx, my - 14), (mx, my - 6), 2)
            pygame.draw.line(screen, WHITE, (mx, my + 6), (mx, my + 14), 2)

        elif state == "STAGE_CLEAR":
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((6, 10, 18, 205))
            screen.blit(overlay, (0, 0))
            t1 = font_title.render("STAGE 1 CLEAR!", True, GREEN)
            t2 = font_med.render("DEFENSE CORE BREACHED — ENTERING THE ALIEN LAIR", True, MAGENTA)
            t3 = font_small.render(f"CURRENT SCORE: {score}  |  WEAPON CARRIED OVER: {player.weapon_type}", True, WHITE)
            t4 = font_med.render("PRESS [ENTER] TO BEGIN STAGE 2", True, YELLOW)
            screen.blit(t1, (WIDTH // 2 - t1.get_width() // 2, 180))
            screen.blit(t2, (WIDTH // 2 - t2.get_width() // 2, 250))
            screen.blit(t3, (WIDTH // 2 - t3.get_width() // 2, 310))
            screen.blit(t4, (WIDTH // 2 - t4.get_width() // 2, 380))

        elif state in ("GAMEOVER", "VICTORY"):
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 200))
            screen.blit(overlay, (0, 0))
            if state == "VICTORY":
                title = "RED FALCON ANNIHILATED!"
                sub = "The Alien Heart is destroyed. Galuga Island sinks into the sea—Earth is saved!"
                col = GREEN
            else:
                title = "CONTRA DOWN"
                sub = "Red Falcon's alien invasion has begun. Earth needs you back on the frontlines."
                col = RED

            t1 = font_title.render(title, True, col)
            t2 = font_small.render(sub, True, WHITE)
            t3 = font_med.render(f"FINAL SCORE: {score}   |   PRESS [ENTER] TO REDEPLOY", True, YELLOW)
            screen.blit(t1, (WIDTH // 2 - t1.get_width() // 2, HEIGHT // 2 - 70))
            screen.blit(t2, (WIDTH // 2 - t2.get_width() // 2, HEIGHT // 2 - 10))
            screen.blit(t3, (WIDTH // 2 - t3.get_width() // 2, HEIGHT // 2 + 40))

        pygame.display.flip()


if __name__ == "__main__":
    main()