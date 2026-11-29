import pygame
import math
import random
import array
import sys

pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()

info = pygame.display.Info()
WIDTH, HEIGHT = info.current_w, info.current_h
CX, CY = WIDTH // 2, HEIGHT // 2
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
FPS = 60

BG = (12, 14, 24)
CYAN = (0, 229, 255)
GOLD = (255, 214, 0)
RED = (255, 46, 99)
GREEN = (8, 217, 110)
PURPLE = (180, 70, 255)
ORANGE = (255, 115, 0)
WHITE = (240, 240, 255)
BTN = (26, 32, 54)

S = min(WIDTH, HEIGHT) / 650.0
F_TITLE = pygame.font.SysFont("Arial", int(46 * S), bold=True)
F_MAIN = pygame.font.SysFont("Arial", int(24 * S), bold=True)
F_SMALL = pygame.font.SysFont("Arial", int(18 * S))


def tone(f1, f2, dur, vol=0.25):
    sr = 44100
    n = int(sr * dur)
    buf = array.array('h')
    for i in range(n):
        p = i / n
        f = f1 + (f2 - f1) * p
        buf.append(int(32767 * vol * (1.0 - p) * math.sin(2 * math.pi * f * (i / sr))))
    return pygame.mixer.Sound(buffer=buf)


SND = {
    "click": tone(650, 850, 0.08, 0.2),
    "hit_s": tone(520, 780, 0.12, 0.25),
    "heal": tone(400, 950, 0.25, 0.25),
    "dmg": tone(180, 55, 0.35, 0.4),
    "boss": tone(220, 620, 0.22, 0.35),
    "ok": tone(600, 900, 0.15, 0.25),
    "win": tone(440, 1100, 0.6, 0.3),
}


def draw_btn(surf, cx, cy, w, h, text, col=CYAN):
    r = pygame.Rect(cx - w // 2, cy - h // 2, w, h)
    pygame.draw.rect(surf, BTN, r, border_radius=14)
    pygame.draw.rect(surf, col, r, 3, border_radius=14)
    t = F_MAIN.render(text, True, WHITE)
    surf.blit(t, (cx - t.get_width() // 2, cy - t.get_height() // 2))


class Orb:
    def __init__(self, mult, is_boss=False):
        self.is_boss = is_boss
        self.hp = 5 if is_boss else 1
        self.rad = int((28 if is_boss else 12) * S)
        self.base_spd = (2.9 if is_boss else random.uniform(2.6, 3.8) * mult) * S
        self.is_heal = False if is_boss else (random.random() < 0.3)
        self.col = ORANGE if is_boss else (GREEN if self.is_heal else RED)
        self.respawn()

    def respawn(self):
        self.ang = random.uniform(0, math.pi * 2)
        d = max(WIDTH, HEIGHT) // 2 + 35
        self.x = CX + math.cos(self.ang) * d
        self.y = CY + math.sin(self.ang) * d
        self.spd = self.base_spd + ((5 - self.hp) * 0.55 * S if self.is_boss else 0)

    def update(self):
        self.x -= math.cos(self.ang) * self.spd
        self.y -= math.sin(self.ang) * self.spd

    def dist(self):
        return math.hypot(self.x - CX, self.y - CY)

    def draw(self, surf):
        pygame.draw.circle(surf, self.col, (int(self.x), int(self.y)), self.rad)
        if self.is_boss:
            t = F_MAIN.render(str(self.hp), True, WHITE)
            surf.blit(t, (int(self.x) - t.get_width() // 2, int(self.y) - t.get_height() // 2))
        else:
            pygame.draw.circle(surf, WHITE, (int(self.x), int(self.y)), max(3, self.rad // 3))
class Game:
    def __init__(self):
        self.state = "MENU"
        self.reset()

    def reset(self):
        self.core_r = int(34 * S)
        self.sh_r = int(80 * S)
        self.sh_arc = math.radians(90)
        self.sh_ang = 0.0
        self.hp = 100
        self.q_id = 1
        self.prog = 0
        self.targ = 8
        self.orbs = set()
        self.boss = None
        self.timer = 0
        self.secs = (
            {"c": RED, "a": 0.0},
            {"c": GREEN, "a": math.pi / 2},
            {"c": CYAN, "a": math.pi},
            {"c": PURPLE, "a": -math.pi / 2}
        )
        self.code = (0, 2, 2, 3)
        self.step = 0
        self.p_time = 30.0

    def norm(self, a):
        while a > math.pi:
            a -= 2 * math.pi
        while a < -math.pi:
            a += 2 * math.pi
        return a

    def next_q(self):
        self.q_id += 1
        self.prog = 0
        if self.q_id == 2:
            self.targ = 4
            self.sh_arc = math.radians(78)
        elif self.q_id == 3:
            self.orbs.clear()
            self.sh_arc = math.radians(72)
            self.boss = Orb(1.0, True)
        elif self.q_id == 4:
            self.boss = None
            self.state = "PUZZLE"

    def check_code(self):
        best = 0
        md = 999.0
        for i, s in enumerate(self.secs):
            d = abs(self.norm(self.sh_ang - s.get("a")))
            if d < md:
                md = d
                best = i
        if best == self.code.__getitem__(self.step):
            SND.get("ok").play()
            self.step += 1
            if self.step >= 4:
                SND.get("win").play()
                self.state = "WIN"
        else:
            SND.get("dmg").play()
            self.hp -= 35
            angs = list((0.0, math.pi / 2, math.pi, -math.pi / 2))
            random.shuffle(angs)
            for s, a in zip(self.secs, angs):
                s.update({"a": a})
            if self.hp <= 0:
                self.hp = 0
                self.state = "LOSE"

    def touch(self, pos, down=True):
        px, py = pos
        if self.state == "MENU" and down:
            if py < CY + int(70 * S):
                SND.get("click").play()
                self.reset()
                self.state = "PLAY"
            else:
                pygame.quit()
                sys.exit()
            return
        if self.state in ("WIN", "LOSE") and down:
            SND.get("click").play()
            self.reset()
            self.state = "PLAY"
            return
        if self.state == "PUZZLE" and down and py > HEIGHT - int(140 * S):
            self.check_code()
            return
        if self.state in ("PLAY", "PUZZLE"):
            self.sh_ang = math.atan2(py - CY, px - CX)

    def update(self, dt):
        if self.state == "PUZZLE":
            self.p_time -= dt
            if self.p_time <= 0:
                SND.get("dmg").play()
                self.hp = 0
                self.state = "LOSE"
            return
        if self.state != "PLAY":
            return
        if self.q_id == 3 and self.boss:
            self.boss.update()
            d = self.boss.dist()
            if self.sh_r - 15 <= d <= self.sh_r + self.boss.rad:
                if abs(self.norm(self.boss.ang - self.sh_ang)) <= self.sh_arc / 2:
                    SND.get("boss").play()
                    self.boss.hp -= 1
                    if self.boss.hp <= 0:
                        self.next_q()
                    else:
                        self.boss.respawn()
                    return
            if d <= self.core_r + self.boss.rad:
                SND.get("dmg").play()
                self.hp -= 40
                if self.hp <= 0:
                    self.hp = 0
                    self.state = "LOSE"
                else:
                    self.boss.hp = 5
                    self.boss.respawn()
            return
        self.timer += 1
        if self.timer >= 55:
            self.orbs.add(Orb(1.1 if self.q_id == 1 else 1.35))
            self.timer = 0
        rem = set()
        for o in list(self.orbs):
            o.update()
            d = o.dist()
            if self.sh_r - 12 <= d <= self.sh_r + 12:
                if abs(self.norm(o.ang - self.sh_ang)) <= self.sh_arc / 2:
                    SND.get("hit_s").play()
                    if o.is_heal and self.q_id == 2:
                        self.prog = 0
                    elif not o.is_heal and self.q_id == 1:
                        self.prog += 1
                        if self.prog >= self.targ:
                            self.next_q()
                    rem.add(o)
                    continue
            if d <= self.core_r + o.rad:
                if o.is_heal:
                    SND.get("heal").play()
                    self.hp = min(100, self.hp + 10)
                    if self.q_id == 2:
                        self.prog += 1
                        if self.prog >= self.targ:
                            self.next_q()
                else:
                    SND.get("dmg").play()
                    self.hp -= 25
                    if self.q_id == 1:
                        self.prog = 0
                    if self.hp <= 0:
                        self.hp = 0
                        self.state = "LOSE"
                rem.add(o)
        self.orbs -= rem

    def draw(self):
        SCREEN.fill(BG)
        if self.state == "MENU":
            pygame.draw.circle(SCREEN, (22, 28, 48), (CX, CY), int(150 * S), 2)
            t1 = F_TITLE.render("NEON CORE", True, CYAN)
            t2 = F_MAIN.render("ПРОТОКОЛ ОМЕГА", True, GOLD)
            SCREEN.blit(t1, (CX - t1.get_width() // 2, CY - int(180 * S)))
            SCREEN.blit(t2, (CX - t2.get_width() // 2, CY - int(120 * S)))
            draw_btn(SCREEN, CX, CY + int(10 * S), int(300 * S), int(65 * S), "ГРАТИ", CYAN)
            draw_btn(SCREEN, CX, CY + int(100 * S), int(300 * S), int(65 * S), "ВИХІД", RED)
            pygame.display.flip()
            return
        if self.state == "PUZZLE":
            r = int(165 * S)
            for s in self.secs:
                sx = CX + math.cos(s.get("a")) * r
                sy = CY + math.sin(s.get("a")) * r
                pygame.draw.circle(SCREEN, s.get("c"), (int(sx), int(sy)), int(30 * S))
                pygame.draw.circle(SCREEN, BG, (int(sx), int(sy)), int(18 * S))
            draw_btn(SCREEN, CX, HEIGHT - int(75 * S), int(340 * S), int(68 * S), "ФІКСУВАТИ СЕКТОР", GOLD)
        pygame.draw.circle(SCREEN, CYAN, (CX, CY), self.core_r)
        rc = pygame.Rect(CX - self.sh_r, CY - self.sh_r, self.sh_r * 2, self.sh_r * 2)
        pygame.draw.arc(SCREEN, GOLD, rc, -self.sh_ang - self.sh_arc / 2, -self.sh_ang + self.sh_arc / 2, max(5, int(8 * S)))
        for o in self.orbs:
            o.draw(SCREEN)
        if self.boss:
            self.boss.draw(SCREEN)
        bw, bh = int(220 * S), int(20 * S)
        pygame.draw.rect(SCREEN, (40, 45, 65), (20, 35, bw, bh), border_radius=8)
        pygame.draw.rect(SCREEN, CYAN if self.hp > 30 else RED, (20, 35, int(bw * (self.hp / 100)), bh), border_radius=8)
        if self.state == "PLAY":
            msgs = (
                f"КВЕСТ 1: Відбий {self.prog}/{self.targ} уламків",
                f"КВЕСТ 2: Поглини {self.prog}/{self.targ} зелених сфер",
                f"БОС 'ТИТАН': Відбий {self.boss.hp if self.boss else 5} разів поспіль!"
                )
            txt = msgs.__getitem__(self.q_id - 1)
            sf = F_SMALL.render(txt, True, ORANGE if self.q_id == 3 else GOLD)
            SCREEN.blit(sf, (CX - sf.get_width() // 2, int(75 * S)))
        elif self.state == "PUZZLE":
            hints = (
                "1: Колір уламків, що руйнують ядро.",
                "2: На 180 градусів від попереднього.",
                "3: Колір самого енергетичного ядра.",
                "4: Суміш першого та третього кольорів."
            )
            t1 = F_MAIN.render(f"ОМЕГА | ЧАС: {self.p_time:.1f}с", True, RED)
            t2 = F_SMALL.render(hints.__getitem__(self.step), True, WHITE)
            SCREEN.blit(t1, (CX - t1.get_width() // 2, int(75 * S)))
            SCREEN.blit(t2, (CX - t2.get_width() // 2, int(115 * S)))
        elif self.state in ("WIN", "LOSE"):
            ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 195))
            SCREEN.blit(ov, (0, 0))
            msg = "РЕАКТОР СТАБІЛІЗОВАНО!" if self.state == "WIN" else "КРИТИЧНИЙ ЗБІЙ ЯДРА"
            t1 = F_TITLE.render(msg, True, GREEN if self.state == "WIN" else RED)
            SCREEN.blit(t1, (CX - t1.get_width() // 2, CY - int(60 * S)))
            draw_btn(SCREEN, CX, CY + int(60 * S), int(300 * S), int(65 * S), "ГРАТИ ЗАНОВО", CYAN)
        pygame.display.flip()


def main():
    clock = pygame.time.Clock()
    g = Game()
    while True:
        dt = clock.tick(FPS) / 1000.0
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif e.type == pygame.MOUSEBUTTONDOWN:
                g.touch(e.pos, True)
            elif e.type == pygame.FINGERDOWN:
                g.touch((int(e.x * WIDTH), int(e.y * HEIGHT)), True)
            elif e.type == pygame.FINGERMOTION:
                g.touch((int(e.x * WIDTH), int(e.y * HEIGHT)), False)
        g.update(dt)
        g.draw()


if __name__ == "__main__":
    main()

