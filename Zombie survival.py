import pygame
import sys
import random
import math
from collections import deque

WIDTH, HEIGHT = 900, 600
FPS = 60

PLAYER_RADIUS = 16
PLAYER_COLOR = (50, 200, 255)
PLAYER_MAX_HEALTH = 100

BULLET_COLOR = (255, 220, 60)
BULLET_SPEED = 900
BULLET_RADIUS = 5

ZOMBIE_COLOR = (110, 200, 120)
ZOMBIE_RADIUS = 18
ZOMBIE_BASE_SPEED = 45
ZOMBIE_BASE_HEALTH = 20

SPAWN_INTERVAL_START = 1500
SPAWN_INTERVAL_MIN = 350
SPAWN_ACCELERATION = 0.98
SPAWN_COUNT_START = 1
DIFFICULTY_INCREASE_EVERY_MS = 12000

UPGRADE_COSTS = {"damage": 6, "fire_rate": 8, "speed": 6}
UPGRADE_EFFECTS = {"damage": 2, "fire_rate": 0.85, "speed": 1.12}

BG_COLOR = (30, 30, 30)
HUD_COLOR = (220, 220, 220)
SHOP_BG = (20, 20, 28, 200)
GAME_OVER_COLOR = (240, 80, 80)

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Zombie Survival - Top Down Shooter")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 24)
big_font = pygame.font.SysFont(None, 48)

vec2 = pygame.math.Vector2

class Player:
    def __init__(self):
        self.pos = vec2(WIDTH//2, HEIGHT//2)
        self.radius = PLAYER_RADIUS
        self.color = PLAYER_COLOR
        self.health = PLAYER_MAX_HEALTH
        self.move_speed = 220.0
        self.base_move_speed = self.move_speed
        self.bullet_damage = 8
        self.fire_cooldown = 300
        self.last_shot_time = -9999

    def update(self, dt, keys_down):
        move = vec2(0, 0)
        if keys_down["left"]: move.x -= 1
        if keys_down["right"]: move.x += 1
        if keys_down["up"]: move.y -= 1
        if keys_down["down"]: move.y += 1
        if move.length_squared() > 0:
            move = move.normalize()
            self.pos += move * self.move_speed * dt
        margin = self.radius + 4
        self.pos.x = max(margin, min(WIDTH - margin, self.pos.x))
        self.pos.y = max(margin, min(HEIGHT - margin, self.pos.y))

    def can_shoot(self, now_ms):
        return (now_ms - self.last_shot_time) >= self.fire_cooldown

    def shoot(self, target_pos, now_ms):
        self.last_shot_time = now_ms
        direction = (target_pos - self.pos)
        if direction.length_squared() == 0:
            direction = vec2(1, 0)
        direction = direction.normalize()
        return Bullet(self.pos.x, self.pos.y, direction, self.bullet_damage)

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.pos.x), int(self.pos.y)), self.radius)
        health_ratio = max(0, self.health) / PLAYER_MAX_HEALTH
        bar_w = 60
        bar_h = 8
        bar_x = int(self.pos.x - bar_w//2)
        bar_y = int(self.pos.y - self.radius - 14)
        pygame.draw.rect(surf, (60,60,60), (bar_x, bar_y, bar_w, bar_h), border_radius=4)
        pygame.draw.rect(surf, (160,40,40), (bar_x, bar_y, int(bar_w * (1-health_ratio)), bar_h), border_radius=4)
        pygame.draw.rect(surf, (40,180,40), (bar_x + int(bar_w*(1-health_ratio)), bar_y, int(bar_w * health_ratio), bar_h), border_radius=4)

class Bullet:
    def __init__(self, x, y, direction, damage):
        self.pos = vec2(x, y)
        self.dir = vec2(direction)
        self.damage = damage
        self.speed = BULLET_SPEED
        self.radius = BULLET_RADIUS
        self.alive = True

    def update(self, dt):
        self.pos += self.dir * self.speed * dt
        if (self.pos.x < -20 or self.pos.x > WIDTH + 20 or
            self.pos.y < -20 or self.pos.y > HEIGHT + 20):
            self.alive = False

    def draw(self, surf):
        pygame.draw.circle(surf, BULLET_COLOR, (int(self.pos.x), int(self.pos.y)), self.radius)

class Zombie:
    def __init__(self, x, y, speed, health):
        self.pos = vec2(x, y)
        self.speed = speed
        self.radius = ZOMBIE_RADIUS
        self.health = health
        self.alive = True
        self.wobble_phase = random.random() * math.pi * 2

    def update(self, dt, player_pos):
        dir_vec = (player_pos - self.pos)
        dist = dir_vec.length()
        if dist > 0.1:
            dir_vec = dir_vec.normalize()
            self.pos += dir_vec * self.speed * dt
        self.wobble_phase += dt * 5
        wob = math.sin(self.wobble_phase) * 0.8
        self.pos.x += wob * dt * 8

    def take_damage(self, dmg):
        self.health -= dmg
        if self.health <= 0:
            self.alive = False

    def draw(self, surf):
        pygame.draw.circle(surf, ZOMBIE_COLOR, (int(self.pos.x), int(self.pos.y)), self.radius)
        if self.health < ZOMBIE_BASE_HEALTH * 2:
            hr = max(0, self.health) / (ZOMBIE_BASE_HEALTH * 2)
            bw = int(self.radius*2)
            hx = int(self.pos.x - self.radius)
            hy = int(self.pos.y - self.radius - 8)
            pygame.draw.rect(surf, (60,60,60), (hx, hy, bw, 6), border_radius=3)
            pygame.draw.rect(surf, (200,50,50), (hx, hy, int(bw*(1-hr)), 6), border_radius=3)
            pygame.draw.rect(surf, (50,200,50), (hx + int(bw*(1-hr)), hy, int(bw*hr), 6), border_radius=3)

def spawn_zombie_edge(spawn_margin=10, speed=None, health=None):
    edge = random.choice(["top", "bottom", "left", "right"])
    if edge == "top":
        x = random.uniform(-20, WIDTH+20)
        y = -spawn_margin - 30
    elif edge == "bottom":
        x = random.uniform(-20, WIDTH+20)
        y = HEIGHT + spawn_margin + 30
    elif edge == "left":
        x = -spawn_margin - 30
        y = random.uniform(-20, HEIGHT+20)
    else:
        x = WIDTH + spawn_margin + 30
        y = random.uniform(-20, HEIGHT+20)
    spd = speed if speed is not None else (ZOMBIE_BASE_SPEED + random.random()*15)
    hp = health if health is not None else (ZOMBIE_BASE_HEALTH + random.randint(0, 10))
    return Zombie(x, y, spd, hp)

def main():
    player = Player()
    bullets = []
    zombies = []
    score = 0
    kills = 0
    spawn_interval = SPAWN_INTERVAL_START
    spawn_timer = 0
    last_difficulty_tick = pygame.time.get_ticks()
    last_spawn_time = pygame.time.get_ticks()

    running = True
    paused = False
    in_shop = False
    game_over = False

    keys_down = {"left": False, "right": False, "up": False, "down": False}
    shop_surf = pygame.Surface((WIDTH-160, HEIGHT-160), pygame.SRCALPHA)

    def draw_hud():
        txt = font.render(f"HP: {int(player.health)}   Score: {score}   Kills: {kills}", True, HUD_COLOR)
        screen.blit(txt, (12, 10))
        txt2 = font.render("WASD/Arrows: Move   Click: Shoot   U: Shop   P: Pause", True, HUD_COLOR)
        screen.blit(txt2, (12, HEIGHT - 26))

    while running:
        dt = clock.tick(FPS) / 1000.0
        now_ms = pygame.time.get_ticks()

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_w, pygame.K_UP): keys_down["up"] = True
                if ev.key in (pygame.K_s, pygame.K_DOWN): keys_down["down"] = True
                if ev.key in (pygame.K_a, pygame.K_LEFT): keys_down["left"] = True
                if ev.key in (pygame.K_d, pygame.K_RIGHT): keys_down["right"] = True
                if ev.key == pygame.K_ESCAPE: running = False
                if ev.key == pygame.K_p and not game_over: paused = not paused
                if ev.key == pygame.K_r and game_over: return main()
                if ev.key == pygame.K_u and not game_over:
                    in_shop = not in_shop
                    paused = in_shop
            elif ev.type == pygame.KEYUP:
                if ev.key in (pygame.K_w, pygame.K_UP): keys_down["up"] = False
                if ev.key in (pygame.K_s, pygame.K_DOWN): keys_down["down"] = False
                if ev.key in (pygame.K_a, pygame.K_LEFT): keys_down["left"] = False
                if ev.key in (pygame.K_d, pygame.K_RIGHT): keys_down["right"] = False
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if not paused and not in_shop and not game_over:
                    if player.can_shoot(now_ms):
                        mouse_pos = vec2(pygame.mouse.get_pos())
                        bullets.append(player.shoot(mouse_pos, now_ms))

        if not paused and not game_over and not in_shop:
            if now_ms - last_difficulty_tick > DIFFICULTY_INCREASE_EVERY_MS:
                last_difficulty_tick = now_ms
                spawn_interval = max(SPAWN_INTERVAL_MIN, spawn_interval * SPAWN_ACCELERATION)

            if now_ms - last_spawn_time >= spawn_interval:
                last_spawn_time = now_ms
                count = 1 + int((SPAWN_INTERVAL_START - spawn_interval) / 600)
                count = max(1, min(6, count))
                for _ in range(count):
                    zombies.append(spawn_zombie_edge(
                        speed=(ZOMBIE_BASE_SPEED + random.random()*20 + (SPAWN_INTERVAL_START - spawn_interval)/30),
                        health=(ZOMBIE_BASE_HEALTH + random.randint(0, 18))
                    ))

            player.update(dt, keys_down)

            for b in bullets:
                b.update(dt)
            bullets = [b for b in bullets if b.alive]

            for z in zombies:
                z.update(dt, player.pos)

            for b in bullets:
                for z in zombies:
                    if z.alive and b.alive:
                        if (b.pos - z.pos).length_squared() <= (b.radius + z.radius)**2:
                            z.take_damage(b.damage)
                            b.alive = False
                            if not z.alive:
                                kills += 1
                                score += 3

            for z in zombies:
                if z.alive:
                    if (z.pos - player.pos).length_squared() <= (z.radius + player.radius)**2:
                        player.health -= 18
                        away = (z.pos - player.pos)
                        if away.length_squared() > 0:
                            away = away.normalize()
                            z.pos += away * 18
                        z.speed *= 0.85
                        if player.health <= 0:
                            game_over = True
                            paused = False
                            in_shop = False

            zombies = [z for z in zombies if z.alive]
            score += int(dt * 0.6 * 1)

        screen.fill(BG_COLOR)

        grid_step = 36
        for gx in range(0, WIDTH, grid_step):
            pygame.draw.line(screen, (18,18,18), (gx,0), (gx,HEIGHT))
        for gy in range(0, HEIGHT, grid_step):
            pygame.draw.line(screen, (18,18,18), (0,gy), (WIDTH,gy))

        for b in bullets: b.draw(screen)
        for z in zombies: z.draw(screen)
        player.draw(screen)
        draw_hud()

        if in_shop:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((8,8,12,160))
            screen.blit(overlay, (0,0))

            shop_w, shop_h = WIDTH-160, HEIGHT-160
            shop_surf.fill((28,28,36,230))

            title = big_font.render("SHOP & UPGRADES", True, (220,220,220))
            shop_surf.blit(title, (20, 18))

            lines = [
                f"Score: {score}   Kills: {kills}",
                "Use upgrades to improve your survival. Press the keys shown to buy.",
                "",
            ]
            y = 80
            for l in lines:
                shop_surf.blit(font.render(l, True, (210,210,210)), (20, y))
                y += 26

            opt_y = 150
            options = [
                ("1", "Damage +", f"{player.bullet_damage} -> {player.bullet_damage + UPGRADE_EFFECTS['damage']}", UPGRADE_COSTS["damage"], "Increase bullet damage"),
                ("2", "Fire Rate ↑", f"{int(1000/player.fire_cooldown)} shots/s -> faster", UPGRADE_COSTS["fire_rate"], "Decrease cooldown between shots"),
                ("3", "Speed +", f"{int(player.move_speed)} -> {int(player.move_speed * UPGRADE_EFFECTS['speed'])}", UPGRADE_COSTS["speed"], "Increase movement speed"),
                ("4", "Heal +20", "Instant heal", 5, "Restore some HP")
            ]

            for key, name, val, cost, desc in options:
                line = f"[{key}] {name}  | {val}    Cost: {cost}"
                shop_surf.blit(font.render(line, True, (230,230,230)), (28, opt_y))
                shop_surf.blit(font.render(desc, True, (170,170,170)), (28, opt_y+18))
                opt_y += 52

            shop_surf.blit(font.render("Press U to close shop (resume).", True, (180,180,180)), (20, shop_h - 34))
            screen.blit(shop_surf, (80, 80))

            pressed = pygame.key.get_pressed()
            if pressed[pygame.K_1]:
                cost = UPGRADE_COSTS["damage"]
                if score >= cost:
                    score -= cost
                    player.bullet_damage += UPGRADE_EFFECTS["damage"]
                    pygame.time.delay(130)
            if pressed[pygame.K_2]:
                cost = UPGRADE_COSTS["fire_rate"]
                if score >= cost:
                    score -= cost
                    player.fire_cooldown = max(60, int(player.fire_cooldown * UPGRADE_EFFECTS["fire_rate"]))
                    pygame.time.delay(130)
            if pressed[pygame.K_3]:
                cost = UPGRADE_COSTS["speed"]
                if score >= cost:
                    score -= cost
                    player.move_speed *= UPGRADE_EFFECTS["speed"]
                    pygame.time.delay(130)
            if pressed[pygame.K_4]:
                cost = 5
                if score >= cost:
                    score -= cost
                    player.health = min(PLAYER_MAX_HEALTH, player.health + 20)
                    pygame.time.delay(130)

        if paused and not in_shop and not game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((6,6,8,160))
            screen.blit(overlay, (0,0))
            msg = big_font.render("PAUSED", True, (200,200,200))
            screen.blit(msg, ((WIDTH - msg.get_width())//2, HEIGHT//2 - 40))

        if game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((12,6,6,200))
            screen.blit(overlay, (0,0))
            over = big_font.render("YOU DIED", True, GAME_OVER_COLOR)
            screen.blit(over, ((WIDTH - over.get_width())//2, HEIGHT//2 - 60))
            sub = font.render(f"Score: {score}   Kills: {kills}   Press R to restart or ESC to quit", True, (220,220,220))
            screen.blit(sub, ((WIDTH - sub.get_width())//2, HEIGHT//2 + 4))

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
