import math
import random
import pygame
from settings import BLACK, WHITE, RED, ORANGE, YELLOW, CYAN, MAGENTA, PURPLE, STEEL, STEEL_DARK, STEEL_LIGHT
from entities.projectiles import Bullet
from systems.lighting import lighting
from systems.effects import Particle


class Enemy:
    is_boss = False
    score_value = 150
    boss_name = ""

    def __init__(self, x, y, w, h, max_hp):
        self.pos = pygame.Vector2(float(x), float(y))
        self.vel = pygame.Vector2(0.0, 0.0)
        self.rect = pygame.Rect(x, y, w, h)
        self.max_hp = max_hp
        self.hp = max_hp
        self.shoot_timer = random.uniform(0.7, 1.4)
        self.charge_timer = 0.0
        self.hit_flash = 0.0
        self.aim_angle = math.pi
        self.alive = True

    def apply_knockback(self, impulse_x):
        if not self.is_boss:
            self.vel.x += impulse_x

    def update(self, dt, player, bullets, particles, time_sec):
        self.hit_flash = max(0.0, self.hit_flash - dt)
        dist = player.rect.centerx - self.rect.centerx
        if abs(dist) > 860:
            return
        self.aim_angle = math.atan2(player.rect.centery - self.rect.centery, dist)
        self._behavior(dt, player, dist, bullets, particles, time_sec)

        if abs(self.vel.x) > 1.0:
            self.pos.x += self.vel.x * dt
            self.vel.x *= max(0.0, 1.0 - 8.5 * dt)
        self.rect.topleft = (round(self.pos.x), round(self.pos.y))

    def _behavior(self, dt, player, dist, bullets, particles, time_sec):
        pass

    def draw_telegraph(self, surf, ox, oy, length=180, color=YELLOW):
        if self.charge_timer > 0:
            ex = ox + math.cos(self.aim_angle) * length
            ey = oy + math.sin(self.aim_angle) * length
            pygame.draw.line(surf, color, (ox, oy), (ex, ey), 2)
            lighting.draw_glow(surf, ox, oy, 22, color)

    def draw_hp_bar(self, surf, rx, ry, color=ORANGE):
        hp_ratio = max(0.0, self.hp / self.max_hp)
        pygame.draw.rect(surf, BLACK, (rx, ry - 14, self.rect.w, 7), border_radius=2)
        pygame.draw.rect(surf, color, (rx + 1, ry - 13, int((self.rect.w - 2) * hp_ratio), 5), border_radius=2)


class Trooper(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y, 34, 52, max_hp=3)
        self.walk_cycle = 0.0

    def _behavior(self, dt, player, dist, bullets, particles, time_sec):
        if abs(dist) > 220:
            self.pos.x += (120.0 if dist > 0 else -120.0) * dt
            self.walk_cycle += 14.0 * dt
        self.shoot_timer -= dt
        if self.shoot_timer <= 0:
            bullets.append(Bullet(self.rect.centerx, self.rect.centery, self.aim_angle, 450.0, RED, True, damage=12))
            self.shoot_timer = random.uniform(1.15, 1.9)

    def draw(self, surf, cam_x, time_sec):
        rx, ry = int(self.rect.x - cam_x), int(self.rect.y)
        stride = math.sin(self.walk_cycle) * 5
        body_col = WHITE if self.hit_flash > 0 else (150, 32, 44)
        pygame.draw.line(surf, STEEL_DARK, (rx + 12, ry + 34), (rx + 12 - stride, ry + 50), 6)
        pygame.draw.line(surf, STEEL_DARK, (rx + 22, ry + 34), (rx + 22 + stride, ry + 50), 6)
        pygame.draw.rect(surf, body_col, (rx + 4, ry + 14, 26, 22), border_radius=4)
        pygame.draw.rect(surf, STEEL, (rx + 7, ry, 20, 16), border_radius=4)
        pygame.draw.rect(surf, RED, (rx + 9, ry + 5, 16, 4))
        lighting.add_light(rx + 17, ry + 7, 55, RED)
        lighting.draw_glow(surf, rx + 17, ry + 7, 14, RED)
        self.draw_hp_bar(surf, rx, ry)


class Turret(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y, 42, 38, max_hp=6)
        self.burst_left = 1

    def _behavior(self, dt, player, dist, bullets, particles, time_sec):
        if self.charge_timer > 0:
            self.charge_timer -= dt
            if self.charge_timer <= 0:
                bullets.append(Bullet(self.rect.centerx, self.rect.centery - 4, self.aim_angle, 510.0, ORANGE, True, damage=12))
                if self.burst_left > 0:
                    self.burst_left -= 1
                    self.shoot_timer = 0.20
                else:
                    self.burst_left = 1
                    self.shoot_timer = 1.4
            return
        self.shoot_timer -= dt
        if self.shoot_timer <= 0:
            self.charge_timer = 0.25

    def draw(self, surf, cam_x, time_sec):
        rx, ry = int(self.rect.x - cam_x), int(self.rect.y)
        col = WHITE if self.hit_flash > 0 else STEEL
        pygame.draw.rect(surf, STEEL_DARK, (rx, ry + 18, self.rect.w, 20), border_radius=4)
        pygame.draw.circle(surf, col, (rx + 21, ry + 18), 15)
        pygame.draw.circle(surf, YELLOW if self.charge_timer > 0 else ORANGE, (rx + 21, ry + 18), 6)
        bx = rx + 21 + math.cos(self.aim_angle) * 24
        by = ry + 18 + math.sin(self.aim_angle) * 24
        pygame.draw.line(surf, STEEL_LIGHT, (rx + 21, ry + 18), (bx, by), 6)
        self.draw_telegraph(surf, bx, by, 140, YELLOW)
        lighting.add_light(rx + 21, ry + 18, 70, ORANGE)
        self.draw_hp_bar(surf, rx, ry)


class Drone(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y, 40, 30, max_hp=4)
        self.base_y = float(y)
        self.phase = random.uniform(0, math.tau)

    def _behavior(self, dt, player, dist, bullets, particles, time_sec):
        self.pos.y = self.base_y + math.sin(time_sec * 4.2 + self.phase) * 32.0
        if abs(dist) > 160:
            self.pos.x += (120.0 if dist > 0 else -120.0) * dt
        self.shoot_timer -= dt
        if self.shoot_timer <= 0:
            bullets.append(Bullet(self.rect.centerx, self.rect.bottom, self.aim_angle, 450.0, MAGENTA, True, damage=11))
            self.shoot_timer = random.uniform(1.1, 1.65)

    def draw(self, surf, cam_x, time_sec):
        rx, ry = int(self.rect.x - cam_x), int(self.rect.y)
        col = WHITE if self.hit_flash > 0 else (95, 30, 120)
        cx, cy = rx + self.rect.w // 2, ry + self.rect.h // 2
        lighting.add_light(cx, cy, 85, MAGENTA)
        lighting.draw_glow(surf, cx, cy, 26, MAGENTA)
        pygame.draw.ellipse(surf, col, (rx, ry + 4, self.rect.w, 22))
        pygame.draw.ellipse(surf, MAGENTA, (rx, ry + 4, self.rect.w, 22), 2)
        pygame.draw.circle(surf, YELLOW, (cx, cy), 6)
        pygame.draw.circle(surf, CYAN, (cx, ry + 28), 3)
        self.draw_hp_bar(surf, rx, ry)


class DefenseCoreBoss(Enemy):
    is_boss = True
    score_value = 1000
    boss_name = "RED FALCON CORE"

    def __init__(self, x, y):
        super().__init__(x, y, 120, 160, max_hp=60)

    def _behavior(self, dt, player, dist, bullets, particles, time_sec):
        enraged = self.hp < self.max_hp * 0.5
        if enraged and random.random() < 12.0 * dt:
            particles.append(Particle(
                random.randint(self.rect.left, self.rect.right),
                random.randint(self.rect.top, self.rect.bottom),
                ORANGE, (60, 240), (2, 5), (0.2, 0.4), glow=True
            ))
        if self.charge_timer > 0:
            self.charge_timer -= dt
            if self.charge_timer <= 0:
                spreads = (-0.28, -0.14, 0, 0.14, 0.28) if enraged else (-0.24, 0, 0.24)
                for sp in spreads:
                    bullets.append(Bullet(self.rect.left + 20, self.rect.centery, self.aim_angle + sp, 480.0, RED, True, damage=14))
                self.shoot_timer = 0.85
            return
        self.shoot_timer -= dt
        if self.shoot_timer <= 0:
            self.charge_timer = 0.28

    def draw(self, surf, cam_x, time_sec):
        rx, ry = int(self.rect.x - cam_x), int(self.rect.y)
        base_col = WHITE if self.hit_flash > 0 else STEEL_DARK
        pygame.draw.rect(surf, base_col, (rx, ry, self.rect.w, self.rect.h), border_radius=10)
        pygame.draw.rect(surf, RED if self.hp < self.max_hp * 0.5 else STEEL_LIGHT, (rx, ry, self.rect.w, self.rect.h), 3, border_radius=10)
        for vy in range(ry + 18, ry + self.rect.h - 18, 28):
            pygame.draw.rect(surf, BLACK, (rx + 78, vy, 28, 12), border_radius=3)
        cx, cy = rx + 42, ry + self.rect.h // 2
        pulse = int(math.sin(time_sec * 9.0) * 5) + (8 if self.charge_timer > 0 else 0)
        lighting.add_light(cx, cy, 240 + pulse * 4, RED if self.hp < self.max_hp * 0.5 else ORANGE)
        lighting.draw_glow(surf, cx, cy, 62 + pulse, RED)
        pygame.draw.circle(surf, RED, (cx, cy), 30 + pulse // 2, 3)
        pygame.draw.circle(surf, YELLOW if self.charge_timer > 0 else ORANGE, (cx, cy), 22 + pulse // 2)
        pygame.draw.circle(surf, WHITE if self.charge_timer > 0 else YELLOW, (cx, cy), 10)
        self.draw_telegraph(surf, rx + 20, cy, 230, ORANGE)
        self.draw_hp_bar(surf, rx, ry, RED)


class AlienHeartBoss(Enemy):
    is_boss = True
    score_value = 1500
    boss_name = "ALIEN HEART"

    def __init__(self, x, y):
        super().__init__(x, y, 140, 190, max_hp=115)
        self.attack_toggle = False

    def _behavior(self, dt, player, dist, bullets, particles, time_sec):
        enraged = self.hp < self.max_hp * 0.5
        if enraged and random.random() < 16.0 * dt:
            particles.append(Particle(
                random.randint(self.rect.left, self.rect.right),
                random.randint(self.rect.top, self.rect.bottom),
                MAGENTA, (60, 280), (2, 6), (0.22, 0.45), glow=True
            ))
        if self.charge_timer > 0:
            self.charge_timer -= dt
            if self.charge_timer <= 0:
                self.attack_toggle = not self.attack_toggle
                if self.attack_toggle:
                    spreads = (-0.36, -0.18, 0, 0.18, 0.36) if enraged else (-0.26, 0, 0.26)
                    for sp in spreads:
                        bullets.append(Bullet(self.rect.left + 24, self.rect.centery, self.aim_angle + sp, 510.0, MAGENTA, True, damage=15))
                else:
                    count = 10 if enraged else 7
                    for i in range(count):
                        ang = math.pi * 0.65 + (i / (count - 1)) * (math.pi * 0.7)
                        bullets.append(Bullet(self.rect.left + 24, self.rect.centery, ang, 410.0, RED, True, damage=13))
                self.shoot_timer = 0.62 if enraged else 0.80
            return
        self.shoot_timer -= dt
        if self.shoot_timer <= 0:
            self.charge_timer = 0.25

    def draw(self, surf, cam_x, time_sec):
        rx, ry = int(self.rect.x - cam_x), int(self.rect.y)
        shell_col = WHITE if self.hit_flash > 0 else (58, 18, 52)
        pygame.draw.rect(surf, shell_col, (rx + 20, ry, self.rect.w - 20, self.rect.h), border_radius=16)
        pygame.draw.rect(surf, PURPLE, (rx + 20, ry, self.rect.w - 20, self.rect.h), 4, border_radius=16)
        for i in range(4):
            pygame.draw.arc(surf, (130, 40, 110), (rx - 10, ry + 14 + i * 44, 95, 36), 0.3, 2.8, 5)
        cx, cy = rx + 58, ry + self.rect.h // 2
        beat = int(abs(math.sin(time_sec * 8.5)) * 9) + (10 if self.charge_timer > 0 else 0)
        lighting.add_light(cx, cy, 270 + beat * 4, WHITE if self.charge_timer > 0 else MAGENTA)
        lighting.draw_glow(surf, cx, cy, 78 + beat, MAGENTA)
        pygame.draw.circle(surf, PURPLE, (cx, cy), 38 + beat // 2, 4)
        pygame.draw.circle(surf, MAGENTA, (cx, cy), 28 + beat // 2)
        pygame.draw.circle(surf, WHITE, (cx, cy), 11 + beat // 4)
        self.draw_telegraph(surf, rx + 24, cy, 240, MAGENTA)
        self.draw_hp_bar(surf, rx, ry, MAGENTA)


class DropShipBoss(Enemy):
    is_boss = True
    score_value = 2500
    boss_name = "ORBITAL DROP SHIP"

    def __init__(self, x, y):
        super().__init__(x, y, 175, 130, max_hp=155)
        self.base_y = float(y)

    def _behavior(self, dt, player, dist, bullets, particles, time_sec):
        enraged = self.hp < self.max_hp * 0.5
        self.pos.y = self.base_y + math.sin(time_sec * (3.2 if enraged else 1.8)) * 42.0
        if self.charge_timer > 0:
            self.charge_timer -= dt
            if self.charge_timer <= 0:
                for sp in (-0.34, -0.17, 0.0, 0.17, 0.34):
                    bullets.append(Bullet(self.rect.centerx, self.rect.bottom - 10, self.aim_angle + sp, 530.0, CYAN if enraged else ORANGE, True, damage=16))
                self.shoot_timer = 0.55 if enraged else 0.78
            return
        self.shoot_timer -= dt
        if self.shoot_timer <= 0:
            self.charge_timer = 0.28

    def draw(self, surf, cam_x, time_sec):
        rx, ry = int(self.rect.x - cam_x), int(self.rect.y)
        col = WHITE if self.hit_flash > 0 else STEEL_DARK
        pygame.draw.ellipse(surf, col, (rx, ry + 12, self.rect.w, self.rect.h - 24))
        pygame.draw.ellipse(surf, CYAN if self.hp < self.max_hp * 0.5 else STEEL_LIGHT, (rx, ry + 12, self.rect.w, self.rect.h - 24), 3)
        for tx in (rx + 36, rx + self.rect.w - 36):
            lighting.add_light(tx, ry + self.rect.h - 8, 120, CYAN)
            lighting.draw_glow(surf, tx, ry + self.rect.h - 8, 28, CYAN)
        self.draw_telegraph(surf, rx + self.rect.w // 2, ry + self.rect.h - 10, 260, CYAN)
        self.draw_hp_bar(surf, rx, ry, CYAN)


ENEMY_FACTORY = {
    "TROOPER": Trooper,
    "TURRET": Turret,
    "DRONE": Drone,
    "BOSS": DefenseCoreBoss,
    "ALIEN_BOSS": AlienHeartBoss,
    "DROPSHIP_BOSS": DropShipBoss,
}