import pygame
import random
import os

LANES = [200,300,400]
SPEED_BASE = 5

def load_image(name,w,h):
    try:
        img = pygame.image.load(os.path.join('assets','images',name)).convert_alpha()
        return pygame.transform.scale(img,(w,h))
    except:
        surf = pygame.Surface((w,h))
        surf.fill((255,0,255))
        return surf

class Player(pygame.sprite.Sprite):
    def __init__(self,color):
        super().__init__()
        self.image = load_image(f"player_{color}.png",40,70)
        self.rect = self.image.get_rect(center=(300,500))
        self.speed = 6

        self.active_power=None
        self.powerup_timer=0
        self.shield_active=False
        self.slow_timer=0

    def activate_power(self,type_):
        self.active_power=type_
        self.powerup_timer=pygame.time.get_ticks()+4000

        self.shield_active=False

        if type_=="Shield":
            self.shield_active=True

    def update(self):
        keys=pygame.key.get_pressed()
        sp=self.speed

        if self.active_power=="Nitro":
            sp*=1.5

        if pygame.time.get_ticks()<self.slow_timer:
            sp*=0.5

        if keys[pygame.K_LEFT] and self.rect.left>150:
            self.rect.x-=sp
        if keys[pygame.K_RIGHT] and self.rect.right<450:
            self.rect.x+=sp

        if pygame.time.get_ticks()>self.powerup_timer:
            self.active_power=None
            self.shield_active=False

class Enemy(pygame.sprite.Sprite):
    def __init__(self,difficulty,score):
        super().__init__()
        self.image = load_image("enemy.png",40,70)
        self.rect = self.image.get_rect(center=(random.choice(LANES),-100))

        base = SPEED_BASE + (score//500)
        if difficulty=="hard":
            base+=2
        self.speed=base

    def update(self):
        self.rect.y+=self.speed
        if self.rect.top>600:
            self.kill()

class Obstacle(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image=load_image("obstacle.png",40,40)
        self.rect=self.image.get_rect(center=(random.choice(LANES),-50))

    def update(self):
        self.rect.y+=SPEED_BASE
        if self.rect.top>600:
            self.kill()

class OilSpill(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image=load_image("obstacle.png",40,20)
        self.rect=self.image.get_rect(center=(random.choice(LANES),-50))

    def update(self):
        self.rect.y+=SPEED_BASE
        if self.rect.top>600:
            self.kill()

class SpeedStrip(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image=pygame.Surface((40,20))
        self.image.fill((0,255,255))
        self.rect=self.image.get_rect(center=(random.choice(LANES),-50))

    def update(self):
        self.rect.y+=SPEED_BASE
        if self.rect.top>600:
            self.kill()

class PowerUp(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.type=random.choice(["Nitro","Shield","Repair"])
        self.image=load_image(self.type.lower()+".png",30,30)
        self.rect=self.image.get_rect(center=(random.choice(LANES),-50))

    def update(self):
        self.rect.y+=SPEED_BASE
        if self.rect.top>600:
            self.kill()