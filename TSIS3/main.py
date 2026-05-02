import pygame
import sys
import os
from persistence import load_settings, save_settings, load_leaderboard, save_score
from ui import Button, TextInput
from racer import Player, Enemy, Obstacle, PowerUp, OilSpill, SpeedStrip

os.chdir(os.path.dirname(os.path.abspath(__file__)))

pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 600, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("TSIS 3: Racer")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 36)

settings = load_settings()

# --- sounds ---
def load_sound(name):
    try:
        return pygame.mixer.Sound(os.path.join('assets', 'sounds', name))
    except:
        return None

snd_crash = load_sound('crash.wav')
snd_powerup = load_sound('powerup.wav')

# --- state ---
state = "MENU"
player_name = "Player"
score = 0
distance = 0

all_sprites = pygame.sprite.Group()
enemies = pygame.sprite.Group()
obstacles = pygame.sprite.Group()
powerups = pygame.sprite.Group()
hazards = pygame.sprite.Group()
player = None

# --- buttons ---
btn_play = Button(200,150,200,50,"Play")
btn_board = Button(200,220,200,50,"Leaderboard")
btn_settings = Button(200,290,200,50,"Settings")
btn_quit = Button(200,360,200,50,"Quit")

btn_easy = Button(200,150,200,50,"Easy")
btn_normal = Button(200,220,200,50,"Normal")
btn_hard = Button(200,290,200,50,"Hard")

btn_red = Button(50,380,150,40,"Red")
btn_green = Button(225,380,150,40,"Green")
btn_blue = Button(400,380,150,40,"Blue")

btn_sound = Button(200,440,200,40,"Toggle Sound")

btn_back = Button(200,500,200,50,"Back")
btn_retry = Button(200,350,200,50,"Retry")
btn_menu = Button(200,420,200,50,"Main Menu")

name_input = TextInput(200,250,200,40)

# --- timers ---
SPAWN_ENEMY = pygame.USEREVENT+1
SPAWN_OBSTACLE = pygame.USEREVENT+2
SPAWN_POWERUP = pygame.USEREVENT+3
SPAWN_HAZARD = pygame.USEREVENT+4
SPAWN_EVENT = pygame.USEREVENT+5

pygame.time.set_timer(SPAWN_ENEMY,1500)
pygame.time.set_timer(SPAWN_OBSTACLE,2500)
pygame.time.set_timer(SPAWN_POWERUP,6000)
pygame.time.set_timer(SPAWN_HAZARD,3000)
pygame.time.set_timer(SPAWN_EVENT,7000)

def safe_spawn(obj):
    if not obj.rect.colliderect(player.rect.inflate(0,200)):
        all_sprites.add(obj)
        return True
    return False

def reset_game():
    global player, score, distance
    all_sprites.empty()
    enemies.empty()
    obstacles.empty()
    powerups.empty()
    hazards.empty()

    player = Player(settings["car_color"])
    all_sprites.add(player)

    score = 0
    distance = 0

def draw_hud():
    screen.blit(font.render(f"Score: {int(score)}", True, (255,255,255)), (10,10))
    screen.blit(font.render(f"Dist: {int(distance)}", True, (255,255,255)), (10,40))

    if player.active_power:
        time_left = max(0,(player.powerup_timer - pygame.time.get_ticks())//1000)
        screen.blit(font.render(f"{player.active_power}:{time_left}s", True,(0,255,255)), (10,70))

running = True
while running:
    screen.fill((50,150,50))
    pygame.draw.rect(screen,(40,40,40),(150,0,300,600))

    for y in range(0,600,40):
        pygame.draw.rect(screen,(255,255,255),(245,(y+int(distance*10))%600,10,20))
        pygame.draw.rect(screen,(255,255,255),(345,(y+int(distance*10))%600,10,20))

    events = pygame.event.get()
    for event in events:
        if event.type == pygame.QUIT:
            running = False

        if state == "MENU":
            if btn_play.is_clicked(event): state="NAME_INPUT"
            if btn_board.is_clicked(event): state="LEADERBOARD"
            if btn_settings.is_clicked(event): state="SETTINGS"
            if btn_quit.is_clicked(event): running=False

        elif state == "SETTINGS":
            if btn_back.is_clicked(event): state="MENU"

            if btn_easy.is_clicked(event):
                settings["difficulty"]="easy"
            if btn_normal.is_clicked(event):
                settings["difficulty"]="normal"
            if btn_hard.is_clicked(event):
                settings["difficulty"]="hard"

            if btn_red.is_clicked(event): settings["car_color"]="red"
            if btn_green.is_clicked(event): settings["car_color"]="green"
            if btn_blue.is_clicked(event): settings["car_color"]="blue"

            if btn_sound.is_clicked(event):
                settings["sound"] = not settings["sound"]

            save_settings(settings)

        elif state == "NAME_INPUT":
            name_input.handle_event(event)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                player_name = name_input.text or "Player"
                reset_game()
                state="PLAY"

        elif state == "PLAY":
            if event.type == SPAWN_ENEMY:
                e = Enemy(settings["difficulty"], score)
                if safe_spawn(e):
                    enemies.add(e)

            if event.type == SPAWN_OBSTACLE:
                o = Obstacle()
                if safe_spawn(o):
                    obstacles.add(o)

            if event.type == SPAWN_POWERUP:
                p = PowerUp()
                if safe_spawn(p):
                    powerups.add(p)

            if event.type == SPAWN_HAZARD:
                h = OilSpill()
                if safe_spawn(h):
                    hazards.add(h)

            if event.type == SPAWN_EVENT:
                s = SpeedStrip()
                if safe_spawn(s):
                    hazards.add(s)

        elif state == "LEADERBOARD":
            if btn_back.is_clicked(event): state="MENU"

        elif state == "GAMEOVER":
            if btn_retry.is_clicked(event):
                reset_game()
                state="PLAY"
            if btn_menu.is_clicked(event): state="MENU"

    # --- DRAW ---
    if state == "PLAY":
        all_sprites.update()

        distance += 0.1
        score += 0.2

        # --- collisions ---
        hit_enemy = pygame.sprite.spritecollideany(player, enemies)
        hit_obstacle = pygame.sprite.spritecollideany(player, obstacles)

        if hit_enemy or hit_obstacle:
            if settings["sound"] and snd_crash:
                snd_crash.play()

            if player.shield_active:
                player.shield_active = False
                if hit_enemy: hit_enemy.kill()
                if hit_obstacle: hit_obstacle.kill()

            elif player.crashes_allowed > 0:
                player.crashes_allowed -= 1
                player.shield_active = True
                player.powerup_timer = pygame.time.get_ticks() + 2000

            else:
                save_score(player_name, int(score), int(distance))
                state = "GAMEOVER"

        # --- hazards ---
        if pygame.sprite.spritecollideany(player, hazards):
            player.slow_timer = pygame.time.get_ticks()+2000

        # --- powerups ---
        hits = pygame.sprite.spritecollide(player, powerups, True)
        for h in hits:
            player.activate_power(h.type)
            if settings["sound"] and snd_powerup:
                snd_powerup.play()

        all_sprites.draw(screen)
        draw_hud()

    elif state == "MENU":
        btn_play.draw(screen)
        btn_board.draw(screen)
        btn_settings.draw(screen)
        btn_quit.draw(screen)

    elif state == "SETTINGS":
        screen.fill((40,40,40))
        btn_easy.draw(screen)
        btn_normal.draw(screen)
        btn_hard.draw(screen)

        btn_red.draw(screen)
        btn_green.draw(screen)
        btn_blue.draw(screen)

        btn_sound.draw(screen)
        btn_back.draw(screen)

    elif state == "LEADERBOARD":
        screen.fill((30,30,30))
        board = load_leaderboard()
        for i,e in enumerate(board):
            txt=f"{i+1}. {e['name']} {e['score']} pts ({e['distance']})"
            screen.blit(font.render(txt,True,(255,255,255)),(120,50+i*35))
        btn_back.draw(screen)

    elif state == "GAMEOVER":
        screen.fill((0,0,0))
        screen.blit(font.render(f"GAME OVER {int(score)}",True,(255,0,0)),(180,200))
        btn_retry.draw(screen)
        btn_menu.draw(screen)

    elif state == "NAME_INPUT":
        screen.blit(font.render("Enter Name:",True,(255,255,255)),(200,200))
        name_input.draw(screen)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()