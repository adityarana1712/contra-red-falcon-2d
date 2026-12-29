import math
import random
import sys
import pygame

from settings import (
    WIDTH, HEIGHT, FPS, SAMPLE_RATE, GROUND_Y, BLACK, WHITE, RED, ORANGE, YELLOW,
    CYAN, MAGENTA, PURPLE, GREEN, DARK_GREEN, JUNGLE_MID, JUNGLE_LIGHT,
    STEEL, STEEL_LIGHT
)
from entities.player import Player
from entities.weapons import WEAPONS, SLOT_TO_WEAPON
from entities.projectiles import PowerUp
from systems.audio import sfx
from systems.lighting import lighting
from systems.effects import Particle, Shockwave, FloatingText
from systems.level_loader import load_stage
from systems.save_system import load_stats, record_run

try:
    pygame.mixer.pre_init(SAMPLE_RATE, -16, 1, 512)
except Exception:
    pass

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN | pygame.SCALED)
pygame.display.set_caption("Contra: Operation Red Falcon (HD 2D) — Build 2.2")
clock = pygame.time.Clock()
pygame.mouse.set_visible(False)

font_title = pygame.font.SysFont("consolas", 44, bold=True)
font_med = pygame.font.SysFont("consolas", 20, bold=True)
font_small = pygame.font.SysFont("consolas", 15, bold=True)
font_dmg = pygame.font.SysFont("consolas", 14, bold=True)

overlay_surf = pygame.Surface((WIDTH, HEIGHT))
overlay_surf.fill((6, 10, 18))
overlay_surf.set_alpha(200)

flash_surf = pygame.Surface((WIDTH, HEIGHT))
hud_bg = pygame.Surface((545, 78), pygame.SRCALPHA)
hud_bg.fill((8, 14, 24, 200))

radio_panel = pygame.Surface((WIDTH - 100, 48), pygame.SRCALPHA)
radio_panel.fill((8, 16, 28, 225))

sky_stage1 = pygame.Surface((WIDTH, HEIGHT))
sky_stage2 = pygame.Surface((WIDTH, HEIGHT))
sky_stage3 = pygame.Surface((WIDTH, HEIGHT))
for y in range(HEIGHT):
    t = y / HEIGHT
    pygame.draw.line(sky_stage1, (int(6 + 18 * t), int(12 + 32 * t), int(28 + 42 * t)), (0, y), (WIDTH, y))
    pygame.draw.line(sky_stage2, (int(24 + 34 * t), int(5 + 10 * t), int(22 + 30 * t)), (0, y), (WIDTH, y))
    pygame.draw.line(sky_stage3, (int(6 + 12 * t), int(16 + 24 * t), int(34 + 46 * t)), (0, y), (WIDTH, y))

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
        lighting.draw_glow(surf, WIDTH - 150, 95, 96, (120, 170, 255))
        pygame.draw.circle(surf, (230, 240, 255), (WIDTH - 150, 95), 42)
        for i in range(-1, 8):
            mx = i * 320 - int(cam_x * 0.15) % 320
            pygame.draw.polygon(surf, (14, 24, 38), [(mx, GROUND_Y), (mx + 160, 220), (mx + 320, GROUND_Y)])
        for i in range(-1, 14):
            tx = i * 150 - int(cam_x * 0.4) % 150
            pygame.draw.rect(surf, DARK_GREEN, (tx + 24, 340, 22, 180))
            pygame.draw.circle(surf, JUNGLE_MID, (tx + 35, 330), 58)
            pygame.draw.circle(surf, JUNGLE_LIGHT, (tx + 22, 315), 32)
        ember_col = (80, 255, 160)
    elif stage == 2:
        surf.blit(sky_stage2, (0, 0))
        for i in range(-1, 9):
            px = i * 240 - int(cam_x * 0.2) % 240
            pygame.draw.rect(surf, (38, 12, 36), (px + 40, 0, 56, GROUND_Y))
            pygame.draw.line(surf, (95, 25, 85), (px + 68, 0), (px + 68, GROUND_Y), 4)
        pulse = int(abs(math.sin(time_sec * 3.6)) * 38)
        for i in range(-1, 10):
            ax = i * 200 - int(cam_x * 0.45) % 200
            pygame.draw.arc(surf, (65 + pulse, 18, 55), (ax, 120, 180, 440), 0, math.pi, 10)
        ember_col = (255, 70, 160)
    else:
        surf.blit(sky_stage3, (0, 0))
        for sx, sy, phase, size in stars:
            pygame.draw.circle(surf, (190, 235, 255), (sx, sy), size)
        for i in range(-1, 8):
            bx = i * 280 - int(cam_x * 0.25) % 280
            pygame.draw.rect(surf, (18, 34, 54), (bx + 40, 90, 120, 430))
            pygame.draw.line(surf, CYAN, (bx + 100, 90), (bx + 100, GROUND_Y), 2)
        ember_col = CYAN

    if stage in (1, 2):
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
            if r[1] > GROUND_Y or r[0] < -20:
                if r[1] > GROUND_Y and random.random() < 0.35:
                    rain_splashes.append([r[0], GROUND_Y, 0.12])
                r[0], r[1] = random.randint(0, WIDTH + 160), random.randint(-40, 0)
            pygame.draw.line(surf, (115, 165, 215), (int(r[0]), int(r[1])), (int(r[0] - 4), int(r[1] + 13)), 1)
        for sp in rain_splashes:
            sp[2] -= dt
            rad = max(1, int((0.12 - sp[2]) * 55))
            pygame.draw.circle(surf, (150, 200, 235), (int(sp[0]), int(sp[1])), rad, 1)
        rain_splashes[:] = [sp for sp in rain_splashes if sp[2] > 0]


def main():
    stats = load_stats()
    state = "BRIEFING"
    stage = 1
    player = Player(lives=3)
    level_width, platforms, plat_textures, enemies, powerups, crates, checkpoints, radio_msgs = load_stage(stage)
    bullets, grenades, particles, shockwaves, shells, dmg_texts, scorch_marks = [], [], [], [], [], [], []
    radio = RadioComms(radio_msgs)

    cam_x, shake, score, kills, time_sec = 0.0, 0.0, 0, 0, 0.0
    hitstop_timer = 0.0
    saved_this_run = False
    screen_flash_alpha, screen_flash_col = 0.0, RED
    lightning_alpha = 0.0

    def start_stage(new_stage, keep_player=None, keep_score=0, keep_kills=0):
        nonlocal stage, player, level_width, platforms, plat_textures, enemies, powerups, crates, checkpoints
        nonlocal bullets, grenades, particles, shockwaves, shells, dmg_texts, scorch_marks, radio
        nonlocal cam_x, shake, score, kills, hitstop_timer, saved_this_run, state
        stage = new_stage
        level_width, platforms, plat_textures, enemies, powerups, crates, checkpoints, msgs = load_stage(stage)
        if keep_player is None:
            player = Player(lives=3)
        else:
            keep_player.hp = keep_player.max_hp
            keep_player.pos = pygame.Vector2(checkpoints[0], 350.0)
            keep_player.rect.topleft = (round(keep_player.pos.x), round(keep_player.pos.y))
            keep_player.checkpoint = pygame.Vector2(checkpoints[0], 350.0)
            keep_player.heat = 0.0
            keep_player.overheated = False
            player = keep_player
        bullets, grenades, particles, shockwaves, shells, dmg_texts, scorch_marks = [], [], [], [], [], [], []
        radio = RadioComms(msgs)
        cam_x, shake, score, kills, hitstop_timer = 0.0, 0.0, keep_score, keep_kills, 0.0
        saved_this_run = False
        state = "PLAYING"

    def kill_enemy(enemy):
        nonlocal score, kills, shake, hitstop_timer, screen_flash_alpha, screen_flash_col, state, stats
        enemy.alive = False
        kills += 1
        score += enemy.score_value
        shake = 22.0 if enemy.is_boss else 7.0
        if enemy.is_boss:
            hitstop_timer = 0.08
            screen_flash_alpha, screen_flash_col = 140.0, WHITE
        sfx.play("boss_boom" if enemy.is_boss else "explosion")
        shockwaves.append(Shockwave(enemy.rect.centerx, enemy.rect.centery, 160 if enemy.is_boss else 55, ORANGE))
        for _ in range(48 if enemy.is_boss else 18):
            particles.append(Particle(enemy.rect.centerx, enemy.rect.centery, random.choice([RED, ORANGE, YELLOW, MAGENTA]), glow=True))
        if enemy.is_boss:
            sfx.play("stage_clear")
            if stage < 3:
                state = "STAGE_CLEAR"
            else:
                state = "VICTORY"
                stats = record_run(score, stage, kills, victory=True)

    while True:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        time_sec += dt

        if stage == 1 and random.random() < 0.18 * dt:
            lightning_alpha = 110.0
        lightning_alpha = max(0.0, lightning_alpha - 360.0 * dt)
        screen_flash_alpha = max(0.0, screen_flash_alpha - 550.0 * dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEWHEEL and state == "PLAYING":
                player.cycle_weapon(event.y)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and state == "PLAYING":
                player.throw_grenade(grenades)
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                elif event.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                elif event.key == pygame.K_m:
                    sfx.muted = not sfx.muted
                elif event.key == pygame.K_p and state in ("PLAYING", "PAUSED"):
                    state = "PAUSED" if state == "PLAYING" else "PLAYING"
                elif state == "PLAYING":
                    if event.key in (pygame.K_w, pygame.K_SPACE):
                        if pygame.key.get_pressed()[pygame.K_s]:
                            player.trigger_drop_through()
                        else:
                            player.queue_jump()
                    elif event.key == pygame.K_e:
                        player.throw_grenade(grenades)
                    elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                        slot = event.key - pygame.K_0
                        if slot in SLOT_TO_WEAPON:
                            player.switch_weapon_by_name(SLOT_TO_WEAPON[slot])
                elif event.key == pygame.K_RETURN:
                    if state in ("BRIEFING", "GAMEOVER", "VICTORY"):
                        start_stage(1, None, 0, 0)
                    elif state == "STAGE_CLEAR":
                        start_stage(stage + 1, player, score, kills)

        if state == "BRIEFING":
            draw_background(screen, time_sec * 36.0, time_sec, dt, 1, lightning_alpha)
            draw_weather(screen, dt, 1)
            screen.blit(overlay_surf, (0, 0))
            lines = [
                ("CONTRA: OPERATION RED FALCON", font_title, RED, 52),
                ("BUILD 2.2  |  3 STAGES: JUNGLE -> ALIEN LAIR -> ORBITAL SHIP", font_med, ORANGE, 114),
                (f"RECORD  |  BEST: {stats['best_score']}  |  STAGE: {stats['best_stage']}  |  KILLS: {stats['total_kills']}", font_small, YELLOW, 168),
                ("WEAPONS: [1-4] / Wheel Swap  |  [E] / Right-Click Grenade  |  [S+Space] Drop", font_small, MAGENTA, 240),
                ("CONTROLS: A/D Move | W/Space Jump | Shift Dash | Mouse Aim & Shoot | P Pause", font_small, CYAN, 305),
                ("SHORTCUTS: [F11] Fullscreen  |  [M] Mute  |  [ESC] Quit", font_small, STEEL_LIGHT, 345),
                ("PRESS [ENTER] TO DEPLOY", font_med, GREEN, 445),
            ]
            for text, fnt, col, y in lines:
                r = fnt.render(text, True, col)
                screen.blit(r, (WIDTH // 2 - r.get_width() // 2, y))
            screen.blit(lighting.vignette, (0, 0))
            pygame.display.flip()
            continue

        if state == "PLAYING":
            if hitstop_timer > 0:
                hitstop_timer -= dt
            else:
                keys = pygame.key.get_pressed()
                player.update(dt, keys, platforms, cam_x, particles, level_width)
                radio.update(dt, player.rect.x)

                for cp_x in checkpoints:
                    if player.pos.x >= cp_x and cp_x > player.checkpoint.x:
                        player.checkpoint = pygame.Vector2(float(cp_x), 350.0)
                        dmg_texts.append(FloatingText(player.rect.centerx, player.rect.top - 14, "CHECKPOINT", CYAN, font_dmg))

                if pygame.mouse.get_pressed()[0]:
                    player.shoot(bullets, particles, shells)

                target_cam = max(0.0, min(float(level_width - WIDTH), player.rect.centerx - WIDTH / 3.0))
                cam_x += (target_cam - cam_x) * min(1.0, 6.5 * dt)

                for g in grenades:
                    g.update(dt, platforms)
                    if not g.alive and g.exploded:
                        scorch_marks.append([g.pos.x, float(GROUND_Y), random.randint(22, 34)])
                        sfx.play("explosion")
                        shake = max(shake, 16.0)
                        hitstop_timer = 0.04
                        shockwaves.append(Shockwave(g.pos.x, g.pos.y, g.blast_radius + 20, ORANGE))
                        for _ in range(28):
                            particles.append(Particle(g.pos.x, g.pos.y, random.choice([RED, ORANGE, YELLOW]), (120, 480), (3, 7), (0.25, 0.55), glow=True))
                        for e in enemies:
                            if e.alive:
                                d = math.hypot(e.rect.centerx - g.pos.x, e.rect.centery - g.pos.y)
                                if d <= g.blast_radius:
                                    e.hp -= g.damage
                                    e.hit_flash = 0.10
                                    direction = 1.0 if e.rect.centerx >= g.pos.x else -1.0
                                    e.apply_knockback(direction * 340.0)
                                    dmg_texts.append(FloatingText(e.rect.centerx, e.rect.top - 8, f"-{g.damage}", ORANGE, font_dmg))
                                    if e.hp <= 0:
                                        kill_enemy(e)
                        for c in crates:
                            if c.alive and math.hypot(c.rect.centerx - g.pos.x, c.rect.centery - g.pos.y) <= g.blast_radius:
                                c.alive = False
                                powerups.append(PowerUp(c.rect.x, c.rect.y, c.drop))
                grenades = [g for g in grenades if g.alive]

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
                        for c in crates:
                            if c.alive and b_rect.colliderect(c.rect):
                                c.hp -= b.damage
                                c.hit_flash = 0.06
                                b.alive = False
                                sfx.play("hit")
                                if c.hp <= 0:
                                    c.alive = False
                                    powerups.append(PowerUp(c.rect.x, c.rect.y, c.drop))
                                break
                        if not b.alive:
                            continue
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
                                    kill_enemy(e)
                                if not b.piercing:
                                    break
                bullets = [b for b in bullets if b.alive]

                for c in crates:
                    if c.alive:
                        c.update(dt)
                crates = [c for c in crates if c.alive]

                for e in enemies:
                    if e.alive:
                        e.update(dt, player, bullets, particles, time_sec)
                enemies = [e for e in enemies if e.alive]

                for p in powerups:
                    p.update(dt)
                    if p.alive and player.rect.colliderect(p.rect):
                        if p.kind in WEAPONS:
                            player.unlock_weapon(p.kind, equip=True)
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
                    if player.lives > 1:
                        player.respawn_at_checkpoint()
                        cam_x = max(0.0, player.checkpoint.x - WIDTH / 3.0)
                        shockwaves.append(Shockwave(player.rect.centerx, player.rect.centery, 90, CYAN))
                    else:
                        state = "GAMEOVER"
                        if not saved_this_run:
                            stats = record_run(score, stage, kills, victory=False)
                            saved_this_run = True

            sx = random.randint(-int(shake), int(shake)) if shake >= 1 else 0
            sy = random.randint(-int(shake), int(shake)) if shake >= 1 else 0
            shake = max(0.0, shake - 45.0 * dt)

            boss_enraged = any(e.is_boss and e.hp < e.max_hp * 0.5 for e in enemies)
            lighting.reset(stage, lightning_alpha, boss_enraged=boss_enraged)
            draw_background(screen, cam_x + sx, time_sec, dt, stage, lightning_alpha)

            for sm_x, sm_y, sm_r in scorch_marks:
                draw_x = int(sm_x - cam_x + sx)
                if -50 <= draw_x <= WIDTH + 50:
                    pygame.draw.ellipse(screen, (10, 10, 14), (draw_x - sm_r, int(sm_y - 4), sm_r * 2, 10))

            for idx, plat in enumerate(platforms):
                px, py = int(plat.x - cam_x + sx), int(plat.y + sy)
                if px + plat.w >= -40 and px <= WIDTH + 40:
                    screen.blit(plat_textures[idx], (px, py))
                    if stage == 1 and idx > 0:
                        for vx in range(px + 22, px + plat.w - 16, 46):
                            sway = math.sin(time_sec * 3.0 + vx * 0.03) * 6
                            pygame.draw.line(screen, (28, 105, 52), (vx, py + plat.h), (vx + sway, py + plat.h + 26), 2)

            for c in crates:
                c.draw(screen, cam_x - sx)
            for sh in shells:
                sh.draw(screen, cam_x - sx)
            for p in powerups:
                p.draw(screen, cam_x - sx, font_med)
            for e in enemies:
                e.draw(screen, cam_x - sx, time_sec)
            player.draw(screen, cam_x - sx, time_sec)
            for g in grenades:
                g.draw(screen, cam_x - sx)
            for b in bullets:
                b.draw(screen, cam_x - sx)
            for sw in shockwaves:
                sw.draw(screen, cam_x - sx)
            for pt in particles:
                pt.draw(screen, cam_x - sx)

            lighting.draw_shadow_occluders(platforms, cam_x - sx)
            lighting.apply(screen)
            draw_weather(screen, dt, stage)
            for d_txt in dmg_texts:
                d_txt.draw(screen, cam_x - sx)
            screen.blit(lighting.vignette, (0, 0))

            if screen_flash_alpha > 0:
                flash_surf.fill(screen_flash_col)
                flash_surf.set_alpha(int(screen_flash_alpha))
                screen.blit(flash_surf, (0, 0))

            for e in enemies:
                if e.alive and (e.rect.right < cam_x or e.rect.left > cam_x + WIDTH):
                    arrow_x = 22 if e.rect.right < cam_x else WIDTH - 22
                    arrow_y = max(110, min(HEIGHT - 110, e.rect.centery))
                    col = RED if e.is_boss else ORANGE
                    pygame.draw.circle(screen, BLACK, (arrow_x, arrow_y), 11)
                    pygame.draw.circle(screen, col, (arrow_x, arrow_y), 8)

            screen.blit(hud_bg, (14, 14))
            pygame.draw.rect(screen, PURPLE if stage == 2 else (CYAN if stage == 3 else STEEL), (14, 14, 545, 78), 2, border_radius=6)
            pygame.draw.rect(screen, BLACK, (24, 24, 184, 16), border_radius=3)
            pygame.draw.rect(screen, GREEN if player.hp > 35 else RED, (26, 26, int(180 * max(0, player.hp / player.max_hp)), 12), border_radius=2)

            dash_ready = 1.0 - (player.dash_cooldown / 0.75)
            pygame.draw.rect(screen, BLACK, (218, 24, 96, 16), border_radius=3)
            pygame.draw.rect(screen, CYAN if dash_ready >= 1.0 else STEEL_LIGHT, (220, 26, int(92 * dash_ready), 12), border_radius=2)

            gren_ready = 1.0 - (player.grenade_cooldown / player.grenade_max_cooldown)
            pygame.draw.rect(screen, BLACK, (322, 24, 96, 16), border_radius=3)
            pygame.draw.rect(screen, ORANGE if gren_ready >= 1.0 else STEEL_LIGHT, (324, 26, int(92 * gren_ready), 12), border_radius=2)

            stage_label = {1: "STAGE 1: JUNGLE", 2: "STAGE 2: ALIEN LAIR", 3: "STAGE 3: ORBITAL"}[stage]
            screen.blit(font_small.render(stage_label, True, ORANGE if stage == 1 else (MAGENTA if stage == 2 else CYAN)), (426, 24))

            heat_col = RED if player.overheated else (YELLOW if player.heat > 0.65 else CYAN)
            pygame.draw.rect(screen, BLACK, (24, 46, 140, 8), border_radius=2)
            pygame.draw.rect(screen, heat_col, (25, 47, int(138 * player.heat), 6), border_radius=2)
            heat_tag = "OVERHEAT!" if player.overheated else f"LIVES:{player.lives}"
            mute_txt = " [MUTED]" if sfx.muted else ""
            screen.blit(font_small.render(f"{heat_tag} | WPN:{player.weapon.name} | SCORE:{score}{mute_txt}", True, WHITE), (174, 58))

            for e in enemies:
                if e.is_boss and abs(player.rect.centerx - e.rect.centerx) < 860:
                    bw, bx = 360, WIDTH - 380
                    pygame.draw.rect(screen, (10, 14, 24), (bx - 4, 18, bw + 8, 36), border_radius=5)
                    pygame.draw.rect(screen, RED if stage == 1 else (MAGENTA if stage == 2 else CYAN), (bx - 4, 18, bw + 8, 36), 2, border_radius=5)
                    screen.blit(font_small.render(e.boss_name, True, WHITE), (bx + 6, 20))
                    pygame.draw.rect(screen, BLACK, (bx + 6, 38, bw - 12, 10), border_radius=2)
                    pygame.draw.rect(screen, RED if stage == 1 else (MAGENTA if stage == 2 else CYAN), (bx + 6, 38, int((bw - 12) * max(0, e.hp / e.max_hp)), 10), border_radius=2)
                    break

            radio.draw(screen)

            mx, my = pygame.mouse.get_pos()
            lighting.draw_glow(screen, mx, my, 14, CYAN)
            pygame.draw.circle(screen, CYAN, (mx, my), 10, 2)
            pygame.draw.line(screen, WHITE, (mx - 14, my), (mx - 6, my), 2)
            pygame.draw.line(screen, WHITE, (mx + 6, my), (mx + 14, my), 2)
            pygame.draw.line(screen, WHITE, (mx, my - 14), (mx, my - 6), 2)
            pygame.draw.line(screen, WHITE, (mx, my + 6), (mx, my + 14), 2)

        elif state == "PAUSED":
            screen.blit(overlay_surf, (0, 0))
            for txt, fnt, col, y in [
                ("PAUSED", font_title, CYAN, 200),
                ("PRESS [P] TO RESUME  |  [F11] FULLSCREEN  |  [ESC] QUIT", font_med, WHITE, 290),
            ]:
                r = fnt.render(txt, True, col)
                screen.blit(r, (WIDTH // 2 - r.get_width() // 2, y))

        elif state == "STAGE_CLEAR":
            screen.blit(overlay_surf, (0, 0))
            for txt, fnt, col, y in [
                (f"STAGE {stage} CLEAR!", font_title, GREEN, 180),
                ("NEXT SECTOR LOCKED — WEAPONS & LIVES CARRIED OVER", font_med, MAGENTA, 250),
                (f"SCORE: {score}  |  KILLS: {kills}  |  LIVES: {player.lives}", font_small, WHITE, 310),
                (f"PRESS [ENTER] FOR STAGE {stage + 1}", font_med, YELLOW, 380),
            ]:
                r = fnt.render(txt, True, col)
                screen.blit(r, (WIDTH // 2 - r.get_width() // 2, y))

        elif state in ("GAMEOVER", "VICTORY"):
            screen.blit(overlay_surf, (0, 0))
            title = "RED FALCON ANNIHILATED!" if state == "VICTORY" else "CONTRA DOWN"
            sub = "Orbital Drop Ship destroyed. Earth is saved!" if state == "VICTORY" else "Red Falcon's alien invasion has begun."
            for txt, fnt, col, y in [
                (title, font_title, GREEN if state == "VICTORY" else RED, HEIGHT // 2 - 95),
                (sub, font_small, WHITE, HEIGHT // 2 - 35),
                (f"SCORE: {score}  |  BEST: {stats['best_score']}  |  TOTAL KILLS: {stats['total_kills']}", font_med, YELLOW, HEIGHT // 2 + 15),
                ("PRESS [ENTER] TO REDEPLOY", font_med, CYAN, HEIGHT // 2 + 65),
            ]:
                r = fnt.render(txt, True, col)
                screen.blit(r, (WIDTH // 2 - r.get_width() // 2, y))

        pygame.display.flip()


if __name__ == "__main__":
    main()