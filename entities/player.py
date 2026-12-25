import math
import random
import pygame
from settings import CYAN, RED, YELLOW, MAGENTA, WHITE, STEEL_DARK, STEEL_LIGHT
from entities.weapons import WEAPONS
from entities.projectiles import Bullet, Grenade
from systems.audio import sfx
from systems.lighting import lighting
from systems.effects import Particle, ShellCasing


class Player:
    def __init__(self, weapon_name="RIFLE"):
        self.pos = pygame.Vector2(120.0, 350.0)
        self.vel = pygame.Vector2(0.0, 0.0)
        self.rect = pygame.Rect(120, 350, 32, 54)

        self.speed = 340.0         # px/sec
        self.jump_power = -660.0   # px/sec
        self.gravity = 1950.0      # px/sec^2
        self.on_ground = False
        self.facing_right = True

        

        # Game Feel: Coyote Time & Jump Buffering (seconds)
        self.coyote_timer = 0.0
        self.jump_buffer_timer = 0.0

        self.max_hp = 100
        self.hp = 100
        self.invincible_timer = 0.0
        self.run_cycle = 0.0
        self.muzzle_flash = 0.0

        # Dash + Pre-allocated ghost surface (zero per-frame allocation)
        self.dash_timer = 0.0
        self.dash_cooldown = 0.0
        self.afterimages = []
        self._ghost_surf = pygame.Surface((32, 54), pygame.SRCALPHA)
        pygame.draw.rect(self._ghost_surf, (40, 235, 255, 255), (4, 4, 24, 48), border_radius=5)

        self.shoot_cooldown = 0.0
        self.weapon = WEAPONS[weapon_name]
        self.aim_angle = 0.0

        # Grenade
        self.grenade_cooldown = 0.0
        self.grenade_max_cooldown = 4.5

    def throw_grenade(self, grenades):
        if self.grenade_cooldown > 0:
            return False
        gx = self.rect.centerx + math.cos(self.aim_angle) * 24
        gy = (self.rect.centery - 10) + math.sin(self.aim_angle) * 24
        grenades.append(Grenade(gx, gy, self.aim_angle))
        self.grenade_cooldown = self.grenade_max_cooldown
        sfx.play("dash")
        return True
    
    def queue_jump(self):
        self.jump_buffer_timer = 0.11  # 110ms jump buffer

    def update(self, dt, keys, platforms, cam_x, particles, level_width):
        move = (1 if keys[pygame.K_d] else 0) - (1 if keys[pygame.K_a] else 0)
        self.grenade_cooldown = max(0.0, self.grenade_cooldown - dt)

        # Dash trigger
        if keys[pygame.K_LSHIFT] and self.dash_cooldown <= 0 and move != 0:
            self.dash_timer = 0.16
            self.dash_cooldown = 0.75
            self.invincible_timer = max(self.invincible_timer, 0.22)
            sfx.play("dash")
            for _ in range(10):
                particles.append(Particle(self.rect.centerx, self.rect.centery, CYAN, (60, 280), (2, 5), (0.16, 0.35), glow=True))

        if self.dash_timer > 0:
            self.vel.x = (1 if self.facing_right else -1) * 840.0
            self.vel.y = 0.0
            self.dash_timer -= dt
            self.afterimages.append([self.pos.x, self.pos.y, 0.20])
        else:
            self.vel.x = move * self.speed
            self.vel.y += self.gravity * dt

        for img in self.afterimages:
            img[2] -= dt
        self.afterimages = [img for img in self.afterimages if img[2] > 0]

        # Timers
        self.dash_cooldown = max(0.0, self.dash_cooldown - dt)
        self.invincible_timer = max(0.0, self.invincible_timer - dt)
        self.shoot_cooldown = max(0.0, self.shoot_cooldown - dt)
        self.muzzle_flash = max(0.0, self.muzzle_flash - dt)
        self.coyote_timer = max(0.0, self.coyote_timer - dt)
        self.jump_buffer_timer = max(0.0, self.jump_buffer_timer - dt)

        # Execute jump if buffered and within coyote window
        if self.jump_buffer_timer > 0 and self.coyote_timer > 0:
            self.vel.y = self.jump_power
            self.on_ground = False
            self.coyote_timer = 0.0
            self.jump_buffer_timer = 0.0
            for _ in range(6):
                particles.append(Particle(self.rect.centerx, self.rect.bottom, STEEL_LIGHT, (40, 160), (2, 4), (0.15, 0.3)))

        # Sub-pixel X movement
        self.pos.x = max(0.0, min(float(level_width - self.rect.w), self.pos.x + self.vel.x * dt))
        self.rect.x = round(self.pos.x)

        # Sub-pixel Y movement & one-way platform landing
        prev_bottom = self.rect.bottom
        self.pos.y += self.vel.y * dt
        self.rect.y = round(self.pos.y)

        self.on_ground = False
        for plat in platforms:
            if self.rect.colliderect(plat) and self.vel.y >= 0 and prev_bottom <= plat.top + 14:
                self.rect.bottom = plat.top
                self.pos.y = float(self.rect.y)
                self.vel.y = 0.0
                self.on_ground = True
                self.coyote_timer = 0.10  # 100ms coyote grace period

        self.run_cycle = (self.run_cycle + 18.0 * dt) if (move != 0 and self.on_ground) else 0.0

        mx, my = pygame.mouse.get_pos()
        dx = (mx + cam_x) - self.rect.centerx
        dy = my - (self.rect.centery - 6)
        self.aim_angle = math.atan2(dy, dx)
        self.facing_right = dx >= 0

    def shoot(self, bullets, particles, shells):
        if self.shoot_cooldown > 0:
            return
        w = self.weapon
        gun_x = self.rect.centerx + math.cos(self.aim_angle) * 30
        gun_y = (self.rect.centery - 6) + math.sin(self.aim_angle) * 30
        self.muzzle_flash = 0.05
        self.shoot_cooldown = w.fire_rate

        for offset in w.spread_angles:
            ang = self.aim_angle + offset + (random.uniform(-w.jitter, w.jitter) if w.jitter else 0.0)
            bullets.append(Bullet(gun_x, gun_y, ang, w.speed, w.color, False, w.damage, w.piercing, w.is_laser))

        sfx.play(w.sound_key)
        if w.ejects_shell:
            shells.append(ShellCasing(self.rect.centerx, self.rect.centery - 6, self.facing_right))

        flash_col = MAGENTA if w.is_laser else YELLOW
        for _ in range(4):
            particles.append(Particle(gun_x, gun_y, flash_col, (100, 320), (2, 4), (0.08, 0.16), gravity=150.0, glow=True))

    def draw(self, surf, cam_x, time_sec):
        for ax, ay, life in self.afterimages:
            self._ghost_surf.set_alpha(int(170 * (life / 0.20)))
            surf.blit(self._ghost_surf, (int(ax - cam_x), int(ay)))

        if self.invincible_timer > 0 and int(self.invincible_timer * 20) % 2 == 0:
            return

        rx, ry = int(self.rect.x - cam_x), int(self.rect.y)
        lighting.add_light(rx + 16, ry + 26, 150, (120, 175, 210))

        if self.on_ground:
            pygame.draw.ellipse(surf, (4, 8, 14), (rx + 2, ry + 50, 28, 7))

        stride = math.sin(self.run_cycle) * 7 if self.on_ground else 5
        pygame.draw.line(surf, (35, 65, 130), (rx + 11, ry + 32), (rx + 11 - stride, ry + 52), 7)
        pygame.draw.line(surf, (50, 85, 160), (rx + 21, ry + 32), (rx + 21 + stride, ry + 52), 7)
        pygame.draw.rect(surf, STEEL_DARK, (rx + 7 - stride, ry + 48, 9, 6), border_radius=2)
        pygame.draw.rect(surf, STEEL_DARK, (rx + 17 + stride, ry + 48, 9, 6), border_radius=2)

        pygame.draw.rect(surf, (185, 200, 220), (rx + 4, ry + 15, 24, 20), border_radius=4)
        pygame.draw.rect(surf, STEEL_DARK, (rx + 6, ry + 17, 20, 14), border_radius=3)
        pygame.draw.rect(surf, CYAN, (rx + 13, ry + 21, 6, 4))
        lighting.draw_glow(surf, rx + 16, ry + 23, 12, CYAN)

        pygame.draw.rect(surf, (235, 190, 155), (rx + 7, ry, 18, 16), border_radius=4)
        pygame.draw.rect(surf, RED, (rx + 6, ry + 3, 20, 4))
        tail_dir = -1 if self.facing_right else 1
        wave = math.sin(time_sec * 14.0) * 4
        tail_start = (rx + (6 if self.facing_right else 26), ry + 5)
        pygame.draw.line(surf, RED, tail_start, (tail_start[0] + tail_dir * 14, tail_start[1] + 4 + wave), 3)

        cx, cy = rx + self.rect.w // 2, ry + 22
        gx = cx + math.cos(self.aim_angle) * 30
        gy = cy + math.sin(self.aim_angle) * 30
        pygame.draw.line(surf, STEEL_DARK, (cx, cy), (gx, gy), 8)
        pygame.draw.line(surf, STEEL_LIGHT, (cx, cy), (gx, gy), 3)

        if self.muzzle_flash > 0:
            flash_col = MAGENTA if self.weapon.is_laser else YELLOW
            lighting.add_light(gx, gy, 190, flash_col)
            lighting.draw_glow(surf, gx, gy, 32, flash_col)
            pygame.draw.circle(surf, WHITE, (int(gx), int(gy)), 6)