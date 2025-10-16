# archery_game.py
import math
import random
import pygame
from pygame.math import Vector2

# ----- Config -----
WIDTH, HEIGHT = 900, 600
FPS = 60

# Target settings
TARGET_RADIUS = 25
TARGET_SPEED_MIN = 1.0
TARGET_SPEED_MAX = 3.0
SPAWN_INTERVAL = 1600  # ms

# Arrow settings
GRAVITY = 0.45
ARROW_LENGTH = 40

# Colors
WHITE = (245, 245, 245)
BLACK = (20, 20, 20)
DARK = (40, 40, 40)
RED = (200, 40, 40)
GREEN = (40, 180, 40)
YELLOW = (230, 200, 80)
BLUE = (50, 120, 200)

# ----- Classes -----
class Arrow:
    def __init__(self, pos, velocity):
        self.pos = Vector2(pos)
        self.vel = Vector2(velocity)
        self.alive = True
        self.rotation = 0

    def update(self, dt):
        # dt in seconds
        self.vel.y += GRAVITY  # gravity
        self.pos += self.vel * dt * 60  # scaled to match FPS feel
        if self.pos.y > HEIGHT + 50 or self.pos.x > WIDTH + 50 or self.pos.x < -50:
            self.alive = False
        # rotation to match velocity
        if self.vel.length() > 0.1:
            self.rotation = math.degrees(math.atan2(-self.vel.y, self.vel.x))

    def draw(self, surf):
        # Draw a simple arrow as a line + triangle tip
        tip = self.pos + Vector2(math.cos(math.radians(self.rotation)),
                                 -math.sin(math.radians(self.rotation))) * ARROW_LENGTH
        pygame.draw.line(surf, DARK, self.pos, tip, 4)
        # triangle tip
        perp = Vector2(-math.sin(math.radians(self.rotation)),
                        -math.cos(math.radians(self.rotation)))
        p1 = tip
        p2 = tip + perp * 6 - Vector2(math.cos(math.radians(self.rotation)),
                                      -math.sin(math.radians(self.rotation))) * 8
        p3 = tip - perp * 6 - Vector2(math.cos(math.radians(self.rotation)),
                                      -math.sin(math.radians(self.rotation))) * 8
        pygame.draw.polygon(surf, DARK, [p1, p2, p3])

    def tip_pos(self):
        return self.pos + Vector2(math.cos(math.radians(self.rotation)),
                                  -math.sin(math.radians(self.rotation))) * ARROW_LENGTH

class Target:
    def __init__(self):
        # spawn either left or right
        side = random.choice(['left', 'right'])
        y = random.randint(80, HEIGHT-120)
        if side == 'left':
            x = -TARGET_RADIUS - 10
            vx = random.uniform(TARGET_SPEED_MIN, TARGET_SPEED_MAX)
        else:
            x = WIDTH + TARGET_RADIUS + 10
            vx = -random.uniform(TARGET_SPEED_MIN, TARGET_SPEED_MAX)
        self.pos = Vector2(x, y)
        self.vx = vx
        self.radius = TARGET_RADIUS
        # points for target: center 50, mid 30, outer 10
        self.color = RED

    def update(self, dt):
        self.pos.x += self.vx * dt * 60
        # remove if offscreen
        return not (self.pos.x < -200 or self.pos.x > WIDTH + 200)

    def draw(self, surf):
        # concentric circles
        pygame.draw.circle(surf, DARK, (int(self.pos.x), int(self.pos.y)), self.radius + 12)
        pygame.draw.circle(surf, BLUE, (int(self.pos.x), int(self.pos.y)), self.radius + 8)
        pygame.draw.circle(surf, RED, (int(self.pos.x), int(self.pos.y)), self.radius)
        pygame.draw.circle(surf, YELLOW, (int(self.pos.x), int(self.pos.y)), int(self.radius/2))

# ----- Game -----
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Python Archery")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 28)
    bigfont = pygame.font.SysFont(None, 48)

    arrows = []
    targets = []
    score = 0
    shots = 0
    lives = 5

    charging = False
    charge_start = 0
    charge_power = 0.0  # 0.0 - 1.0

    # spawn timer
    spawn_event = pygame.USEREVENT + 1
    pygame.time.set_timer(spawn_event, SPAWN_INTERVAL)

    running = True
    last_time = pygame.time.get_ticks()

    # bow base position
    bow_pos = Vector2(80, HEIGHT - 120)

    while running:
        now = pygame.time.get_ticks()
        dt_ms = now - last_time
        last_time = now
        dt = dt_ms / 1000.0  # seconds

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == spawn_event:
                targets.append(Target())
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                charging = True
                charge_start = pygame.time.get_ticks()
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and charging:
                charging = False
                # compute power and direction
                mx, my = pygame.mouse.get_pos()
                dir_vec = Vector2(mx, my) - bow_pos
                dist = dir_vec.length()
                if dist < 10:
                    dist = 10
                dir_vec = dir_vec.normalize()
                # power: map charge_power to speed
                speed = 8 + charge_power * 38  # tuneable
                vel = Vector2(dir_vec.x * speed, dir_vec.y * speed) *  -1  # invert because pulling back
                # spawn arrow
                a = Arrow(bow_pos.copy(), vel)
                arrows.append(a)
                shots += 1
                charge_power = 0.0

        # charge handling
        if charging:
            elapsed = (pygame.time.get_ticks() - charge_start) / 1000.0
            # ramp up to 1.0 in 1.5 seconds
            charge_power = min(1.0, elapsed / 1.5)

        # update arrows
        for a in arrows:
            a.update(dt)
        arrows = [a for a in arrows if a.alive]

        # update targets
        new_targets = []
        for t in targets:
            still = t.update(dt)
            if not still:
                # target left screen - player loses a life
                lives -= 1
            else:
                new_targets.append(t)
        targets = new_targets

        # collision checks
        for a in arrows:
            tip = a.tip_pos()
            for t in targets:
                if (tip - t.pos).length() <= t.radius:
                    # determine zone
                    d = (tip - t.pos).length()
                    if d <= t.radius * 0.5:
                        points = 50
                    elif d <= t.radius:
                        points = 30
                    else:
                        points = 10
                    score += points
                    a.alive = False
                    try:
                        targets.remove(t)
                    except ValueError:
                        pass
                    break

        # draw
        screen.fill(WHITE)

        # ground
        pygame.draw.rect(screen, (220,220,220), (0, HEIGHT-80, WIDTH, 80))

        # draw bow (simple arc + string)
        # bow body
        pygame.draw.circle(screen, (110,60,20), (int(bow_pos.x), int(bow_pos.y)), 36, 6)
        # draw string toward mouse position (or resting)
        mx, my = pygame.mouse.get_pos()
        if charging:
            pull = Vector2(mx, my)
        else:
            # relaxed position slightly forward
            pull = bow_pos + Vector2(40, 0)
        pygame.draw.line(screen, (80,80,80), (bow_pos.x - 28, bow_pos.y), pull, 2)
        pygame.draw.line(screen, (80,80,80), (bow_pos.x + 28, bow_pos.y), pull, 2)

        # draw arrows
        for a in arrows:
            a.draw(screen)

        # draw targets
        for t in targets:
            t.draw(screen)

        # UI: score, shots, lives
        score_surf = font.render(f"Score: {score}", True, DARK)
        shots_surf = font.render(f"Shots: {shots}", True, DARK)
        lives_surf = font.render(f"Lives: {lives}", True, DARK)
        screen.blit(score_surf, (10, 10))
        screen.blit(shots_surf, (10, 36))
        screen.blit(lives_surf, (10, 62))

        # power bar
        pygame.draw.rect(screen, (200,200,200), (10, HEIGHT-45, 180, 20))
        pygame.draw.rect(screen, GREEN, (12, HEIGHT-43, int((180-4) * charge_power), 16))
        ptext = font.render("Power", True, DARK)
        screen.blit(ptext, (200, HEIGHT-44))

        # tips
        tip_surf = font.render("Hold left mouse button to charge, release to shoot.", True, DARK)
        screen.blit(tip_surf, (WIDTH//2 - tip_surf.get_width()//2, 10))

        # game over
        if lives <= 0:
            over_surf = bigfont.render("Game Over", True, RED)
            sub = font.render(f"Final Score: {score}   Press R to restart or ESC to quit", True, DARK)
            screen.blit(over_surf, (WIDTH//2 - over_surf.get_width()//2, HEIGHT//2 - 40))
            screen.blit(sub, (WIDTH//2 - sub.get_width()//2, HEIGHT//2 + 10))

        pygame.display.flip()

        # handle keys for restart
        keys = pygame.key.get_pressed()
        if lives <= 0:
            if keys[pygame.K_r]:
                # reset
                arrows.clear()
                targets.clear()
                score = 0
                shots = 0
                lives = 5
            if keys[pygame.K_ESCAPE]:
                running = False

        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()
