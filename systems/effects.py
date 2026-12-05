import math
import random
import pygame
from settings import YELLOW, WHITE
from systems.lighting import lighting


class Particle:
    def __init__(self, x, y, color, speed_range=(120, 420), size_range=(2, 6), life_range=(0.25, 0.55), gravity=650.0, glow=False):
        self.pos = pygame.Vector2(x, y)
        angle = random.uniform(0, math.tau)
        speed = random.uniform(*speed_range)
        self.vel = pygame.Vector2(math.cos(angle) * speed, math.sin(angle) * speed)
        self.color = color
        self.size = random.randint(*size_range)
        self.max_life = random.uniform(*life_range)
        self.life = self.max_life
        self.gravity = gravity
        self.glow = glow

    def update(self, dt):
        self.pos += self.vel * dt
        self.vel.y += self.gravity * dt
        self.vel.x *= max(0.0, 1.0 - 1.2 * dt)
        self.life -= dt

    def draw(self, surf, cam_x):
        if self.life > 0:
            sx, sy = int(self.pos.x - cam_x), int(self.pos.y)
            radius = max(1, int(self.size * (self.life / self.max_life)))
            if self.glow and radius >= 2:
                lighting.draw_glow(surf, sx, sy, radius * 3, self.color)
            pygame.draw.circle(surf, self.color, (sx, sy), radius)


class Shockwave:
    """Zero per-frame Surface allocation: draws crisp expanding rings directly."""
    def __init__(self, x, y, max_radius, color):
        self.pos = pygame.Vector2(x, y)
        self.radius = 6.0
        self.max_radius = float(max_radius)
        self.color = color
        self.alive = True

    def update(self, dt):
        self.radius += ((self.max_radius - self.radius) * 8.0 + 120.0) * dt
        if self.radius >= self.max_radius:
            self.alive = False

    def draw(self, surf, cam_x):
        if self.alive:
            sx, sy = int(self.pos.x - cam_x), int(self.pos.y)
            ratio = max(0.0, 1.0 - self.radius / self.max_radius)
            width = max(1, int(4 * ratio))
            col = tuple(int(c * (0.4 + 0.6 * ratio)) for c in self.color)
            pygame.draw.circle(surf, col, (sx, sy), int(self.radius), width)
            lighting.add_light(sx, sy, int(self.radius * 1.5), self.color)


class ShellCasing:
    def __init__(self, x, y, facing_right):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(
            (-1 if facing_right else 1) * random.uniform(110, 260),
            random.uniform(-260, -120),
        )
        self.life = 0.75

    def update(self, dt):
        self.pos += self.vel * dt
        self.vel.y += 1200.0 * dt
        if self.pos.y > 518:
            self.pos.y = 518
            self.vel.y *= -0.4
            self.vel.x *= 0.7
        self.life -= dt

    def draw(self, surf, cam_x):
        pygame.draw.rect(surf, YELLOW, (int(self.pos.x - cam_x), int(self.pos.y), 4, 2))


class FloatingText:
    def __init__(self, x, y, text, color, font):
        self.pos = pygame.Vector2(x + random.randint(-10, 10), y)
        self.surf = font.render(text, True, color)  # Rendered once, not per frame
        self.life = 0.48
        self.max_life = 0.48

    def update(self, dt):
        self.pos.y -= 72.0 * dt
        self.life -= dt

    def draw(self, surf, cam_x):
        if self.life > 0:
            self.surf.set_alpha(int(255 * (self.life / self.max_life)))
            surf.blit(self.surf, (int(self.pos.x - cam_x), int(self.pos.y)))