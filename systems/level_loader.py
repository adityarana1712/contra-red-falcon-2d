import json
import math
import os
import random
import pygame
from settings import MAGENTA
from entities.enemies import ENEMY_FACTORY
from entities.projectiles import PowerUp


def build_platform_texture(w, h, stage):
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    if stage == 1:
        pygame.draw.rect(surf, (24, 30, 38), (0, 0, w, h), border_radius=4)
        pygame.draw.rect(surf, (44, 54, 68), (0, 6, w, h - 10))
        for _ in range((w * h) // 28):
            nx, ny = random.randint(2, w - 3), random.randint(6, h - 4)
            s = random.randint(-14, 16)
            surf.set_at((nx, ny), (max(0, min(255, 48 + s)), max(0, min(255, 58 + s)), max(0, min(255, 72 + s))))
        for px in range(0, w, 48):
            pygame.draw.line(surf, (20, 26, 34), (px, 6), (px, h - 2), 2)
            if px + 10 < w:
                pygame.draw.circle(surf, (110, 128, 148), (px + 10, 14), 2)
        pygame.draw.rect(surf, (32, 130, 68), (0, 0, w, 7), border_radius=2)
        pygame.draw.rect(surf, (75, 220, 120), (0, 0, w, 3), border_radius=2)
        for gx in range(4, w - 4, 7):
            pygame.draw.line(surf, (45, 175, 90), (gx, 6), (gx + random.randint(-2, 2), 6 + random.randint(3, 7)), 2)
    else:
        pygame.draw.rect(surf, (26, 10, 30), (0, 0, w, h), border_radius=4)
        pygame.draw.rect(surf, (48, 20, 56), (0, 6, w, h - 10))
        for _ in range((w * h) // 26):
            nx, ny = random.randint(2, w - 3), random.randint(6, h - 4)
            s = random.randint(-12, 18)
            surf.set_at((nx, ny), (max(0, min(255, 55 + s)), max(0, min(255, 22 + s // 2)), max(0, min(255, 65 + s))))
        for px in range(12, w - 12, 40):
            pygame.draw.arc(surf, (92, 34, 104), (px - 12, 6, 24, max(12, h - 10)), 0, math.pi, 2)
        pygame.draw.rect(surf, (125, 38, 185), (0, 0, w, 6), border_radius=2)
        pygame.draw.rect(surf, MAGENTA, (0, 0, w, 2), border_radius=2)
    return surf


def load_stage(stage_num):
    path = os.path.join("levels", f"stage{stage_num}.json")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    platforms = [pygame.Rect(*p) for p in data["platforms"]]
    plat_textures = [build_platform_texture(p.w, p.h, stage_num) for p in platforms]
    enemies = [ENEMY_FACTORY[e["kind"]](e["x"], e["y"]) for e in data["enemies"]]
    powerups = [PowerUp(p["x"], p["y"], p["kind"]) for p in data["powerups"]]
    radio_msgs = [(m["x"], m["text"]) for m in data["radio"]]

    return data["level_width"], platforms, plat_textures, enemies, powerups, radio_msgs