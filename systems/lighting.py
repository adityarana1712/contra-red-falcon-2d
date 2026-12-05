import pygame
from settings import WIDTH, HEIGHT


class LightingSystem:
    def __init__(self, scale=4):
        self.scale = scale
        self.lightmap = pygame.Surface((WIDTH // scale, HEIGHT // scale))
        self.glow_cache = {}
        self.light_cache = {}

        # Pre-allocated vignette (zero per-frame allocation)
        self.vignette = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for i in range(44):
            alpha = int((44 - i) * 2.5)
            pygame.draw.rect(
                self.vignette, (0, 0, 0, alpha),
                (i * 3, i * 2, WIDTH - i * 6, HEIGHT - i * 4), 4
            )

    def reset(self, stage, lightning_alpha=0):
        if stage == 1:
            amb = min(230, int(125 + lightning_alpha))
            self.lightmap.fill((amb, min(240, amb + 12), min(255, amb + 28)))
        else:
            self.lightmap.fill((118, 82, 130))

    def draw_glow(self, surf, x, y, radius, color):
        radius = max(4, int(radius))
        key = (radius, color)
        if key not in self.glow_cache:
            g = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            for r in range(radius, 0, -2):
                alpha = int(46 * (1 - r / radius) ** 1.5)
                pygame.draw.circle(g, (*color, alpha), (radius, radius), r)
            self.glow_cache[key] = g
        surf.blit(self.glow_cache[key], (int(x - radius), int(y - radius)), special_flags=pygame.BLEND_RGBA_ADD)

    def add_light(self, x, y, radius, color):
        lr = max(4, int(radius // self.scale))
        key = (lr, color)
        if key not in self.light_cache:
            s = pygame.Surface((lr * 2, lr * 2))
            s.fill((0, 0, 0))
            for r in range(lr, 0, -1):
                t = (1.0 - r / lr) ** 1.6
                c = (int(color[0] * t), int(color[1] * t), int(color[2] * t))
                pygame.draw.circle(s, c, (lr, lr), r)
            self.light_cache[key] = s
        lx = int(x / self.scale) - lr
        ly = int(y / self.scale) - lr
        self.lightmap.blit(self.light_cache[key], (lx, ly), special_flags=pygame.BLEND_RGB_ADD)

    def apply(self, screen):
        scaled = pygame.transform.smoothscale(self.lightmap, (WIDTH, HEIGHT))
        screen.blit(scaled, (0, 0), special_flags=pygame.BLEND_RGB_MULT)


lighting = LightingSystem()