# A7.py
# Name: Sunyoung Chung
# Cave Game: collect 3+ items, avoid enemies, reach goal. Inventory at bottom.
# from ctypes.macholib.dyld import dyld_find

import pygame, sys

WIDTH, HEIGHT = 1000, 600
INV_H = 120
FPS = 60

def load_img(path, size=None):
    """
    PURPOSE:
    Load image from file. If size is given, resize the image.
    """
    img = pygame.image.load(path).convert_alpha()
    if size: img = pygame.transform.smoothscale(img, size)
    return img

def move_and_collider(r, dx, dy, walls):
    """
    PURPOSE:
    Move the player by (dx, dy) but prevent passing through walls.
    This ensures the character stays inside the cave boundaries.
    """
    r.x += dx
    for w in walls:
        if r.colliderect(w):
            r.right = w.left if dx > 0 else r.right
            r.left = w.right if dx < 0 else r.left
    r.y += dy
    for w in walls:
        if r.colliderect(w):
            r.bottom = w.top if dy > 0 else r.bottom
            r.top    = w.bottom if dy < 0 else r.top

class Enemy:
    """
    PURPOSE:
    Enemy that moves back and forth bounces when it hits walls.
    Each enemy has its own speed and movement direction.
    """
    def __init__(self, x, y, w, h, vx, vy, speed, img):
        self.rect = pygame.Rect(x, y, w, h)
        self.vx, self.vy = vx, vy
        self.speed = speed
        self.img = img
    def move(self, walls):
        """
        Move according to velocity, reverse direction if a wall is hit.
        """
        dx = int(self.vx * self.speed)
        self.rect.x += dx
        if any(self.rect.colliderect(w) for w in walls):
            self.rect.x -= dx
            self.vx *= -1
        dy = int(self.vy * self.speed)
        self.rect.y += dy
        if any(self.rect.colliderect(w) for w in walls):
            self.rect.y -= dy
            self.vy *= -1
    def draw(self, screen):
        screen.blit(self.img, self.rect)

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Cave Adventure")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 24)

    # Load images (required assets)
    cave = load_img("cave.png", (WIDTH, HEIGHT - INV_H))
    player_img = load_img("player.png", (44, 44))
    enemy_img = load_img("enemy.png", (30, 30))
    item_img = load_img("item.png", (32, 32))

    # Walls define the cave maze + block inventory area
    walls = [
        pygame.Rect(0, 0, WIDTH, 20),
        pygame.Rect(0, 0, 20, HEIGHT),
        pygame.Rect(WIDTH - 20, 0, 20, HEIGHT),
        pygame.Rect(0, HEIGHT - INV_H - 10, WIDTH, 10), # stop player from entering inventory.
    ]
    # Additional maze structures.
    walls += [
        pygame.Rect(160, 100, 680, 20),
        pygame.Rect(160, 100, 20, 320),
        pygame.Rect(820, 100, 20, 400),
        pygame.Rect(300, 200, 420, 20),
        pygame.Rect(300, 200, 20, 280),
        pygame.Rect(300, 460, 540, 20),
        pygame.Rect(540, 280, 20, 180),
        pygame.Rect(540, 280, 220, 20),
    ]

    # Plyer setup
    player = pygame.Rect(50, HEIGHT - INV_H - 80, 44, 44)
    speed = 4

    # Goal area (must reach after collecting items)
    goal = pygame.Rect(WIDTH - 120, 40, 80, 60)

    # 3 enemies: 1 horizontal, 1 vertical, 1 another direction
    enemies = [
        Enemy(220, 130, 44, 44, 1, 0, 2.2, enemy_img), # horizontal
        Enemy(360, 220, 44, 44, 0, 1, 2.8, enemy_img), # vertical
        Enemy(600, 300, 44, 44, -1, 0, 3.4, enemy_img),   # another horizontal
    ]

    # items to collect (disappear on pickup)
    items = [
        {"rect": pygame.Rect(210, 360, 32, 32), "active": True},
        {"rect": pygame.Rect(480, 240, 32, 32), "active": True},
        {"rect": pygame.Rect(760, 420, 32, 32), "active": True},
        {"rect": pygame.Rect(740, 140, 32, 32), "active": True},
    ]
    got, need = 0, 3 # must collect at least 3 items

    def reset():
        """
        PURPOSE:
        Send player back to start (penalty for getting caught by a enemy)
        :return:
        """
        player.topleft = (50, HEIGHT - INV_H - 80)

    playing, win = True, False
    while playing:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                playing = False

        # Player Movement
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]) * speed
        dy = (keys[pygame.K_DOWN] - keys[pygame.K_UP]) * speed
        move_and_collider(player, dx, dy, walls)

        # Enemy movement + penalty
        for g in enemies:
            g.move(walls)
            if player.colliderect(g.rect):
                reset()

        # Item Pickups
        for it in items:
            if it["active"] and player.colliderect(it["rect"]):
                it["active"] = False
                got += 1 # update inventory

        # Win condition
        if got >= need and player.colliderect(goal):
            win = True
            playing = False

        # Drawing everything
        screen.fill((20, 20, 25))
        screen.blit(cave, (0, 0))
        for w in walls:
            pygame.draw.rect(screen, (60, 60, 70), w)
        pygame.draw.rect(screen, (90, 200, 120), goal)
        for it in items:
            if it["active"]:
                screen.blit(item_img, it["rect"])
        for g in enemies:
            g.draw(screen)
        screen.blit(player_img, player)

        # Draw inventory display bar
        pygame.draw.rect(screen, (15, 15, 18), (0, HEIGHT - INV_H, WIDTH, INV_H))
        pygame.draw.line(screen, (0, 0, 0), (0, HEIGHT - INV_H), (WIDTH, HEIGHT - INV_H), 3)
        txt = font.render(f"Inventory: {got}/{need}", True, (240, 240, 240))
        screen.blit(txt, (20, HEIGHT - INV_H + 20))

        # Draw small collected item icons
        for i in range(got):
            screen.blit(item_img, (20 + i * 40, HEIGHT - INV_H + 60))

        pygame.display.flip()
        clock.tick(FPS)

    # End Screen
    screen.fill((0, 0, 0))
    end = font.render("YOU WIN!" if win else "GAME OVER", True, (255, 255, 255))
    screen.blit(end, (WIDTH//2 - end.get_width()//2, HEIGHT//2))
    pygame.display.flip()
    pygame.time.wait(1500)
    pygame.quit(); sys.exit()

if __name__ == "__main__":
    main()

