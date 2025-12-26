# A8.py
# Name: Sunyoung Chung
# Description:
# Extended "Cave Guardians" game with an inheritance hierarchy, timer, timer item,
# and a new guard type. Collect items, avoid guards, and reach the goal before time runs out.
# Classes: GameObject (parent), Character, Guard, Item; RandomEnemy (inherits Guard),
# TimerItem (inherits Item). Timer decreases, changes color near zero, and causes game over at zero.
# Timer items randomly spawn over time and increase the timer when collected.

import pygame, sys, random

WIDTH = 1000
GAME_H = 600
INV_H = 120
HEIGHT = GAME_H + INV_H
FPS = 60

PLAYER_SIZE = (44, 44)
GUARD_SIZE = (30, 30)
ITEM_SIZE = (44, 44)

TIMER_START = 60.0
TIMER_ADD_MIN = 1
TIMER_ADD_MAX = 5
TIMER_LOW_YELLOW = 15.0
TIMER_LOW_RED = 7.0

SPAWN_CHANCE = 0.01

def load_img_required(path, size=None):
    """
    PURPOSE:
    Load an image from disk (must exist). Optionally scale it.
    Raises an error if the file is missing to catch submission issues early.
    """

    img = pygame.image.load(path).convert_alpha()
    if size:
        img = pygame.transform.smoothscale(img, size)
    return img

def move_rect_with_walls(rect: pygame.Rect, dx: int, dy: int, walls: list[pygame.Rect]):
    """
    PURPOSE:
    Move a rectangle by (dx, dy) while preventing penetration through wall rects.
    Resolves per axis (horizontal then vertical) for stability.
    """

    rect.x += dx
    for w in walls:
        if rect.colliderect(w):
            if dx > 0: rect.right = w.left
            elif dx < 0: rect.left = w.right

    rect.y += dy
    for w in walls:
        if rect.colliderect(w):
            if dy > 0: rect.bottom = w.top
            elif dy < 0: rect.top = w.bottom

def find_random_clear_position(walls: list[pygame.Rect], w: int, h: int,
                               forbidden: list[pygame.Rect], max_tries: int = 200) -> tuple[int, int] | None:
    """
    PURPOSE:
    Find a random (x, y) top-left position inside the cave area (y < GAME_H)
    that does NOT collide with walls or any forbidden rects (e.g., player, guards).
    Returns (x, y) or None if not found in max_tries.
    """

    for _ in range(max_tries):
        x = random.randint(20, WIDTH - w - 20)
        y = random.randint(20, GAME_H - h - 20)
        test = pygame.Rect(x, y, w, h)
        if any(test.colliderect(wr) for wr in walls):
            continue
        if any(test.colliderect(fr) for fr in forbidden):
            continue
        return (x, y)
    return None

class GameObject:
    """
    PURPOSE:
    Base parent for all on-screen entities.
    Holds image, rect, and mask. Provides set_position, draw, and pixel-perfect collisions.
    """
    def __init__(self, image: pygame.Surface, x:int, y:int):
        self.image = image
        self.rect = self.image.get_rect(topleft=(x, y))
        self.mask = pygame.mask.from_surface(self.image)

    def set_position(self, x: int, y: int):
       """
       PURPOSE:
       Set object's position (top-left) and keep rect consistent.
       """

       self.rect.topleft = (x, y)

    def draw(self, screen: pygame.Surface):
        """
        PURPOSE:
        Draw the object's image on the screen at rect position.
        """
        screen.blit(self.image, self.rect)

    def collides(self, other: "GameObject") -> bool:
        """
        PURPOSE:
        Pixel-perfect collision using masks. Returns True if overlapping.
        """
        offset = (other.rect.x - self.rect.x, other.rect.y - self.rect.y)
        return self.mask.overlap(other.mask, offset) is not None

class Character(GameObject):
    """
    PURPOSE:
    The player character that responds to keyboard input and obeys wall collisions.
    """

    def __init__(self, image: pygame.Surface, x: int, y: int, speed: int = 4):
        super().__init__(image, x, y)
        self.speed = speed

    def handle_input_and_move(self, keys, walls: list[pygame.Rect]):
        """
        PURPOSE:
        Move the character from held arrow keys while stopping at walls.
        Calls parent set_position to update rect.
        """
        dx = (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]) * self.speed
        dy = (keys[pygame.K_DOWN] - keys[pygame.K_UP]) * self.speed

        # Move via a temp rect for collision resolution
        temp = self.rect.copy()
        move_rect_with_walls(temp, dx, dy, walls)
        self.set_position(temp.x, temp.y)

class Enemy(GameObject):
    """
    PURPOSE:
    A guard that moves with a velocity and bounces off walls.
    Children may override behavior (e.g., random direction changes).
    """

    def __init__(self, image: pygame.Surface, x: int, y: int, vx: int, vy: int, speed: float = 2.0):
        super().__init__(image, x, y)
        self.vx = vx
        self.vy = vy
        self.speed = speed

    def move(self, walls: list[pygame.Rect]):
        """
        PURPOSE:
        Move along current velocity, bounce on wall collision.
        Calls parent set_position to update rect.
        """

        # Try horizontal
        dx = int(self.vx * self.speed)
        tmp = self.rect.copy()
        tmp.x += dx
        hit = any(tmp.colliderect(w) for w in walls)
        if hit:
            self.vx *= -1
        else:
            self.set_position(tmp.x, tmp.y)

        # Try vertical
        dy = int(self.vy * self.speed)
        tmp = self.rect.copy()
        tmp.y += dy
        hit = any(tmp.colliderect(w) for w in walls)
        if hit:
            self.vy *= -1
        else:
            self.set_position(tmp.x, tmp.y)

class RandomEnemy(Enemy):
    """
    PURPOSE:
    A guard that occasionally changes direction at random.
    Still bounces off walls like the base Guard.
    """

    def __init__(self, image: pygame.Surface, x: int, y: int, speed: float = 2.5,
                 change_prob: float = 0.02):
        super().__init__(image, x, y, vx=random.choice([-1,1]), vy=random.choice([-1,1]), speed=speed)
        self.change_prob = change_prob

    def move(self, walls: list[pygame.Rect]):
        """
        PURPOSE:
        With small probability, pick a new random axis-aligned or diagonal direction,
        then move and bounce like a normal guard.
        """
        if random.random() < self.change_prob:
            dirs = [(1,0), (-1,0), (0,1), (0,-1), (1, 1), (-1, 1), (1, -1), (-1, -1)]
            self.vx, self.vy = random.choice(dirs)
        super().move(walls)

class Item(GameObject):
    """
    PURPOSE:
    Base pick-up item. By default does nothing on pickup.
    Children can override on_pickup for effects (e.g., add timer).
    """
    def __init__(self, image: pygame.Surface, x: int, y: int):
        super().__init__(image, x, y)
        self.active = True

    def on_pickup(self, character: Character, game_state: dict):
        """
        PURPOSE:
        Define what happens when the character touches this item.
        Default: no effect.
        """
        pass

class TimerItem(Item):
    """
    PURPOSE:
    A timer booster item. When collected, increases remaining time by a random amount.
    """

    def __init__(self, image: pygame.Surface, x: int, y: int,
                 add_min: int = TIMER_ADD_MIN, add_max: int = TIMER_ADD_MAX):
        super().__init__(image, x, y)
        self.add_min = add_min
        self.add_max = add_max

    def on_pickup(self, character: Character, game_state: dict):
        """
        PURPOSE:
        Increase timer by a random number of seconds and deactivate this item.
        """
        if not self.active:
            return
        bonus = random.randint(self.add_min, self.add_max)
        game_state["timer"] = max(0.0, game_state["timer"] + bonus)
        self.active = False


def main():
    """
    PURPOSE:
    Create the game, build inheritance-based objects, run the loop with a countdown timer,
    random-spawning TimerItems, classic guards plus a RandomEnemy, and end states.
    """
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Cave Adventure A8")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 26)

    # Load images
    cave_bg = load_img_required("cave.png", (WIDTH, GAME_H))
    player_im = load_img_required("player.png", PLAYER_SIZE)
    guard_im = load_img_required("guard.png", GUARD_SIZE)
    item_im = load_img_required("item.png", ITEM_SIZE)

    # Walls: cave boards + inventory block + a sample maze
    walls: list[pygame.Rect] = []
    walls.append(pygame.Rect(0, 0, WIDTH, 10))
    walls.append(pygame.Rect(0, 0, 10, GAME_H))
    walls.append(pygame.Rect(WIDTH - 10, 0, 10, GAME_H))
    walls.append(pygame.Rect(0, GAME_H - 8, WIDTH, 8))

    # Simple interior maze (adjust to your drawing if needed)
    walls += [
        pygame.Rect(160, 90, 680, 16),
        pygame.Rect(160, 90, 16, 310),
        pygame.Rect(824, 90, 16, 380),
        pygame.Rect(300, 190, 420, 16),
        pygame.Rect(300, 190, 16, 270),
        pygame.Rect(300, 458, 540, 16),
        pygame.Rect(540, 270, 16, 190),
        pygame.Rect(540, 270, 220, 16),
    ]

    # Player
    player = Character(player_im, x=40, y=GAME_H - PLAYER_SIZE[1] - 30, speed=4)

    # Goal (rect only; color fill for visibility
    goal_rect = pygame.Rect(WIDTH - 120, 30, 90, 60)

    # Guards: two basic + one RandomEnemy
    guards: list[Enemy] = [
        Enemy(guard_im, 220, 120, vx=1, vy=0, speed=2.2),
        Enemy(guard_im, 360, 210, vx=0, vy=1, speed=2.8),
        RandomEnemy(guard_im, 600, 300, speed=3.0, change_prob=0.2)
    ]

    # Game state
    game = {
        "timer": TIMER_START,
        "win": False,
        "playing": True,
        "inventory": 0,
        "required": 3
    }

    # Initial timer items: place 5 randomly
    items: list[TimerItem] = []
    forbidden = [player.rect, goal_rect] + [g.rect for g in guards]
    for _ in range(5):
        pos = find_random_clear_position(walls, ITEM_SIZE[0], ITEM_SIZE[1], forbidden)
        if pos:
            it = TimerItem(item_im, pos[0], pos[1])
            items.append(it)
            forbidden.append(it.rect)

    # Main Loop
    while game["playing"]:
        dt = clock.tick(FPS) / 1000.0
        game["timer"] -= dt
        if game["timer"] <= 0.0:
            # timeout -> failure
            game["timer"] = 0.0
            game["playing"] = False
            game["win"] = False
            break

        # Events
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit()

        # Input + Movement
        keys = pygame.key.get_pressed()
        player.handle_input_and_move(keys, walls)

        # Guards
        for g in guards:
            g.move(walls)
            # penalty on collision -> reset player to start
            if player.rect.colliderect(g.rect):
                player.set_position(40, GAME_H - PLAYER_SIZE[1] - 30)

        # Items: pickup (pixel-perfect optional; rect check is sufficient for this art)
        for it in items:
            if it.active and player.rect.colliderect(it.rect):
                it.on_pickup(player, game)
                if not it.active:
                    game["inventory"] += 1

        # Randomly spawn a new TimerItem ~1/100 chance each loop
        if random.random() < SPAWN_CHANCE:
            pos = find_random_clear_position(walls, ITEM_SIZE[0], ITEM_SIZE[1],
                                             [player.rect, goal_rect] + [g.rect for g in guards] + [it.rect for it in items if it.active])
            if pos:
                items.append(TimerItem(item_im, pos[0], pos[1]))


        # Win condition: need >= required items AND reach goal
        if game["inventory"] >= game["required"] and player.rect.colliderect(goal_rect):
            game["win"] = True
            game["playing"] = False

        screen.fill((15, 15, 20))
        screen.blit(cave_bg, (0, 0))

        for w in walls:
            pygame.draw.rect(screen, (60, 60, 70), w)


        pygame.draw.rect(screen, (90, 200, 120), goal_rect)

        # Items
        for it in items:
            if it.active:
                it.draw(screen)

        # Guards
        for g in guards:
            g.draw(screen)

        # Player
        player.draw(screen)

        # Inventory bar
        pygame.draw.rect(screen, (12, 12, 14), (0, GAME_H, WIDTH, INV_H))
        pygame.draw.line(screen, (0, 0, 0), (0, GAME_H), (WIDTH, GAME_H), 3)

        # TImer text with color changes
        t = game["timer"]
        color = (240, 240, 240)
        if t <= TIMER_LOW_RED:
            color = (220, 50, 50)
        elif t <= TIMER_LOW_YELLOW:
            color = (240, 200, 60)

        font_small = pygame.font.SysFont("arial", 24)
        txt_timer = font_small.render(f"Time: {t:05.2f}s", True, color)
        screen.blit(txt_timer, (20, GAME_H + 18))

        # Inventory display
        txt_inv = font_small.render(f"Items: {game['inventory']}/{game['required']}", True, (240, 240, 240))
        screen.blit(txt_inv, (20, GAME_H + 52))

        pygame.display.flip()

    # End Screen(success/failure)
    screen.fill((0, 0, 0))
    msg = "YOU WIN!" if game["win"] else "TIME OUT! GAME OVER"
    end = pygame.font.SysFont("arial", 34).render(msg, True, (255, 255, 255))
    screen.blit(end, (WIDTH//2 - end.get_width()//2, GAME_H//2 - end.get_height()//2))
    pygame.display.flip()
    pygame.time.wait(1600)
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()




