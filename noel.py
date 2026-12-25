"""Noel Baba, hediyeler ve geyikli kızak. tema.py ile aynı klasörde durmalı."""
import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen

GIFT_COLORS = ["#d02e3e", "#2a80d4", "#349c5c", "#8a48b9", "#e08a1e"]


def line(p, color, width, *pts):
    p.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap))
    for a, b in zip(pts, pts[1:]):
        p.drawLine(QPointF(*a), QPointF(*b))


def oval(p, color, x, y, rx, ry):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(QPointF(x, y), rx, ry)


def box(p, color, x, y, w, h, r=2):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(QRectF(x, y, w, h), r, r)


def draw_deer(p, t):
    """Sağa bakan geyik. Ayaklar y=44 hizasında."""
    step = math.sin(t * 9) * 4
    for x, d in ((13, 1), (18, -1), (29, -1), (34, 1)):
        line(p, "#7a4a28", 3, (x, 32), (x + step * d, 44))
    oval(p, "#a0663a", 23, 30, 14, 8)
    oval(p, "#f4e6d0", 10, 27, 3, 3)
    line(p, "#a0663a", 7, (32, 28), (39, 19))
    line(p, "#e8c590", 2, (38, 11), (35, 4), (30, 3))
    line(p, "#e8c590", 2, (35, 4), (36, 1))
    line(p, "#e8c590", 2, (43, 11), (46, 4), (51, 3))
    line(p, "#e8c590", 2, (46, 4), (45, 1))
    oval(p, "#a0663a", 41, 17, 7, 7)
    oval(p, "#b97b4a", 47, 20, 5, 4)
    oval(p, "#22242a", 42, 15, 1.4, 1.6)
    line(p, "#c92f3f", 3, (33, 23), (39, 27))
    oval(p, "#ffd24a", 37, 29, 2, 2)
    oval(p, "#ff3b46", 52, 19, 2.6, 2.6)


def draw_santa(p, x, y, t, walking):
    """(x, y) Noel Baba'nın ayaklarının ortası."""
    step = math.sin(t * 10) * 3 if walking else 0
    line(p, "#2b2b30", 5, (x - 5, y - 10), (x - 5 + step, y - 2))
    line(p, "#2b2b30", 5, (x + 5, y - 10), (x + 5 - step, y - 2))
    oval(p, "#c9242f", x, y - 19, 12, 12)
    box(p, "#f7f9ff", x - 2, y - 30, 4, 21)
    box(p, "#22242a", x - 12, y - 18, 24, 4)
    box(p, "#ffd24a", x - 3, y - 19, 6, 6, 1)
    line(p, "#c9242f", 5, (x - 9, y - 25), (x - 16, y - 17 - step))
    line(p, "#c9242f", 5, (x + 9, y - 25), (x + 16, y - 17 + step))
    oval(p, "#f2c3a0", x, y - 35, 7, 7)
    oval(p, "#f7f9ff", x, y - 29, 8, 6)
    oval(p, "#22242a", x - 3, y - 37, 1.2, 1.2)
    oval(p, "#22242a", x + 3, y - 37, 1.2, 1.2)
    oval(p, "#e8746a", x, y - 34, 2, 2)
    line(p, "#c9242f", 7, (x - 4, y - 43), (x + 3, y - 46), (x + 10, y - 42))
    box(p, "#f7f9ff", x - 9, y - 43, 18, 4)
    oval(p, "#f7f9ff", x + 11, y - 41, 3, 3)


class Noel:
    def __init__(self, overlay):
        self.o = overlay
        self.x, self.dir, self.t = 220.0, 1, 0.0
        self.state = "walk"   # walk, deliver, sleigh_in, board, fly_out, gone, fly_in
        self.gifts = []       # her hediye: renk
        self.sx = self.sy = 0.0

    def ground(self, x):
        return self.o.ground.surface_y_at(x)

    def gift_rect(self, i):
        x = 72 + i * 19
        return QRectF(x, self.ground(x + 8) - 13, 16, 14)

    def present(self):
        return self.state in ("walk", "deliver", "sleigh_in", "board")

    def santa_rect(self):
        return QRectF(self.x - 17, self.ground(self.x) - 50, 34, 52)

    def hit(self, pos):
        if self.state == "walk" and self.santa_rect().contains(pos):
            return "santa"
        for i in range(len(self.gifts)):
            if self.gift_rect(i).adjusted(-1, -3, 1, 2).contains(pos):
                return i
        return None

    def click(self, what):
        if what == "santa":
            if len(self.gifts) >= 5:
                self.call_sleigh()
            else:
                self.state = "deliver"
        else:
            self.gifts.pop(what)

    def call_sleigh(self):
        self.state = "sleigh_in"
        self.sx, self.sy = self.x - 140, -20.0

    def fly(self, tx, ty, dt):
        dx, dy = tx - self.sx, ty - self.sy
        dist = math.hypot(dx, dy)
        move = 230 * dt
        if dist <= move:
            self.sx, self.sy = tx, ty
            return True
        self.sx += dx / dist * move
        self.sy += dy / dist * move
        return False

    def walk_to(self, tx, speed, dt):
        self.dir = 1 if tx > self.x else -1
        if abs(tx - self.x) <= speed * dt:
            self.x = tx
            return True
        self.x += self.dir * speed * dt
        return False

    def step(self, dt):
        self.t += dt
        if self.state == "walk":  # ağacın etrafında dolaşır
            if self.x > 340:
                self.dir = -1
            elif self.x < 90:
                self.dir = 1
            elif random.random() < 0.004:
                self.dir = -self.dir
            self.x += self.dir * 22 * dt
        elif self.state == "deliver":
            if self.walk_to(72 + len(self.gifts) * 19 + 20, 70, dt):
                self.gifts.append(GIFT_COLORS[len(self.gifts) % len(GIFT_COLORS)])
                if len(self.gifts) >= 5:
                    self.call_sleigh()
                else:
                    self.state = "walk"
        elif self.state == "sleigh_in":
            if self.fly(self.x + 45, self.ground(self.x + 45), dt):
                self.state = "board"
        elif self.state == "board":
            if self.walk_to(self.sx, 55, dt):
                self.state = "fly_out"
        elif self.state == "fly_out":
            self.sx += 230 * dt
            self.sy = max(58.0, self.sy - 55 * dt)
            if self.sx > self.o.width() + 60:
                self.state = "gone"
        elif self.state == "gone":
            if len(self.gifts) <= 2:
                self.state = "fly_in"
                self.sx, self.sy = self.o.width() + 60.0, 55.0
        elif self.state == "fly_in":
            if self.fly(230, self.ground(230), dt):
                self.x, self.dir, self.state = 230.0, -1, "walk"

    def draw_sleigh(self, p, rider, left):
        p.save()
        p.translate(self.sx, self.sy)
        if left:
            p.scale(-1, 1)
        line(p, "#6b4a2c", 1.5, (20, -16), (95, -18))  # koşumlar
        for i, x in enumerate((34, 80)):
            p.save()
            p.translate(x, -46 + math.sin(self.t * 6 + i) * 2)
            draw_deer(p, self.t + i)
            p.restore()
        if rider:
            draw_santa(p, -2, -4, self.t, False)
        box(p, "#b3202c", -24, -22, 46, 18, 7)
        box(p, "#8e1720", -28, -34, 8, 22, 4)
        box(p, "#ffd24a", -24, -23, 46, 3)
        line(p, "#d8a93a", 3, (-26, -1), (20, -1), (28, -8))
        line(p, "#d8a93a", 2, (-14, -5), (-14, -1))
        line(p, "#d8a93a", 2, (12, -5), (12, -1))
        p.restore()

    def draw(self, p):
        for i, color in enumerate(self.gifts):
            r = self.gift_rect(i)
            box(p, color, r.x(), r.y(), r.width(), r.height())
            box(p, "#ffe066", r.center().x() - 1.5, r.y(), 3, r.height(), 0)
            box(p, "#ffe066", r.x(), r.center().y() - 1.5, r.width(), 3, 0)
            oval(p, "#ffe066", r.center().x() - 3, r.y() - 1, 3, 2)
            oval(p, "#ffe066", r.center().x() + 3, r.y() - 1, 3, 2)
        if self.state in ("sleigh_in", "board"):
            self.draw_sleigh(p, False, False)
        elif self.state in ("fly_out", "fly_in"):
            self.draw_sleigh(p, True, self.state == "fly_in")
        if self.present():
            draw_santa(p, self.x, self.ground(self.x), self.t, True)


def install(kardan):
    """Kardan adam penceresine Noel Baba'yı ekler. AppController'dan önce çağrılır."""
    cls = kardan.SnowOverlayWidget
    interactive, press = cls._is_point_interactive, cls.mousePressEvent
    step, paint = cls.step, cls.paintEvent

    def noel(self):
        if not hasattr(self, "noel"):
            self.noel = Noel(self)
        return self.noel

    def new_interactive(self, pos):
        if self.snow_enabled and noel(self).hit(pos) is not None:
            return True
        return interactive(self, pos)

    def new_press(self, event):
        if self.snow_enabled and event.button() == Qt.MouseButton.LeftButton:
            what = noel(self).hit(event.position())
            if what is not None:
                noel(self).click(what)
                event.accept()
                return
        press(self, event)

    def new_step(self, dt):
        if self.snow_enabled:
            noel(self).step(dt)
        step(self, dt)

    def new_paint(self, event):
        paint(self, event)
        if self.snow_enabled:
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            noel(self).draw(p)

    cls._is_point_interactive, cls.mousePressEvent = new_interactive, new_press
    cls.step, cls.paintEvent = new_step, new_paint
