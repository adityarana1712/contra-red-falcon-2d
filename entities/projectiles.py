import math
import pygame
from settings import WIDTH, HEIGHT, GROUND_Y, WHITE, RED, ORANGE, YELLOW, MAGENTA, GREEN, CYAN, STEEL_DARK, STEEL_LIGHT
from systems.lighting import lighting


class Bullet:
    def __init__(self, x, y, angle, speed, color, is_enemy=False, damage=1, piercing=False, is_laser=False):
        self.pos = pygame.Vector2(x, y)
        self.angle = angle
        self.vel = pygame.Vector2(math.cos(angle) * speed, math.sin(angle) * speed)
        self.color = color
        self.is_enemy = is_enemy
        self.damage = damage
        self.piercing = piercing
        self.is_laser = is_laser
        self.hit_ids = set()
        self.radius = 5 if is_laser else (4 if not is_enemy else 6)
        self.trail = []
        self.alive = True

    def update(self, dt, cam_x):
        self.trail.append((self.pos.x, self.pos.y))
        if len(self.trail) > (8 if self.is_laser else 6):
            self.trail.pop(0)
        self.pos += self.vel * dt
        if self.pos.x < cam_x - 120 or self.pos.x > cam_x + WIDTH + 120 or self.pos.y < -60 or self.pos.y > HEIGHT + 60:
            self.alive = False

    def get_rect(self):
        return pygame.Rect(
            round(self.pos.x - self.radius),
            round(self.pos.y - self.radius),
            self.radius * 2,
            self.radius * 2,
        )

    def draw(self, surf, cam_x):
        sx, sy = int(self.pos.x - cam_x), int(self.pos.y)
        lighting.add_light(sx, sy, 85 if self.is_laser else 65, self.color)

        if 340 < sy < GROUND_Y:
            refl_y = GROUND_Y + 4 + int((GROUND_Y - sy) * 0.25)
            lighting.draw_glow(surf, sx, refl_y, 14, self.color)

        if self.is_laser:
            ex = int(sx - math.cos(self.angle) * 38)
            ey = int(sy - math.sin(self.angle) * 38)
            lighting.draw_glow(surf, sx, sy, 26, self.color)
            pygame.draw.line(surf, self.color, (ex, ey), (sx, sy), 8)
            pygame.draw.line(surf, WHITE, (ex, ey), (sx, sy), 3)
            return

        if len(self.trail) > 1:
            pts = [(int(px - cam_x), int(py)) for px, py in self.trail] + [(sx, sy)]
            pygame.draw.lines(surf, self.color, False, pts, 3)
        lighting.draw_glow(surf, sx, sy, 20, self.color)
        pygame.draw.circle(surf, self.color, (sx, sy), self.radius + 1)
        pygame.draw.circle(surf, WHITE, (sx, sy), max(2, self.radius - 1))


class Grenade:
    def __init__(self, x, y, angle, speed=520.0):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(math.cos(angle) * speed, math.sin(angle) * speed - 180.0)
        self.radius = 6
        self.fuse = 1.15
        self.blast_radius = 135.0
        self.damage = 8
        self.alive = True
        self.exploded = False

    def update(self, dt, platforms):
        self.fuse -= dt
        prev_bottom = self.pos.y + self.radius
        self.vel.y += 1450.0 * dt
        self.pos.x += self.vel.x * dt
        self.pos.y += self.vel.y * dt

        rect = pygame.Rect(
            round(self.pos.x - self.radius),
            round(self.pos.y - self.radius),
            self.radius * 2,
            self.radius * 2,
        )
        for plat in platforms:
            if rect.colliderect(plat) and self.vel.y > 0 and prev_bottom <= plat.top + 16:
                rect.bottom = plat.top
                self.pos.y = float(rect.bottom - self.radius)
                self.vel.y *= -0.45
                self.vel.x *= 0.72

        if self.fuse <= 0:
            self.alive = False
            self.exploded = True

    def draw(self, surf, cam_x):
        sx, sy = int(self.pos.x - cam_x), int(self.pos.y)
        blink = int(self.fuse * 18) % 2 == 0
        col = YELLOW if blink else RED
        lighting.add_light(sx, sy, 95, col)
        lighting.draw_glow(surf, sx, sy, 18, col)
        pygame.draw.circle(surf, STEEL_DARK, (sx, sy), self.radius + 1)
        pygame.draw.circle(surf, col, (sx, sy), self.radius - 1)


class Crate:
    def __init__(self, x, y, drop="H"):
        self.rect = pygame.Rect(x, y, 36, 36)
        self.hp = 3
        self.drop = drop
        self.hit_flash = 0.0
        self.alive = True

    def update(self, dt):
        self.hit_flash = max(0.0, self.hit_flash - dt)

    def draw(self, surf, cam_x):
        rx, ry = int(self.rect.x - cam_x), int(self.rect.y)
        col = WHITE if self.hit_flash > 0 else (92, 68, 46)
        pygame.draw.rect(surf, STEEL_DARK, (rx, ry, self.rect.w, self.rect.h), border_radius=4)
        pygame.draw.rect(surf, col, (rx + 2, ry + 2, self.rect.w - 4, self.rect.h - 4), border_radius=3)
        pygame.draw.line(surf, STEEL_LIGHT, (rx + 4, ry + 4), (rx + self.rect.w - 4, ry + self.rect.h - 4), 2)
        pygame.draw.line(surf, STEEL_LIGHT, (rx + self.rect.w - 4, ry + 4), (rx + 4, ry + self.rect.h - 4), 2)


class PowerUp:
    COLORS = {"S": ORANGE, "M": YELLOW, "L": MAGENTA, "H": GREEN}

    def __init__(self, x, y, kind):
        self.rect = pygame.Rect(x, y, 30, 30)
        self.kind = kind
        self.bob = 0.0
        self.alive = True

    def update(self, dt):
        self.bob += 6.0 * dt

    def draw(self, surf, cam_x, font):
        draw_y = self.rect.y + math.sin(self.bob) * 6
        r = pygame.Rect(int(self.rect.x - cam_x), int(draw_y), self.rect.w, self.rect.h)
        col = self.COLORS.get(self.kind, CYAN)
        lighting.add_light(r.centerx, r.centery, 90, col)
        lighting.draw_glow(surf, r.centerx, r.centery, 32, col)
        pygame.draw.rect(surf, STEEL_DARK, r, border_radius=6)
        pygame.draw.rect(surf, col, r, 3, border_radius=6)
        txt = font.render(self.kind, True, WHITE)
        surf.blit(txt, (r.centerx - txt.get_width() // 2, r.centery - txt.get_height() // 2))