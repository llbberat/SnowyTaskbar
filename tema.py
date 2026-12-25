"""Ana dosya. Kardan adam kodunuz aynı klasörde kardan.py adıyla durmalı."""
import ctypes
import json
import math
import os
import random
import subprocess
import sys
import time
import winreg

from PySide6.QtCore import QPointF, QRect, QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QApplication, QMenu, QWidget

import kardan
import noel

BACKUP = os.path.join(os.environ.get("APPDATA", ".."), "KardanAdam_tema_yedek.json")
cfg = QSettings("", "Tema")


def get(name, default):
    return cfg.value(name, default, type=type(default))


def undo_old_theme():
    """Önceki sürümün değiştirdiği Windows renk ayarlarını bir kez geri alır."""
    if not os.path.exists(BACKUP):
        return
    with open(BACKUP, encoding="utf-8") as f:
        old = json.load(f)
    for path, name, data in old:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as key:
            if data is None:
                try:
                    winreg.DeleteValue(key, name)
                except FileNotFoundError:
                    pass
            else:
                kind, value = data
                if kind == winreg.REG_BINARY:
                    value = bytes.fromhex(value)
                winreg.SetValueEx(key, name, 0, kind, value)
    os.remove(BACKUP)
    subprocess.run(["taskkill", "/f", "/im", "explorer.exe"],
                   creationflags=subprocess.CREATE_NO_WINDOW, capture_output=True)
    time.sleep(2)
    if not ctypes.windll.user32.FindWindowW("Shell_TrayWnd", None):
        subprocess.Popen("explorer.exe")


class Layer(QWidget):
    """Tıklamaları geçiren, her zaman üstte duran saydam katman."""

    def __init__(self, controller, interval):
        super().__init__()
        self.controller = controller
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
            | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(interval)

    def sync(self, enabled, rect):
        show = enabled and not self.controller.fs_hidden and rect.height() > 0
        if show:
            self.setGeometry(rect)
        if show != self.isVisible():
            self.setVisible(show)
        self.update()


world = {"overlay": None, "deer": None}


def body(sm):
    return sm.base_radius * sm.scale


def obstacles(me=None):
    """Zemindeki engeller: (merkez x, yarı genişlik, nesne)."""
    overlay, deer = world["overlay"], world["deer"]
    items = [(o.x, body(o), o) for o in overlay.snowmen if o is not me]
    items += [(b.x, b.radius, b) for b in overlay.snowballs
              if not b.dragging and b.y > overlay.height() - 60]
    if deer is not None and deer is not me and deer.isVisible():
        items.append((deer.geometry().center().x() - overlay.x(), 26, deer))
    return items


class Reindeer(Layer):
    """Karın üstünde sağa sola yürüyen ren geyiği."""
    x, speed, t = 200.0, 1.2, 0.0

    def tick(self):
        area = QApplication.primaryScreen().availableGeometry()
        self.t += 0.033
        self.x += self.speed
        if self.x > area.width() - 80 or self.x < 100:
            self.x = max(100, min(area.width() - 80, self.x))
            self.speed = -self.speed
        elif random.random() < 0.003:
            self.speed = -self.speed
        local = area.x() + self.x + 34 - world["overlay"].x()
        for x, half, other in obstacles(self):
            gap = x - local
            if abs(gap) < half + 26 and gap * self.speed > 0:
                self.speed = -self.speed
                if isinstance(other, kardan.Snowman):
                    other.dizzy = 1.6
                break
        self.sync(get("deer", True) and not get("corner", True) and self.controller.action_snow.isChecked(),
                  QRect(area.x() + int(self.x), area.bottom() - 57, 68, 52))

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.speed < 0:  # yürüdüğü yöne baksın
            p.translate(self.width(), 0)
            p.scale(-1, 1)
        p.translate(2, 4)

        noel.draw_deer(p, self.t)


original_step = kardan.Snowman.step


def walking_step(sm, dt, cursor, ground):
    original_step(sm, dt, cursor, ground)
    if sm.dragging or not get("walk", True):
        return
    if not hasattr(sm, "speed"):
        sm.speed = random.choice([-1, 1]) * random.uniform(14, 28)
        sm.hop = random.uniform(0, 6)
    if sm.x > ground.width - 40:
        sm.speed = -abs(sm.speed)
    elif sm.x < 110:  # soldaki ağacın önünde durmasın
        sm.speed = abs(sm.speed)
    elif random.random() < 0.002:
        sm.speed = -sm.speed
    for x, half, other in obstacles(sm):
        gap = x - sm.x
        reach = body(sm) + half + 3
        if abs(gap) >= reach:
            continue
        side = 1 if gap >= 0 else -1
        if sm.speed * side > 0:  # engele doğru yürüyordu: çarptı
            sm.speed = -sm.speed
            sm.dizzy = 1.6
            sm.wobble = 0.3
            if isinstance(other, kardan.Snowman):
                other.dizzy = 1.6
        sm.x -= side * min(1.5, reach - abs(gap))  # iç içe kalmasın
    sm.dizzy = max(0.0, getattr(sm, "dizzy", 0.0) - dt)
    sm.x += sm.speed * dt
    sm.hop += dt * 8
    sm.ground_y -= abs(math.sin(sm.hop)) * 2.5


original_draw = kardan.Snowman.draw


def dizzy_draw(sm, painter):
    original_draw(sm, painter)
    left = getattr(sm, "dizzy", 0.0)
    if left <= 0:
        return
    s = sm.scale
    tr = sm.top_radius * s
    head = sm.head_center()
    fx, fy = sm.look_x * tr * 0.32, sm.look_y * tr * 0.22
    y = head.y() - tr * 0.16 + fy * 0.6
    painter.save()
    painter.translate(sm.x, sm.ground_y)
    painter.rotate(math.sin(sm.wobble * 24) * sm.wobble * 28)
    painter.translate(-sm.x, -sm.ground_y)
    for side, color in ((-1, "#d81b9c"), (1, "#2456e0")):
        eye = QPointF(sm.x + side * tr * 0.36 + fx, y)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(255, 255, 255))
        painter.drawEllipse(eye, 4 * s, 4 * s)
        spiral = QPolygonF()
        for i in range(32):  # dönen sarmal göz
            angle = i * 0.45 + side * left * 14
            r = i / 31 * 3.6 * s
            spiral.append(eye + QPointF(math.cos(angle) * r, math.sin(angle) * r))
        painter.setPen(QPen(QColor(color), 1.1))
        painter.setBrush(Qt.NoBrush)
        painter.drawPolyline(spiral)
    for i in range(3):  # başın üstünde dönen yıldızcıklar
        angle = left * 6 + i * 2.1
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#ffd84a"))
        painter.drawEllipse(QPointF(sm.x + math.cos(angle) * 14,
                                    head.y() - tr - 15 + math.sin(angle) * 4), 2, 2)
    painter.restore()


class TaskbarTint(Layer):
    """Görev çubuğu üstünde buz mavisi ton ve sol köşede ren geyiği."""
    t = 0.0

    def tick(self):
        self.t += 0.1
        screen = QApplication.primaryScreen()
        full, avail = screen.geometry(), screen.availableGeometry()
        top = avail.bottom() + 1
        self.sync(get("tint", True) or get("corner", True),
                  QRect(full.x(), top, full.width(), full.bottom() - top + 1))

    def raise_top(self):
        if self.isVisible():
            # Görev çubuğunu "sahip" pencere yap: katman onunla birlikte yükselir.
            user32 = ctypes.windll.user32
            hwnd = int(self.winId())
            bar = user32.FindWindowW("Shell_TrayWnd", None)
            if bar and user32.GetWindowLongPtrW(hwnd, -8) != bar:
                user32.SetWindowLongPtrW(hwnd, -8, bar)
            ctypes.windll.user32.SetWindowPos(
                ctypes.c_void_p(int(self.winId())), ctypes.c_void_p(-1),
                0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if get("tint", True):
            color = QColor("#4fb4f0")
            color.setAlpha(int(get("tint_alpha", 30) * 2.55))
            p.fillRect(self.rect(), color)
            p.fillRect(0, 0, self.width(), 2, QColor(235, 250, 255, 210))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 90))
            rng = random.Random(7)  # kar benekleri sabit kalsın
            for _ in range(self.width() // 30):
                p.drawEllipse(QPointF(rng.uniform(0, self.width()),
                                      rng.uniform(3, self.height())), 1.3, 1.3)
        if get("corner", True):
            p.translate(14, 0)
            k = self.height() / 48
            p.scale(k, k)
            noel.draw_deer(p, 0.0)  # köşedeki geyik yerinde durur


def add_snowmen(overlay):
    for part in (0.3, 0.7):
        x = overlay.width() * part
        overlay.snowmen.append(kardan.Snowman(
            x, overlay.ground.surface_y_at(x), 16, 11,
            kardan.generate_unique_look(overlay.used_looks)))


def build_menu(controller):
    menu = QMenu("Tema Ayarları", controller.menu)
    for text, name in (("Buzlu Görev Çubuğu", "tint"), ("Geyik Görev Çubuğunda", "corner"),
                       ("Yürüyen Geyik", "deer"), ("Kardan Adamlar Dolaşsın", "walk")):
        action = QAction(text, menu, checkable=True)
        action.setChecked(get(name, True))
        action.toggled.connect(lambda on, name=name: cfg.setValue(name, on))
        menu.addAction(action)
    level = menu.addMenu("Buz Yoğunluğu")
    for v in (10, 20, 30, 45, 60):
        level.addAction(f"%{v}", lambda v=v: cfg.setValue("tint_alpha", v))
    controller.menu.insertMenu(controller.action_autostart, menu)


def launch_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    return f'"{sys.executable}" "{os.path.abspath(__file__)}"'


def main():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW(None, False, kardan.APP_NAME)
    if ctypes.get_last_error() == 183:  # zaten çalışıyor
        return

    kardan.get_executable_command = launch_command
    sys.excepthook = kardan.excepthook
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    undo_old_theme()

    noel.install(kardan)
    controller = kardan.AppController(app)
    build_menu(controller)
    kardan.Snowman.step = walking_step
    kardan.Snowman.draw = dizzy_draw
    world["overlay"] = controller.overlay
    add_snowmen(controller.overlay)
    deer = world["deer"] = Reindeer(controller, 33)
    tint = TaskbarTint(controller, 100)
    keep_top = QTimer()
    keep_top.timeout.connect(tint.raise_top)
    keep_top.start(30)
    code = app.exec()
    del deer
    sys.exit(code)


if __name__ == "__main__":
    main()
