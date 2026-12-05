import math
import random
import sys
import pygame

from settings import (
    WIDTH, HEIGHT, FPS, SAMPLE_RATE, BLACK, WHITE, RED, ORANGE, YELLOW,
    CYAN, MAGENTA, PURPLE, GREEN, DARK_GREEN, JUNGLE_MID, JUNGLE_LIGHT,
    STEEL, STEEL_LIGHT
)
from entities.player import Player
from entities.weapons import WEAPONS
from entities.projectiles import PowerUp
from systems.audio import sfx
from systems.lighting import lighting
from systems.effects import Particle, Shockwave, FloatingText
from systems.level_loader import load_stage

try:
    pygame.mixer.pre_init(SAMPLE_RATE, -16, 1, 512)
except Exception:
    pass

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN | pygame.SCALED)
pygame.display.set_caption("Contra: Operation Red Falcon (HD 2D)")
clock = pygame.time.Clock()
pygame.mouse.set_visible(False)

font_title = pygame.font.SysFont("consolas", 44, bold=True)
font_med = pygame.font.SysFont("consolas", 20, bold=True)
font_small = pygame.font.SysFont("consolas", 15, bold=True)
font_dmg = pygame.font.SysFont("consolas", 14, bold=True)

# --- PRE-ALLOCATED SURFACES (ZERO PER-FRAME ALLOCATIONS) ---
overlay_surf = pygame.Surface((WIDTH, HEIGHT))
overlay_surf.fill((6, 10, 18))
overlay_surf.set_alpha(200)

flash_surf = pygame.Surface((WIDTH, HEIGHT))
hud_bg = pygame.Surface((505, 68), pygame.SRCALPHA)
hud_bg.fill((8, 14, 24, 200))

radio_panel = pygame.Surface((WIDTH - 100, 48), pygame.SRCALPHA)
radio_panel.fill((8, 16, 28, 225))

sky_stage1 = pygame.Surface((WIDTH, HEIGHT))
sky_stage2 = pygame.Surface((WIDTH, HEIGHT))
for y in range(HEIGHT):
    t = y / HEIGHT
    pygame.draw.line(sky_stage1, (int(6 + 18 * t), int(12 + 32 * t), int(28 + 42 * t)), (0, y), (WIDTH, y))
    pygame.draw.line(sky_stage2, (int(24 + 34 * t), int(5 + 10 * t), int(22 + 30 * t)), (0, y), (WIDTH, y))

mist_s1 = pygame.Surface((260, 70), pygame.SRCALPHA)
mist_s2 = pygame.Surface((260, 70), pygame.SRCALPHA)
for r in range(35, 0, -2):
    a = int(14 * (1 - r / 35))
    pygame.draw.ellipse(mist_s1, (110, 175, 200, a), (130 - r * 3.5, 35 - r, r * 7, r * 2))
    pygame.draw.ellipse(mist_s2, (190, 60, 150, a), (130 - r * 3.5, 35 - r, r * 7, r * 2))

stars = [(random.randint(0, WIDTH), random.randint(10, 240), random.uniform(0, 6.28), random.randint(1, 2)) for _ in range(75)]
embers = [[random.randint(0, WIDTH), random.randint(100, HEIGHT - 80), random.uniform(20, 70)] for _ in range(35)]
rain_drops = [[random.randint(0, WIDTH + 160), random.randint(0, HEIGHT), random.uniform(660, 980)] for _ in range(95)]
rain_splashes = []
mist_clouds = [[random.randint(-100, WIDTH), random.randint(455, 490), random.uniform(18, 48)] for _ in range(10)]


class RadioComms:
    def __init__(self, messages):
        self.messages = messages
        self.triggered = set()
        self.current_surf = None
        self.timer = 0.0

    def update(self, dt, player_x):
        for trigger_x, msg in self.messages:
            if player_x >= trigger_x and trigger_x not in self.triggered:
                self.triggered.add(trigger_x)
                self.current_surf = font_small.render(msg, True, WHITE)
                self.timer = 4.0
        self.timer = max(0.0, self.timer - dt)

    def draw(self, surf):
        if self.timer > 0 and self.current_surf:
            box = pygame.Rect(50, HEIGHT - 72, WIDTH - 100, 48)
            surf.blit(radio_panel, box.topleft)
            pygame.draw.rect(surf, CYAN, box, 2, border_radius=6)
            surf.blit(self.current_surf, (box.x + 16, box.centery - self.current_surf.get_height() // 2))


def draw_background(surf, cam_x, time_sec, dt, stage, lightning_alpha):
    if stage == 1:
        surf.blit(sky_stage1, (0, 0))
        if lightning_alpha > 0:
            flash_surf.fill((180, 215, 255))
            flash_surf.set_alpha(int(lightning_alpha))
            surf.blit(flash_surf, (0, 0))
        for sx, sy, phase, size in stars:
            b = int(140 + 115 * math.sin(time_sec * 2.4 + phase))
            pygame.draw.circle(surf, (b, b, min(255, b + 20)), (sx, sy), size)
        moon_x, moon_y = WIDTH - 150, 95
        lighting.draw_glow(surf, moon_x, moon_y, 96, (120, 170, 255))
        pygame.draw.circle(surf, (230, 240, 255), (moon_x, moon_y), 42)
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
        pulse = int(abs(math.sin(time_sec * 3.6)) * 38)
        for i in range(-1, 10):
            ax = i * 200 - int(cam_x * 0.45) % 200
            pygame.draw.arc(surf, (65 + pulse, 18, 55), (ax, 120, 180, 440), 0, math.pi, 10)
            pygame.draw.circle(surf, (125 + pulse, 25, 95), (ax + 90, 130), 10)
        ember_col = (255, 70, 160)

    mist_img = mist_s1 if stage == 1 else mist_s2
    for m in mist_clouds:
        m[0] -= m[2] * dt
        if m[0] < -260:
            m[0] = WIDTH + 40
        surf.blit(mist_img, (int(m[0]), int(m[1])))

    for e in embers:
        e[0] -= e[2] * dt
        e[1] += math.sin(time_sec * 3.0 + e[0] * 0.02) * 24.0 * dt
        if e[0] < 0:
            e[0], e[1] = WIDTH, random.randint(120, HEIGHT - 90)
        lighting.draw_glow(surf, e[0], e[1], 8, ember_col)
        pygame.draw.circle(surf, WHITE, (int(e[0]), int(e[1])), 1)


def draw_weather(surf, dt, stage):
    if stage == 1:
        for r in rain_drops:
            r[0] -= 200.0 * dt
            r[1] += r[2] * dt
            if r[1] > 520 or r[0] < -20:
                if r[1] > 520 and random.random() < 0.35:
                    rain_splashes.append([r[0], 520, 0.12])
                r[0], r[1] = random.randint(0, WIDTH + 160), random.randint(-40, 0)
            pygame.draw.line(surf, (115, 165, 215), (int(r[0]), int(r[1])), (int(r[0] - 4), int(r[1] + 13)), 1)
        for sp in rain_splashes:
            sp[2] -= dt
            rad = max(1, int((0.12 - sp[2]) * 55))
            pygame.draw.circle(surf, (150, 200, 235), (int(sp[0]), int(sp[1])), rad, 1)
        rain_splashes[:] = [sp for sp in rain_splashes if sp[2] > 0]


def main():
    state = "BRIEFING"
    stage = 1
    player = Player()
    level_width, platforms, plat_textures, enemies, powerups, radio_msgs = load_stage(stage)
    bullets, particles, shockwaves, shells, dmg_texts = [], [], [], [], []
    radio = RadioComms(radio_msgs)

    cam_x, shake, score, time_sec = 0.0, 0.0, 0, 0.0
    hitstop_timer = 0.0
    screen_flash_alpha, screen_flash_col = 0.0, RED
    lightning_alpha = 0.0

    def start_stage(new_stage, keep_weapon="RIFLE", keep_score=0):
        nonlocal stage, player, level_width, platforms, plat_textures, enemies, powerups
        nonlocal bullets, particles, shockwaves, shells, dmg_texts, radio, cam_x, shake, score, state, hitstop_timer
        stage = new_stage
        player = Player(weapon_name=keep_weapon)
        level_width, platforms, plat_textures, enemies, powerups, msgs = load_stage(stage)
        bullets, particles, shockwaves, shells, dmg_texts = [], [], [], [], []
        radio = RadioComms(msgs)
        cam_x, shake, score, hitstop_timer = 0.0, 0.0, keep_score, 0.0
        state = "PLAYING"

    while True:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)  # Clamped delta time (seconds)
        time_sec += dt

        if stage == 1 and random.random() < 0.18 * dt:
            lightning_alpha = 110.0
        lightning_alpha = max(0.0, lightning_alpha - 360.0 * dt)
        screen_flash_alpha = max(0.0, screen_flash_alpha - 550.0 * dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                elif event.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                elif event.key == pygame.K_m:
                    sfx.muted = not sfx.muted
                elif event.key in (pygame.K_w, pygame.K_SPACE) and state == "PLAYING":
                    player.queue_jump()
                elif event.key == pygame.K_RETURN:
                    if state in ("BRIEFING", "GAMEOVER", "VICTORY"):
                        start_stage(1, "RIFLE", 0)
                    elif state == "STAGE_CLEAR":
                        start_stage(2, player.weapon.name, score)

        if state == "BRIEFING":
            draw_background(screen, time_sec * 36.0, time_sec, dt, 1, lightning_alpha)
            draw_weather(screen, dt, 1)
            screen.blit(overlay_surf, (0, 0))
            lines = [
                ("CONTRA: OPERATION RED FALCON", font_title, RED, 60),
                ("YEAR 2633  |  GALUGA ARCHIPELAGO", font_med, ORANGE, 125),
                ("OPERATIVE: BILL RIZER  |  2 STAGES: JUNGLE OUTPOST -> ALIEN LAIR", font_small, YELLOW, 210),
                ("WEAPONS: [M] Machine Gun  |  [S] Spread Gun  |  [L] Piercing Laser", font_small, MAGENTA, 255),
                ("CONTROLS: A/D Move | W/Space Jump | Shift Dash | Mouse Aim & Shoot", font_small, CYAN, 330),
                ("SHORTCUTS: [F11] Fullscreen  |  [M] Mute  |  [ESC] Quit", font_small, STEEL_LIGHT, 365),
                ("PRESS [ENTER] TO DROP INTO GALUGA", font_med, GREEN, 450),
            ]
            for text, fnt, col, y in lines:
                r = fnt.render(text, True, col)
                screen.blit(r, (WIDTH // 2 - r.get_width() // 2, y))
            screen.blit(lighting.vignette, (0, 0))
            pygame.display.flip()
            continue

        if state == "PLAYING":
            # Hitstop freeze frames for heavy impacts
            if hitstop_timer > 0:
                hitstop_timer -= dt
            else:
                keys = pygame.key.get_pressed()
                player.update(dt, keys, platforms, cam_x, particles, level_width)
                radio.update(dt, player.rect.x)

                if pygame.mouse.get_pressed()[0]:
                    player.shoot(bullets, particles, shells)

                target_cam = max(0.0, min(float(level_width - WIDTH), player.rect.centerx - WIDTH / 3.0))
                cam_x += (target_cam - cam_x) * min(1.0, 6.5 * dt)

                for b in bullets:
                    b.update(dt, cam_x)
                    b_rect = b.get_rect()
                    if b.is_enemy:
                        if b_rect.colliderect(player.rect) and player.invincible_timer <= 0:
                            player.hp -= b.damage
                            player.invincible_timer = 0.50
                            shake, hitstop_timer = 10.0, 0.04
                            screen_flash_alpha, screen_flash_col = 95.0, RED
                            b.alive = False
                            sfx.play("hurt")
                            shockwaves.append(Shockwave(player.rect.centerx, player.rect.centery, 45, RED))
                            for _ in range(12):
                                particles.append(Particle(player.rect.centerx, player.rect.centery, RED, glow=True))
                    else:
                        for e in enemies:
                            if e.alive and id(e) not in b.hit_ids and b_rect.colliderect(e.rect):
                                e.hp -= b.damage
                                e.hit_flash = 0.06
                                b.hit_ids.add(id(e))
                                dmg_texts.append(FloatingText(b.pos.x, b.pos.y - 10, f"-{b.damage}", YELLOW if b.damage > 1 else WHITE, font_dmg))
                                if not b.piercing:
                                    b.alive = False
                                if b.is_laser and e.is_boss:
                                    hitstop_timer = 0.025
                                sfx.play("hit")
                                for _ in range(6):
                                    particles.append(Particle(b.pos.x, b.pos.y, b.color, (60, 280), (2, 4), (0.12, 0.25), glow=True))
                                if e.hp <= 0:
                                    e.alive = False
                                    score += e.score_value
                                    shake = 22.0 if e.is_boss else 7.0
                                    if e.is_boss:
                                        hitstop_timer = 0.08
                                        screen_flash_alpha, screen_flash_col = 140.0, WHITE
                                    sfx.play("boss_boom" if e.is_boss else "explosion")
                                    shockwaves.append(Shockwave(e.rect.centerx, e.rect.centery, 160 if e.is_boss else 55, ORANGE))
                                    for _ in range(48 if e.is_boss else 18):
                                        particles.append(Particle(e.rect.centerx, e.rect.centery, random.choice([RED, ORANGE, YELLOW, MAGENTA]), glow=True))
                                    if e.is_boss:
                                        sfx.play("stage_clear")
                                        state = "STAGE_CLEAR" if stage == 1 else "VICTORY"
                                if not b.piercing:
                                    break

                bullets = [b for b in bullets if b.alive]
                for e in enemies:
                    if e.alive:
                        e.update(dt, player, bullets, particles, time_sec)
                enemies = [e for e in enemies if e.alive]

                for p in powerups:
                    p.update(dt)
                    if p.alive and player.rect.colliderect(p.rect):
                        if p.kind == "S":
                            player.weapon = WEAPONS["SPREAD"]
                        elif p.kind == "M":
                            player.weapon = WEAPONS["MACHINE GUN"]
                        elif p.kind == "L":
                            player.weapon = WEAPONS["LASER"]
                        elif p.kind == "H":
                            player.hp = min(player.max_hp, player.hp + 45)
                        sfx.play("powerup")
                        dmg_texts.append(FloatingText(p.rect.centerx, p.rect.top, f"+{p.kind}", GREEN, font_dmg))
                        shockwaves.append(Shockwave(p.rect.centerx, p.rect.centery, 55, PowerUp.COLORS.get(p.kind, CYAN)))
                        p.alive = False
                powerups = [p for p in powerups if p.alive]

                for pt in particles:
                    pt.update(dt)
                particles = [pt for pt in particles if pt.life > 0]
                for sw in shockwaves:
                    sw.update(dt)
                shockwaves = [sw for sw in shockwaves if sw.alive]
                for sh in shells:
                    sh.update(dt)
                shells = [sh for sh in shells if sh.life > 0]
                for d_txt in dmg_texts:
                    d_txt.update(dt)
                dmg_texts = [d_txt for d_txt in dmg_texts if d_txt.life > 0]

                if player.hp <= 0:
                    state = "GAMEOVER"

            sx = random.randint(-int(shake), int(shake)) if shake >= 1 else 0
            sy = random.randint(-int(shake), int(shake)) if shake >= 1 else 0
            shake = max(0.0, shake - 45.0 * dt)

            # --- RENDER ---
            lighting.reset(stage, lightning_alpha)
            draw_background(screen, cam_x + sx, time_sec, dt, stage, lightning_alpha)

            for idx, plat in enumerate(platforms):
                px, py = int(plat.x - cam_x + sx), int(plat.y + sy)
                if px + plat.w >= -40 and px <= WIDTH + 40:
                    screen.blit(plat_textures[idx], (px, py))
                    if stage == 1 and idx > 0:
                        for vx in range(px + 22, px + plat.w - 16, 46):
                            sway = math.sin(time_sec * 3.0 + vx * 0.03) * 6
                            pygame.draw.line(screen, (28, 105, 52), (vx, py + plat.h), (vx + sway, py + plat.h + 26), 2)

            for sh in shells:
                sh.draw(screen, cam_x - sx)
            for p in powerups:
                p.draw(screen, cam_x - sx, font_med)
            for e in enemies:
                e.draw(screen, cam_x - sx, time_sec)
            player.draw(screen, cam_x - sx, time_sec)
            for b in bullets:
                b.draw(screen, cam_x - sx)
            for sw in shockwaves:
                sw.draw(screen, cam_x - sx)
            for pt in particles:
                pt.draw(screen, cam_x - sx)

            lighting.apply(screen)
            draw_weather(screen, dt, stage)
            for d_txt in dmg_texts:
                d_txt.draw(screen, cam_x - sx)
            screen.blit(lighting.vignette, (0, 0))

            if screen_flash_alpha > 0:
                flash_surf.fill(screen_flash_col)
                flash_surf.set_alpha(int(screen_flash_alpha))
                screen.blit(flash_surf, (0, 0))

            # HUD
            screen.blit(hud_bg, (14, 14))
            pygame.draw.rect(screen, PURPLE if stage == 2 else STEEL, (14, 14, 505, 68), 2, border_radius=6)
            pygame.draw.rect(screen, BLACK, (24, 24, 204, 18), border_radius=3)
            pygame.draw.rect(screen, GREEN if player.hp > 35 else RED, (26, 26, int(200 * max(0, player.hp / player.max_hp)), 14), border_radius=2)

            dash_ready = 1.0 - (player.dash_cooldown / 0.75)
            pygame.draw.rect(screen, BLACK, (240, 24, 120, 18), border_radius=3)
            pygame.draw.rect(screen, CYAN if dash_ready >= 1.0 else STEEL_LIGHT, (242, 26, int(116 * dash_ready), 14), border_radius=2)

            stage_label = "STAGE 1: JUNGLE" if stage == 1 else "STAGE 2: ALIEN LAIR"
            screen.blit(font_small.render(stage_label, True, ORANGE if stage == 1 else MAGENTA), (370, 25))
            mute_txt = " [MUTED]" if sfx.muted else ""
            screen.blit(font_small.render(f"HP:{max(0, player.hp)} | WPN:{player.weapon.name} | SCORE:{score}{mute_txt}", True, WHITE), (24, 52))

            for e in enemies:
                if e.is_boss and abs(player.rect.centerx - e.rect.centerx) < 820:
                    bw, bx = 360, WIDTH - 380
                    pygame.draw.rect(screen, (10, 14, 24), (bx - 4, 18, bw + 8, 36), border_radius=5)
                    pygame.draw.rect(screen, RED if stage == 1 else MAGENTA, (bx - 4, 18, bw + 8, 36), 2, border_radius=5)
                    screen.blit(font_small.render(e.boss_name, True, WHITE), (bx + 6, 20))
                    pygame.draw.rect(screen, BLACK, (bx + 6, 38, bw - 12, 10), border_radius=2)
                    pygame.draw.rect(screen, RED if stage == 1 else MAGENTA, (bx + 6, 38, int((bw - 12) * max(0, e.hp / e.max_hp)), 10), border_radius=2)
                    break

            radio.draw(screen)

            mx, my = pygame.mouse.get_pos()
            lighting.draw_glow(screen, mx, my, 14, CYAN)
            pygame.draw.circle(screen, CYAN, (mx, my), 10, 2)
            pygame.draw.line(screen, WHITE, (mx - 14, my), (mx - 6, my), 2)
            pygame.draw.line(screen, WHITE, (mx + 6, my), (mx + 14, my), 2)
            pygame.draw.line(screen, WHITE, (mx, my - 14), (mx, my - 6), 2)
            pygame.draw.line(screen, WHITE, (mx, my + 6), (mx, my + 14), 2)

        elif state == "STAGE_CLEAR":
            screen.blit(overlay_surf, (0, 0))
            for txt, fnt, col, y in [
                ("STAGE 1 CLEAR!", font_title, GREEN, 180),
                ("DEFENSE CORE BREACHED — ENTERING THE ALIEN LAIR", font_med, MAGENTA, 250),
                (f"CURRENT SCORE: {score}  |  WEAPON CARRIED OVER: {player.weapon.name}", font_small, WHITE, 310),
                ("PRESS [ENTER] TO BEGIN STAGE 2", font_med, YELLOW, 380),
            ]:
                r = fnt.render(txt, True, col)
                screen.blit(r, (WIDTH // 2 - r.get_width() // 2, y))

        elif state in ("GAMEOVER", "VICTORY"):
            screen.blit(overlay_surf, (0, 0))
            title = "RED FALCON ANNIHILATED!" if state == "VICTORY" else "CONTRA DOWN"
            sub = "The Alien Heart is destroyed. Earth is saved!" if state == "VICTORY" else "Red Falcon's alien invasion has begun."
            for txt, fnt, col, y in [
                (title, font_title, GREEN if state == "VICTORY" else RED, HEIGHT // 2 - 70),
                (sub, font_small, WHITE, HEIGHT // 2 - 10),
                (f"FINAL SCORE: {score}   |   PRESS [ENTER] TO REDEPLOY", font_med, YELLOW, HEIGHT // 2 + 40),
            ]:
                r = fnt.render(txt, True, col)
                screen.blit(r, (WIDTH // 2 - r.get_width() // 2, y))

        pygame.display.flip()


if __name__ == "__main__":
    main()