import pygame
import random
import math
import json
import os

pygame.init()

WIDTH, HEIGHT = 900, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# ================= SAVE =================
SAVE_FILE = "save.json"

# ================= CONSTANTS =================
UNIVERSAL_ORE = "UNIVERSAL_ORE"

# ================= WORLD =================
CHUNK_SIZE = 600
TILE = 40
GRID = CHUNK_SIZE // TILE

loaded_chunks = {}

# ================= PLAYER =================
player = pygame.Rect(0, 0, 32, 32)
speed = 4

# ================= INVENTORY =================
pedestal = [None, None, None]
max_slots = 3

# ================= DROPS =================
dropped_items = []

# ================= EFFECTS =================
ritual_flash = 0

# ================= ITEMS =================
ITEMS = {
    "stick": "common",
    "stone": "common",
    "fruit": "uncommon",
    "ore": "rare",
    "animal": "rare",
    "crystal": "epic",
    "seed": "mythic",
    "artifact": "relic"
}

COLOR = {
    "common": (200,200,200),
    "uncommon": (80,220,80),
    "rare": (80,160,255),
    "epic": (180,80,255),
    "mythic": (255,215,0),
    "relic": (255,60,60)
}

# ================= CAMERA =================
cam_x = 0
cam_y = 0

# ================= SAFE COLOR =================
def safe_item_color(item):
    if not item:
        return (255, 255, 255)
    return COLOR.get(ITEMS.get(item, "relic"), (255, 255, 255))

# ================= SAVE =================
def save_game():
    data = {
        "player": [player.x, player.y],
        "pedestal": pedestal,
        "max_slots": max_slots,
        "dropped_items": dropped_items,
        "chunks": {f"{k[0]},{k[1]}": v for k, v in loaded_chunks.items()}
    }

    with open(SAVE_FILE, "w") as f:
        json.dump(data, f)

def load_game():
    global pedestal, dropped_items, loaded_chunks, max_slots

    if not os.path.exists(SAVE_FILE):
        return

    with open(SAVE_FILE, "r") as f:
        data = json.load(f)

    player.x, player.y = data["player"]
    pedestal = data["pedestal"]
    dropped_items = data["dropped_items"]
    max_slots = data.get("max_slots", 3)

    loaded_chunks = {}

    for key, ch in data["chunks"].items():
        cx, cy = map(int, key.split(","))
        loaded_chunks[(cx, cy)] = ch

# ================= CHUNK =================
def generate_chunk(cx, cy):
    random.seed(cx * 99991 + cy * 77777)

    tiles = []
    mats = []

    for y in range(GRID):
        row = []
        for x in range(GRID):

            r = random.random()

            if r < 0.12:
                t = 2
            elif r < 0.28:
                t = 1
            elif r < 0.40:
                t = 3
            elif r < 0.48:
                t = 4
            elif r < 0.56:
                t = 5
            else:
                t = 0

            row.append(t)

            if t == 0 and random.random() < 0.03:
                item = random.choice(list(ITEMS.keys()))
                rarity = ITEMS[item]

                wx = cx * CHUNK_SIZE + x * TILE
                wy = cy * CHUNK_SIZE + y * TILE

                mats.append([wx, wy, item, rarity, True])

        tiles.append(row)

    return {"tiles": tiles, "materials": mats}

def get_chunk(cx, cy):
    if (cx, cy) not in loaded_chunks:
        loaded_chunks[(cx, cy)] = generate_chunk(cx, cy)
    return loaded_chunks[(cx, cy)]

# ================= CAMERA =================
def update_cam():
    global cam_x, cam_y
    cam_x += (player.x - WIDTH//2 - cam_x) * 0.08
    cam_y += (player.y - HEIGHT//2 - cam_y) * 0.08

# ================= PICKUP =================
def try_pickup():
    for ch in loaded_chunks.values():
        for m in ch["materials"]:
            mx, my, item, rarity, alive = m
            if not alive:
                continue

            if math.hypot(player.x - mx, player.y - my) < 45:
                for i in range(len(pedestal)):
                    if pedestal[i] is None:
                        pedestal[i] = item
                        m[4] = False
                        return

    for d in dropped_items:
        if d.get("alive") and math.hypot(player.x - d["x"], player.y - d["y"]) < 45:
            for i in range(len(pedestal)):
                if pedestal[i] is None:
                    pedestal[i] = d["item"]
                    d["alive"] = False
                    return

# ================= DROP =================
def drop_item(slot):
    if slot < 0 or slot >= len(pedestal):
        return

    item = pedestal[slot]
    if not item:
        return

    dropped_items.append({
        "x": player.x,
        "y": player.y,
        "item": item,
        "alive": True
    })

    pedestal[slot] = None

# ================= RITUAL =================
def count_universal():
    return sum(1 for i in pedestal if i == UNIVERSAL_ORE)

def try_ritual():
    global max_slots, ritual_flash

    if count_universal() < 3:
        return

    removed = 0
    for i in range(len(pedestal)):
        if pedestal[i] == UNIVERSAL_ORE and removed < 3:
            pedestal[i] = None
            removed += 1

    max_slots += 1
    pedestal.append(None)

    ritual_flash = 30
    print("Ritual complete! Inventory expanded.")

# ================= INVENTORY =================
def draw_inventory():
    x = 20
    y = HEIGHT - 60

    pygame.draw.rect(screen, (20,20,20), (x-10, y-10, 500, 60))

    for i in range(len(pedestal)):
        slot_x = x + i * 45

        pygame.draw.rect(screen, (80,80,80), (slot_x, y, 35, 35), 2)

        item = pedestal[i]

        if item == UNIVERSAL_ORE:
            t = pygame.time.get_ticks()

            pulse = (math.sin(t * 0.01) + 1) * 0.5
            hue = (t * 0.3) % 360

            glow = pygame.Color(0)
            glow.hsva = (hue, 100, 100, 100)

            pygame.draw.circle(screen, glow,
                (slot_x + 17, y + 17), int(12 + pulse * 6))

            pygame.draw.circle(screen, (255,255,255),
                (slot_x + 17, y + 17), 6)

        elif item:
            pygame.draw.circle(screen, safe_item_color(item),
                (slot_x + 17, y + 17), 10)

# ================= MAIN =================
running = True

while running:
    clock.tick(60)
    screen.fill((0,0,0))

    # ================= RITUAL EFFECT =================
    if ritual_flash > 0:
        ritual_flash -= 1

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

        hue = (pygame.time.get_ticks() * 2) % 360
        color = pygame.Color(0)
        color.hsva = (hue, 100, 100, 60)

        overlay.fill((color.r, color.g, color.b, 80))
        screen.blit(overlay, (0, 0))

    # ================= EVENTS =================
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False

        if e.type == pygame.KEYDOWN:

            if e.key == pygame.K_e:
                try_pickup()

            if pygame.K_1 <= e.key <= pygame.K_9:
                drop_item(e.key - pygame.K_1)

            if e.key == pygame.K_r:
                try_ritual()

            if e.key == pygame.K_F5:
                save_game()

            if e.key == pygame.K_F9:
                load_game()

    # ================= MOVEMENT =================
    keys = pygame.key.get_pressed()
    if keys[pygame.K_w]: player.y -= speed
    if keys[pygame.K_s]: player.y += speed
    if keys[pygame.K_a]: player.x -= speed
    if keys[pygame.K_d]: player.x += speed

    update_cam()

    # ================= WORLD =================
    cx = player.x // CHUNK_SIZE
    cy = player.y // CHUNK_SIZE

    for ox in range(-2, 3):
        for oy in range(-2, 3):

            wx = cx + ox
            wy = cy + oy

            ch = get_chunk(wx, wy)

            bx = wx * CHUNK_SIZE
            by = wy * CHUNK_SIZE

            for y in range(GRID):
                for x in range(GRID):

                    t = ch["tiles"][y][x]
                    colors = [(60,200,60),(25,120,25),(30,80,200),
                              (220,220,255),(120,120,120),(80,80,80)]

                    pygame.draw.rect(screen, colors[t],
                        (bx + x*TILE - cam_x, by + y*TILE - cam_y, TILE, TILE))

            for m in ch["materials"]:
                mx, my, item, rarity, alive = m
                if alive:
                    pygame.draw.circle(screen, COLOR[rarity],
                        (int(mx - cam_x), int(my - cam_y)), 6)

    # ================= PLAYER =================
    pygame.draw.rect(screen, (0,255,0),
        (player.x - cam_x, player.y - cam_y, 32, 32))

    # ================= UI =================
    draw_inventory()

    pygame.display.flip()

pygame.quit()