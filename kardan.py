import ctypes
import math
import os
import random
import sys
import traceback
import winreg
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QCursor,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

# ---------------------------------------------------------------------------
# Tek yerden kontrol edilen ayarlar
# ---------------------------------------------------------------------------
SNOW_FALL_HEIGHT = 110       # Karın gökten yağdığı pencere yüksekliği (px)
TREE_HEIGHT = 110.0           # Sol köşedeki yılbaşı ağacının yüksekliği (px)
SNOW_MAX_HEIGHT = 18.0        # Zemindeki maksimum kar yığılma kalınlığı (px)

# ---------------------------------------------------------------------------
# Windows API yardımcıları
# ---------------------------------------------------------------------------
user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_NOACTIVATE = 0x08000000

HWND_TOPMOST = -1
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010

QUNS_RUNNING_D3D_FULL_SCREEN = 3
QUNS_PRESENTATION_MODE = 4

APP_NAME = "TaskbarSnowman"
RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"

user32.GetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t


def set_window_click_through(hwnd: int, enable: bool) -> None:
    if not hwnd:
        return
    style = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
    new_style = style | WS_EX_LAYERED | WS_EX_NOACTIVATE
    if enable:
        new_style |= WS_EX_TRANSPARENT
    else:
        new_style &= ~WS_EX_TRANSPARENT
    if new_style != style:
        user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, new_style)
        user32.SetWindowPos(
            hwnd,
            HWND_TOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
        )


def is_fullscreen_app_active() -> bool:
    state = ctypes.c_int()
    hr = shell32.SHQueryUserNotificationState(ctypes.byref(state))
    return hr == 0 and state.value in (
        QUNS_RUNNING_D3D_FULL_SCREEN,
        QUNS_PRESENTATION_MODE,
    )


def get_executable_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    return f'"{sys.executable}" "{os.path.abspath(__file__)}"'


def is_autostart_enabled() -> bool:
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_READ
        ) as key:
            winreg.QueryValueEx(key, APP_NAME)
            return True
    except OSError:
        return False


def set_autostart(enabled: bool) -> None:
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                winreg.SetValueEx(
                    key, APP_NAME, 0, winreg.REG_SZ, get_executable_command()
                )
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Benzersiz Kardan Adam Stili Üreteci
# ---------------------------------------------------------------------------
HAT_PALETTES = [
    (QColor(42, 118, 210), QColor(28, 86, 158), QColor(78, 154, 240)),
    (QColor(185, 52, 68), QColor(130, 32, 46), QColor(218, 92, 108)),
    (QColor(212, 156, 38), QColor(156, 110, 20), QColor(240, 190, 76)),
    (QColor(118, 72, 185), QColor(80, 46, 136), QColor(152, 108, 218)),
    (QColor(32, 156, 152), QColor(20, 110, 108), QColor(70, 192, 188)),
]

SCARF_PALETTES = [
    (QColor(46, 145, 78), QColor(32, 108, 56), QColor(118, 205, 140)),
    (QColor(204, 78, 54), QColor(148, 50, 34), QColor(238, 132, 108)),
    (QColor(54, 88, 148), QColor(34, 58, 104), QColor(122, 158, 218)),
    (QColor(168, 112, 148), QColor(118, 74, 104), QColor(216, 166, 198)),
]

RED_SCARF_PALETTE = (QColor(215, 38, 52), QColor(145, 22, 32), QColor(245, 115, 128))


def generate_unique_look(used_sigs: set) -> dict:
    hat_idx = 0
    scarf_idx = 0
    eye_style = "coal"
    button_count = 3
    for _ in range(60):
        hat_idx = random.randrange(len(HAT_PALETTES))
        scarf_idx = random.randrange(len(SCARF_PALETTES))
        eye_style = random.choice(["coal", "happy", "button"])
        button_count = random.choice([2, 3])
        sig = (hat_idx, scarf_idx, eye_style, button_count)
        if sig not in used_sigs:
            used_sigs.add(sig)
            break
    return {
        "hat": HAT_PALETTES[hat_idx],
        "scarf": SCARF_PALETTES[scarf_idx],
        "eye_style": eye_style,
        "button_count": button_count,
        "nose_len": random.uniform(8.8, 13.5),
        "nose_tilt": random.uniform(-2.2, 2.2),
        "arm_spread": random.uniform(0.85, 1.22),
        "hat_tilt": random.uniform(-9.0, 9.0),
        "pom_color": random.choice(
            [
                QColor(248, 250, 255),
                QColor(255, 225, 130),
                QColor(255, 175, 165),
            ]
        ),
    }


# ---------------------------------------------------------------------------
# 0. HolidayCornerProp: Sol kenardan yarısı görünen yılbaşı ağacı + hediyeler
# ---------------------------------------------------------------------------
class HolidayCornerProp:
    def __init__(self, height: float = TREE_HEIGHT):
        self.height = height
        self.lights = [
            (0.46, 0.27, QColor(255, 82, 82), 0.0),
            (0.28, 0.42, QColor(255, 215, 64), 1.2),
            (0.56, 0.46, QColor(88, 214, 255), 2.4),
            (0.18, 0.62, QColor(255, 120, 200), 3.6),
            (0.42, 0.65, QColor(255, 235, 120), 4.8),
            (0.68, 0.68, QColor(255, 95, 95), 5.4),
        ]

    def _scale(self) -> float:
        return max(0.2, self.height / 118.0)

    def bounds(self, ground_y: float) -> QRectF:
        s = self._scale()
        w = 126.0 * s
        return QRectF(-10.0 * s, ground_y - self.height, w, self.height)

    def contains_point(self, px: float, py: float, ground_y: float) -> bool:
        return self.bounds(ground_y).contains(QPointF(px, py))

    def draw(self, painter: QPainter, ground_y: float, time_s: float) -> None:
        s = self._scale()
        tree_cx = 8.0 * s
        base_y = ground_y - 2.0

        painter.save()
        # Gövde
        painter.setPen(QPen(QColor(58, 34, 20), 1.0))
        painter.setBrush(QColor(96, 58, 34))
        painter.drawRect(
            QRectF(tree_cx - 10.0 * s, base_y - 14.0 * s, 20.0 * s, 14.0 * s)
        )

        # Katmanlı çam dalları
        tiers = [
            (base_y - 11.0 * s, base_y - 54.0 * s, 72.0 * s, QColor(24, 96, 54)),
            (base_y - 38.0 * s, base_y - 80.0 * s, 56.0 * s, QColor(30, 114, 64)),
            (base_y - 64.0 * s, base_y - 102.0 * s, 40.0 * s, QColor(38, 132, 74)),
        ]
        painter.setPen(QPen(QColor(16, 66, 38), 1.1))
        for y_bot, y_top, half_w, col in tiers:
            painter.setBrush(col)
            poly = QPolygonF(
                [
                    QPointF(tree_cx - half_w, y_bot),
                    QPointF(tree_cx, y_top),
                    QPointF(tree_cx + half_w, y_bot),
                ]
            )
            painter.drawPolygon(poly)

            painter.setPen(
                QPen(
                    QColor(242, 249, 255, 220),
                    max(1.2, 2.0 * s),
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                )
            )
            painter.drawLine(
                QPointF(tree_cx + half_w * 0.35, y_bot - 4.0 * s),
                QPointF(tree_cx + half_w * 0.90, y_bot - 1.0 * s),
            )
            painter.setPen(QPen(QColor(16, 66, 38), 1.1))

        # Tepe yıldızı (tam TREE_HEIGHT üst sınırda)
        r_out = 8.2 * s
        r_in = 3.5 * s
        star_y = ground_y - self.height + r_out
        pulse = 0.85 + 0.15 * math.sin(time_s * 3.5)
        painter.setPen(QPen(QColor(210, 145, 20), 0.9))
        painter.setBrush(QColor(255, 222, 72))
        star_pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = (r_out if i % 2 == 0 else r_in) * pulse
            star_pts.append(
                QPointF(tree_cx + math.cos(ang) * rad, star_y + math.sin(ang) * rad)
            )
        painter.drawPolygon(QPolygonF(star_pts))

        # Yanıp sönen süs topları
        for fx, fy, col, phase in self.lights:
            alpha = int(145 + 110 * (0.5 + 0.5 * math.sin(time_s * 3.2 + phase)))
            lx = tree_cx + fx * 66.0 * s
            ly = base_y - fy * 104.0 * s
            painter.setPen(QPen(col.darker(140), 0.7))
            c = QColor(col)
            c.setAlpha(alpha)
            painter.setBrush(c)
            painter.drawEllipse(QPointF(lx, ly), max(2.2, 3.3 * s), max(2.2, 3.3 * s))

        # Ağacın altındaki hediye kutuları
        gifts = [
            (
                QRectF(2.0 * s, ground_y - 18.0 * s, 20.0 * s, 16.0 * s),
                QColor(208, 46, 62),
                QColor(255, 215, 85),
            ),
            (
                QRectF(24.0 * s, ground_y - 14.0 * s, 16.0 * s, 12.0 * s),
                QColor(42, 128, 212),
                QColor(245, 248, 255),
            ),
            (
                QRectF(42.0 * s, ground_y - 20.0 * s, 19.0 * s, 18.0 * s),
                QColor(52, 156, 92),
                QColor(235, 76, 92),
            ),
        ]
        for rect, box_col, rib_col in gifts:
            painter.setPen(QPen(box_col.darker(145), 1.0))
            painter.setBrush(box_col)
            painter.drawRoundedRect(rect, 2.0, 2.0)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(rib_col)
            mid_x = rect.center().x()
            mid_y = rect.center().y()
            rw = max(1.8, 3.4 * s)
            painter.drawRect(QRectF(mid_x - rw * 0.5, rect.top(), rw, rect.height()))
            painter.drawRect(QRectF(rect.left(), mid_y - rw * 0.5, rect.width(), rw))

        painter.restore()


# ---------------------------------------------------------------------------
# 1. SnowParticle: Sinüzoidal rüzgar salınımlı kar tanesi
# ---------------------------------------------------------------------------
@dataclass
class SnowParticle:
    x: float
    y: float
    radius: float
    vy: float
    vx: float
    phase: float
    wind_amp: float
    alpha: int

    @classmethod
    def spawn(cls, width: int, height: int, random_y: bool = False) -> "SnowParticle":
        return cls(
            x=random.uniform(0, max(1, width)),
            y=random.uniform(0, height * 0.7) if random_y else random.uniform(-24, -2),
            radius=random.uniform(1.5, 3.2),
            vy=random.uniform(36.0, 74.0),
            vx=random.uniform(-10.0, 10.0),
            phase=random.uniform(0.0, math.tau),
            wind_amp=random.uniform(10.0, 26.0),
            alpha=random.randint(185, 255),
        )

    def step(self, dt: float, time_s: float, width: int) -> None:
        wind = math.sin(time_s * 1.6 + self.phase) * self.wind_amp
        self.x = (self.x + (self.vx + wind) * dt) % max(1, width)
        self.y += self.vy * dt

    def draw(self, painter: QPainter) -> None:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, self.alpha))
        painter.drawEllipse(QPointF(self.x, self.y), self.radius, self.radius)


# ---------------------------------------------------------------------------
# 2. SnowGround: Piksel bazlı 1D Heightmap + Cellular Automata çığ/kayma
# ---------------------------------------------------------------------------
class SnowGround:
    def __init__(self, width: int, height: int, max_height: float = SNOW_MAX_HEIGHT):
        self.width = max(1, width)
        self.height = max(1, height)
        self.max_height = max_height
        self.heights = [0.0] * self.width
        self._flip = False
        self.seed_initial_drift()

    def resize(self, width: int, height: int) -> None:
        width = max(1, width)
        height = max(1, height)
        if width == self.width and height == self.height:
            return
        new_h = [0.0] * width
        copy_n = min(self.width, width)
        new_h[:copy_n] = self.heights[:copy_n]
        self.width = width
        self.height = height
        self.heights = new_h

    def seed_initial_drift(self) -> None:
        base = self.max_height * 0.35
        amp1 = self.max_height * 0.14
        amp2 = self.max_height * 0.07
        for x in range(self.width):
            wave = base + amp1 * math.sin(x * 0.015) + amp2 * math.cos(x * 0.047)
            self.heights[x] = max(1.5, min(self.max_height * 0.75, wave))

    def height_at(self, x: float) -> float:
        idx = max(0, min(self.width - 1, int(x)))
        return self.heights[idx]

    def surface_y_at(self, x: float) -> float:
        return self.height - self.height_at(x)

    def deposit(self, x: float, amount: float, spread: int = 3) -> None:
        cx = int(x)
        if cx < 0 or cx >= self.width:
            return
        for dx in range(-spread, spread + 1):
            nx = cx + dx
            if 0 <= nx < self.width:
                weight = max(0.0, 1.0 - abs(dx) / (spread + 1.0))
                self.heights[nx] = min(
                    self.max_height, self.heights[nx] + amount * weight
                )

    def carve(self, x: float, radius: float, strength: float = 0.45) -> float:
        cx = int(x)
        span = max(2, int(radius * 0.85))
        taken_total = 0.0
        for dx in range(-span, span + 1):
            nx = cx + dx
            if 0 <= nx < self.width:
                norm = 1.0 - (abs(dx) / (span + 1.0)) ** 2
                remove = min(self.heights[nx], strength * norm)
                self.heights[nx] -= remove
                taken_total += remove
        return taken_total

    def step_cellular_automata(self) -> None:
        h = self.heights
        n = self.width
        if n < 2:
            return
        self._flip = not self._flip
        rng = range(0, n - 1, 2) if self._flip else range(1, n - 1, 2)
        for i in rng:
            diff = h[i] - h[i + 1]
            if diff > 2.0:
                transfer = (diff - 2.0) * 0.35
                h[i] -= transfer
                h[i + 1] += transfer
            elif diff < -2.0:
                transfer = (-diff - 2.0) * 0.35
                h[i] += transfer
                h[i + 1] -= transfer

    def build_path(self) -> QPainterPath:
        path = QPainterPath()
        base_y = float(self.height)
        path.moveTo(0.0, base_y)
        step = 2 if self.width > 1200 else 1
        for x in range(0, self.width, step):
            path.lineTo(float(x), base_y - self.heights[x])
        path.lineTo(float(self.width), base_y - self.heights[-1])
        path.lineTo(float(self.width), base_y)
        path.closeSubpath()
        return path

    def draw(self, painter: QPainter) -> None:
        path = self.build_path()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(244, 250, 255, 242))
        painter.drawPath(path)


# ---------------------------------------------------------------------------
# 3. Snowball: Yuvarlanabilen, sürüklenebilen ve zemine oturan kar topu
# ---------------------------------------------------------------------------
class Snowball:
    MIN_RADIUS = 8.0
    MAX_RADIUS = 24.0

    def __init__(self, x: float, y: float, radius: float = MIN_RADIUS):
        self.x = x
        self.y = y
        self.radius = max(self.MIN_RADIUS, min(self.MAX_RADIUS, radius))
        self.vx = 0.0
        self.vy = 0.0
        self.rotation = 0.0
        self.dragging = False
        self.drag_offset_x = 0.0
        self.drag_offset_y = 0.0

    def grow(self, amount: float) -> None:
        self.radius = min(self.MAX_RADIUS, self.radius + amount)

    def contains_point(self, px: float, py: float, pad: float = 6.0) -> bool:
        dx = px - self.x
        dy = py - self.y
        r = self.radius + pad
        return dx * dx + dy * dy <= r * r

    def step(self, dt: float, ground: SnowGround) -> None:
        if self.dragging:
            return
        gravity = 920.0
        self.vy += gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

        if self.x < self.radius:
            self.x = self.radius
            self.vx = abs(self.vx) * 0.4
        elif self.x > ground.width - self.radius:
            self.x = ground.width - self.radius
            self.vx = -abs(self.vx) * 0.4

        surface_y = ground.surface_y_at(self.x)
        target_y = surface_y - self.radius * 0.85
        if self.y >= target_y:
            self.y = target_y
            if self.vy > 120.0:
                self.vy = -self.vy * 0.22
            else:
                self.vy = 0.0
            self.vx *= math.pow(0.08, dt)
            if abs(self.vx) < 1.5:
                self.vx = 0.0

        self.rotation += (self.vx * dt) / max(1.0, self.radius)

    def draw(self, painter: QPainter) -> None:
        painter.save()
        painter.translate(self.x, self.y)
        painter.rotate(math.degrees(self.rotation))

        painter.setPen(QPen(QColor(145, 172, 198), 1.4))
        painter.setBrush(QBrush(QColor(250, 253, 255)))
        painter.drawEllipse(QPointF(0.0, 0.0), self.radius, self.radius)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(195, 214, 232, 160))
        r_dot = max(1.2, self.radius * 0.12)
        for ang in (0.0, math.pi * 0.7, math.pi * 1.4):
            dist = self.radius * 0.48
            painter.drawEllipse(
                QPointF(math.cos(ang) * dist, math.sin(ang) * dist), r_dot, r_dot
            )
        painter.restore()


# ---------------------------------------------------------------------------
# 3b. ThrownSnowball: Kardan adamların birbirine attığı parabolik kartopu
# ---------------------------------------------------------------------------
@dataclass
class ThrownSnowball:
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    source_id: int
    target_id: int
    age: float = 0.0

    def step(self, dt: float) -> None:
        self.age += dt
        self.vy += 520.0 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, painter: QPainter) -> None:
        painter.save()
        painter.setPen(QPen(QColor(140, 168, 196), 1.2))
        painter.setBrush(QColor(252, 254, 255))
        painter.drawEllipse(QPointF(self.x, self.y), self.radius, self.radius)
        painter.restore()


# ---------------------------------------------------------------------------
# 4. Snowman: Benzersiz stil, 2-3 toplu kardan adam, 4. topta yıkılma, kartopu atma
# ---------------------------------------------------------------------------
class Snowman:
    _next_id = 1

    def __init__(
        self, x: float, ground_y: float, base_r: float, top_r: float, look: dict
    ):
        self.id = Snowman._next_id
        Snowman._next_id += 1
        self.x = x
        self.ground_y = ground_y
        self.base_radius = base_r
        self.top_radius = top_r
        self.look = look
        self.tiers = 2
        self.dragging = False
        self.drag_offset_x = 0.0
        self.drag_offset_y = 0.0
        self.look_x = 0.0
        self.look_y = 0.0
        self.wobble = 0.0
        self.hit_reaction = 0.0
        self.throw_cooldown = random.uniform(2.5, 6.0)
        self.collapsed = False

    @property
    def scale(self) -> float:
        return 1.24 if self.tiers >= 3 else 1.0

    @property
    def has_red_scarf(self) -> bool:
        return self.tiers >= 3

    def total_height(self) -> float:
        s = self.scale
        return (self.base_radius * 1.85 + self.top_radius * 2.15) * s

    def bounds(self) -> QRectF:
        h = self.total_height()
        w = max(68.0, self.base_radius * 3.1 * self.scale)
        return QRectF(self.x - w * 0.5, self.ground_y - h - 18.0, w, h + 22.0)

    def contains_point(self, px: float, py: float, pad: float = 6.0) -> bool:
        return self.bounds().adjusted(-pad, -pad, pad, pad).contains(QPointF(px, py))

    def head_center(self) -> QPointF:
        s = self.scale
        br = self.base_radius * s
        tr = self.top_radius * s
        base_cy = self.ground_y - br * 0.88
        head_cy = base_cy - br * 0.82 - tr * 0.82
        return QPointF(self.x, head_cy)

    def add_snowball(self, radius: float) -> str:
        self.tiers += 1
        if self.tiers >= 4:
            self.collapsed = True
            return "collapsed"
        self.base_radius = min(26.0, self.base_radius + radius * 0.15)
        self.top_radius = min(17.0, self.top_radius + radius * 0.12)
        self.wobble = 0.35
        return "upgraded"

    def throw_at(self, target: "Snowman") -> ThrownSnowball:
        start = self.head_center()
        end = target.head_center()
        flight_time = max(0.32, min(0.75, abs(end.x() - start.x()) / 520.0))
        gravity = 520.0
        vx = (end.x() - start.x()) / flight_time
        vy = (
            end.y() - start.y() - 0.5 * gravity * flight_time * flight_time
        ) / flight_time
        self.wobble = max(self.wobble, 0.22)
        self.throw_cooldown = random.uniform(4.5, 9.5)
        return ThrownSnowball(
            x=start.x() + (14.0 if vx >= 0 else -14.0),
            y=start.y(),
            vx=vx,
            vy=vy,
            radius=5.2,
            source_id=self.id,
            target_id=target.id,
        )

    def on_hit(self) -> None:
        self.hit_reaction = 1.0
        self.wobble = max(self.wobble, 0.42)

    def step(self, dt: float, cursor_local: QPointF, ground: SnowGround) -> None:
        if not self.dragging:
            self.ground_y = ground.surface_y_at(self.x)

        head_y = self.head_center().y()
        dx = cursor_local.x() - self.x
        dy = cursor_local.y() - head_y
        tx = max(-1.0, min(1.0, dx / 220.0))
        ty = max(-1.0, min(1.0, dy / 180.0))
        self.look_x += (tx - self.look_x) * min(1.0, dt * 10.0)
        self.look_y += (ty - self.look_y) * min(1.0, dt * 10.0)
        self.wobble *= math.pow(0.05, dt)
        self.hit_reaction = max(0.0, self.hit_reaction - dt * 1.4)
        self.throw_cooldown = max(0.0, self.throw_cooldown - dt)

    def draw_hand_link_to(self, painter: QPainter, other: "Snowman") -> None:
        left_sm, right_sm = (self, other) if self.x <= other.x else (other, self)
        y1 = left_sm.ground_y - left_sm.total_height() * 0.45
        y2 = right_sm.ground_y - right_sm.total_height() * 0.45
        x1 = left_sm.x + left_sm.base_radius * 0.9 * left_sm.scale
        x2 = right_sm.x - right_sm.base_radius * 0.9 * right_sm.scale
        if x2 <= x1:
            return
        mid_x = (x1 + x2) * 0.5
        mid_y = (y1 + y2) * 0.5 + 6.0
        path = QPainterPath()
        path.moveTo(x1, y1)
        path.quadTo(mid_x, mid_y, x2, y2)
        painter.save()
        painter.setPen(
            QPen(
                QColor(92, 62, 38), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap
            )
        )
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
        painter.restore()

    def draw(self, painter: QPainter) -> None:
        s = self.scale
        br = self.base_radius * s
        tr = self.top_radius * s
        base_cy = self.ground_y - br * 0.88
        head_cy = base_cy - br * 0.82 - tr * 0.82

        painter.save()
        painter.translate(self.x, self.ground_y)
        painter.rotate(math.sin(self.wobble * 24.0) * self.wobble * 28.0)
        painter.translate(-self.x, -self.ground_y)

        arm_y = base_cy - br * 0.25
        spread = self.look["arm_spread"]
        twig_pen = QPen(
            QColor(92, 62, 38), 2.6 * s, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap
        )
        painter.setPen(twig_pen)
        painter.drawLine(
            QPointF(self.x - br * 0.85, arm_y),
            QPointF(self.x - br * 1.75 * spread, arm_y - 11.0 * s * spread),
        )
        painter.drawLine(
            QPointF(self.x + br * 0.85, arm_y),
            QPointF(self.x + br * 1.75 * spread, arm_y - 11.0 * s * spread),
        )

        painter.setPen(QPen(QColor(145, 172, 198), 1.4))
        painter.setBrush(QBrush(QColor(250, 253, 255)))
        painter.drawEllipse(QPointF(self.x, base_cy), br, br * 0.92)
        painter.drawEllipse(QPointF(self.x, head_cy), tr, tr)

        sc_main, sc_dark, sc_stripe = (
            RED_SCARF_PALETTE if self.has_red_scarf else self.look["scarf"]
        )
        scarf_y = head_cy + tr * 0.72
        painter.setPen(QPen(sc_dark, 1.1))
        painter.setBrush(sc_main)
        painter.drawRoundedRect(
            QRectF(self.x - tr * 1.05, scarf_y, tr * 2.1, 7.5 * s),
            3.5,
            3.5,
        )
        tail = QPainterPath()
        tail.moveTo(self.x + tr * 0.35, scarf_y + 6.0 * s)
        tail.lineTo(self.x + tr * 0.85, scarf_y + 6.0 * s)
        tail.lineTo(self.x + tr * 1.05, scarf_y + 20.0 * s)
        tail.lineTo(self.x + tr * 0.55, scarf_y + 20.0 * s)
        tail.closeSubpath()
        painter.drawPath(tail)
        painter.setPen(QPen(sc_stripe, 1.2))
        painter.drawLine(
            QPointF(self.x + tr * 0.62, scarf_y + 15.5 * s),
            QPointF(self.x + tr * 0.98, scarf_y + 15.5 * s),
        )

        fx = self.look_x * tr * 0.32
        fy = self.look_y * tr * 0.22
        eye_y = head_cy - tr * 0.16 + fy * 0.6
        lx = self.x - tr * 0.34 + fx
        rx = self.x + tr * 0.34 + fx
        eye_style = self.look["eye_style"]
        eye_r = max(1.9, 2.3 * s)

        if self.hit_reaction > 0.25:
            painter.setPen(QPen(QColor(28, 30, 36), 1.6))
            painter.setBrush(QColor(255, 255, 255))
            painter.drawEllipse(QPointF(lx, eye_y), eye_r * 1.25, eye_r * 1.25)
            painter.drawEllipse(QPointF(rx, eye_y), eye_r * 1.25, eye_r * 1.25)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(28, 30, 36))
            painter.drawEllipse(QPointF(lx, eye_y), eye_r * 0.48, eye_r * 0.48)
            painter.drawEllipse(QPointF(rx, eye_y), eye_r * 0.48, eye_r * 0.48)
        elif eye_style == "happy":
            painter.setPen(
                QPen(
                    QColor(28, 30, 36),
                    1.8,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                )
            )
            painter.drawArc(
                QRectF(lx - 2.6 * s, eye_y - 2.2 * s, 5.2 * s, 4.8 * s), 0, 180 * 16
            )
            painter.drawArc(
                QRectF(rx - 2.6 * s, eye_y - 2.2 * s, 5.2 * s, 4.8 * s), 0, 180 * 16
            )
        elif eye_style == "button":
            painter.setPen(QPen(QColor(28, 30, 36), 1.2))
            painter.setBrush(QColor(55, 60, 68))
            painter.drawEllipse(QPointF(lx, eye_y), eye_r * 1.05, eye_r * 1.05)
            painter.drawEllipse(QPointF(rx, eye_y), eye_r * 1.05, eye_r * 1.05)
        else:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(28, 30, 36))
            painter.drawEllipse(QPointF(lx, eye_y), eye_r, eye_r)
            painter.drawEllipse(QPointF(rx, eye_y), eye_r, eye_r)

        nb_x = self.x + fx * 0.85
        nb_y = head_cy + tr * 0.12 + fy * 0.7
        n_len = (
            self.look["nose_len"] if self.look_x >= -0.1 else -self.look["nose_len"]
        ) * s
        painter.setPen(QPen(QColor(195, 92, 18), 0.9))
        painter.setBrush(QColor(245, 130, 32))
        painter.drawPolygon(
            QPolygonF(
                [
                    QPointF(nb_x, nb_y - 2.2 * s),
                    QPointF(nb_x, nb_y + 2.2 * s),
                    QPointF(
                        nb_x + n_len,
                        nb_y + (self.look["nose_tilt"] + self.look_y * 2.5) * s,
                    ),
                ]
            )
        )

        hat_main, hat_dark, hat_cuff = self.look["hat"]
        painter.save()
        painter.translate(self.x, head_cy - tr * 0.72)
        painter.rotate(self.look["hat_tilt"])
        painter.setPen(QPen(hat_dark, 1.0))
        painter.setBrush(hat_main)
        dome = QPainterPath()
        dome.moveTo(-13.5 * s, 0)
        dome.quadTo(0, -19.0 * s, 13.5 * s, 0)
        dome.closeSubpath()
        painter.drawPath(dome)
        painter.setBrush(hat_cuff)
        painter.drawRoundedRect(
            QRectF(-14.5 * s, -2.5 * s, 29.0 * s, 5.8 * s), 2.8, 2.8
        )
        painter.setBrush(self.look["pom_color"])
        painter.setPen(QPen(QColor(175, 190, 210), 0.8))
        painter.drawEllipse(QPointF(0, -12.2 * s), 3.8 * s, 3.8 * s)
        painter.restore()

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(36, 40, 48))
        offsets = (-0.35, 0.05, 0.45)[: self.look["button_count"]]
        for k in offsets:
            painter.drawEllipse(QPointF(self.x, base_cy + br * k), 2.1 * s, 2.1 * s)

        painter.restore()


# ---------------------------------------------------------------------------
# Ana Şeffaf Overlay Penceresi
# ---------------------------------------------------------------------------
class SnowOverlayWidget(QWidget):
    BAND_HEIGHT = SNOW_FALL_HEIGHT
    STACK_HORIZONTAL_TOLERANCE = 34.0
    HAND_HOLD_DISTANCE = 145.0

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setMouseTracking(True)

        self.snow_enabled = True
        self.auto_throw_enabled = True
        self.tree_enabled = True
        self.time_s = 0.0
        self._click_through = True
        self._style_applied = False
        self.used_looks: set = set()

        self.ground = SnowGround(1920, self.BAND_HEIGHT, max_height=SNOW_MAX_HEIGHT)
        self.tree_prop = HolidayCornerProp(height=TREE_HEIGHT)
        self.particles: list[SnowParticle] = []
        self.snowballs: list[Snowball] = []
        self.snowmen: list[Snowman] = []
        self.thrown_balls: list[ThrownSnowball] = []

        self._rolling_ball: Snowball | None = None
        self._last_roll_x = 0.0
        self._roll_accum = 0.0
        self._dragged_ball: Snowball | None = None
        self._dragged_snowman: Snowman | None = None

        self.reposition_to_taskbar()
        self._init_particles()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._style_applied:
            self._style_applied = True
            set_window_click_through(int(self.winId()), True)

    def reposition_to_taskbar(self) -> None:
        screen = QApplication.primaryScreen()
        if not screen:
            return
        full = screen.geometry()
        avail = screen.availableGeometry()
        y = max(full.top(), avail.bottom() - self.BAND_HEIGHT)
        self.setGeometry(full.left(), y, full.width(), self.BAND_HEIGHT)
        self.ground.resize(full.width(), self.BAND_HEIGHT)

    def _init_particles(self) -> None:
        count = max(45, min(110, self.width() // 18))
        self.particles = [
            SnowParticle.spawn(self.width(), self.height(), random_y=True)
            for _ in range(count)
        ]

    def set_snow_enabled(self, enabled: bool) -> None:
        self.snow_enabled = enabled
        self.setVisible(enabled)

    def clear_entities(self) -> None:
        self.snowballs.clear()
        self.snowmen.clear()
        self.thrown_balls.clear()
        self.used_looks.clear()
        self._rolling_ball = None
        self._dragged_ball = None
        self._dragged_snowman = None
        self.update()

    def trigger_snowball_fight(self) -> None:
        if len(self.snowmen) < 2:
            return
        thrower = random.choice(self.snowmen)
        candidates = [s for s in self.snowmen if s.id != thrower.id]
        target = min(candidates, key=lambda s: abs(s.x - thrower.x))
        self.thrown_balls.append(thrower.throw_at(target))

    def _is_point_interactive(self, local_pos: QPointF) -> bool:
        if not self.snow_enabled:
            return False
        if self.tree_enabled and self.tree_prop.contains_point(
            local_pos.x(), local_pos.y(), float(self.height())
        ):
            return True
        for sm in self.snowmen:
            if sm.contains_point(local_pos.x(), local_pos.y()):
                return True
        for ball in self.snowballs:
            if ball.contains_point(local_pos.x(), local_pos.y()):
                return True
        surf_y = self.ground.surface_y_at(local_pos.x())
        if local_pos.y() >= surf_y - 6.0:
            return True
        return False

    def _sync_click_through(self) -> None:
        active_drag = (
            self._rolling_ball is not None
            or self._dragged_ball is not None
            or self._dragged_snowman is not None
        )
        if active_drag:
            want_through = False
        else:
            local_pos = self.mapFromGlobal(QCursor.pos())
            want_through = not self._is_point_interactive(QPointF(local_pos))

        if want_through != self._click_through:
            self._click_through = want_through
            set_window_click_through(int(self.winId()), want_through)

    def mousePressEvent(self, event):
        if not self.snow_enabled:
            event.ignore()
            return
        pos = event.position()
        px, py = pos.x(), pos.y()

        if event.button() == Qt.MouseButton.RightButton:
            for sm in reversed(self.snowmen):
                if sm.contains_point(px, py) and len(self.snowmen) >= 2:
                    others = [o for o in self.snowmen if o.id != sm.id]
                    target = min(others, key=lambda o: abs(o.x - sm.x))
                    self.thrown_balls.append(sm.throw_at(target))
                    event.accept()
                    return
            event.ignore()
            return

        if event.button() != Qt.MouseButton.LeftButton:
            event.ignore()
            return

        if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            for sm in reversed(self.snowmen):
                if sm.contains_point(px, py) and len(self.snowmen) >= 2:
                    others = [o for o in self.snowmen if o.id != sm.id]
                    target = min(others, key=lambda o: abs(o.x - sm.x))
                    self.thrown_balls.append(sm.throw_at(target))
                    event.accept()
                    return

        for sm in reversed(self.snowmen):
            if sm.contains_point(px, py):
                sm.dragging = True
                sm.drag_offset_x = px - sm.x
                sm.drag_offset_y = py - sm.ground_y
                self._dragged_snowman = sm
                event.accept()
                return

        for ball in reversed(self.snowballs):
            if ball.contains_point(px, py):
                ball.dragging = True
                ball.vx = 0.0
                ball.vy = 0.0
                ball.drag_offset_x = px - ball.x
                ball.drag_offset_y = py - ball.y
                self._dragged_ball = ball
                event.accept()
                return

        if py >= self.ground.surface_y_at(px) - 8.0:
            ball = Snowball(px, py - Snowball.MIN_RADIUS, Snowball.MIN_RADIUS)
            ball.dragging = True
            self.snowballs.append(ball)
            self._rolling_ball = ball
            self._last_roll_x = px
            self._roll_accum = 0.0
            event.accept()
            return

        event.ignore()

    def mouseMoveEvent(self, event):
        pos = event.position()
        px, py = pos.x(), pos.y()

        if self._dragged_snowman is not None:
            sm = self._dragged_snowman
            sm.x = max(24.0, min(self.width() - 24.0, px - sm.drag_offset_x))
            sm.ground_y = max(
                sm.total_height() + 8.0,
                min(float(self.height()), py - sm.drag_offset_y),
            )
            event.accept()
            return

        if self._dragged_ball is not None:
            ball = self._dragged_ball
            ball.x = max(
                ball.radius, min(self.width() - ball.radius, px - ball.drag_offset_x)
            )
            ball.y = max(
                ball.radius, min(self.height() - ball.radius, py - ball.drag_offset_y)
            )
            event.accept()
            return

        if self._rolling_ball is not None:
            ball = self._rolling_ball
            dx = px - self._last_roll_x
            self._last_roll_x = px
            ball.x = max(ball.radius, min(self.width() - ball.radius, px))
            ball.y = self.ground.surface_y_at(ball.x) - ball.radius * 0.85
            ball.vx = dx * 24.0

            if abs(dx) > 0.4:
                carved = self.ground.carve(
                    px, ball.radius, strength=min(1.8, abs(dx) * 0.16)
                )
                self._roll_accum += carved
                if self._roll_accum >= 1.6:
                    ball.grow(min(1.6, self._roll_accum * 0.28))
                    self._roll_accum = 0.0
            event.accept()
            return

        event.ignore()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            event.ignore()
            return

        if self._rolling_ball is not None:
            ball = self._rolling_ball
            ball.dragging = False
            self._rolling_ball = None
            self._resolve_ball_drop(ball)
            event.accept()
            return

        if self._dragged_ball is not None:
            ball = self._dragged_ball
            ball.dragging = False
            self._dragged_ball = None
            self._resolve_ball_drop(ball)
            event.accept()
            return

        if self._dragged_snowman is not None:
            sm = self._dragged_snowman
            sm.dragging = False
            sm.ground_y = self.ground.surface_y_at(sm.x)
            self._dragged_snowman = None
            event.accept()
            return

        event.ignore()

    def _collapse_snowman_to_ground(self, sm: Snowman) -> None:
        if sm in self.snowmen:
            self.snowmen.remove(sm)
        deposit_amount = min(
            SNOW_MAX_HEIGHT * 0.55, sm.base_radius * 0.4 + sm.top_radius * 0.2
        )
        self.ground.deposit(sm.x, deposit_amount, spread=18)

    def _resolve_ball_drop(self, ball: Snowball) -> None:
        for sm in list(self.snowmen):
            if abs(ball.x - sm.x) <= self.STACK_HORIZONTAL_TOLERANCE:
                if ball in self.snowballs:
                    self.snowballs.remove(ball)
                status = sm.add_snowball(ball.radius)
                if status == "collapsed":
                    self._collapse_snowman_to_ground(sm)
                return

        for other in list(self.snowballs):
            if other is ball:
                continue
            if abs(ball.x - other.x) <= self.STACK_HORIZONTAL_TOLERANCE:
                self.snowballs.remove(ball)
                self.snowballs.remove(other)
                base_r = max(ball.radius, other.radius)
                top_r = min(ball.radius, other.radius)
                merge_x = (ball.x + other.x) * 0.5
                ground_y = self.ground.surface_y_at(merge_x)
                look = generate_unique_look(self.used_looks)
                self.snowmen.append(Snowman(merge_x, ground_y, base_r, top_r, look))
                return

    def step(self, dt: float) -> None:
        self._sync_click_through()
        if not self.snow_enabled:
            return

        self.time_s += dt
        w, h = self.width(), self.height()

        for p in self.particles:
            p.step(dt, self.time_s, w)
            if p.y >= self.ground.surface_y_at(p.x):
                self.ground.deposit(p.x, p.radius * 0.12, spread=2)
                fresh = SnowParticle.spawn(w, h, random_y=False)
                p.x, p.y, p.vy, p.vx, p.radius, p.phase, p.wind_amp, p.alpha = (
                    fresh.x,
                    fresh.y,
                    fresh.vy,
                    fresh.vx,
                    fresh.radius,
                    fresh.phase,
                    fresh.wind_amp,
                    fresh.alpha,
                )

        self.ground.step_cellular_automata()

        for ball in self.snowballs:
            ball.step(dt, self.ground)

        cursor_local = QPointF(self.mapFromGlobal(QCursor.pos()))
        for sm in self.snowmen:
            sm.step(dt, cursor_local, self.ground)
            if (
                self.auto_throw_enabled
                and len(self.snowmen) >= 2
                and sm.throw_cooldown <= 0.0
                and not sm.dragging
            ):
                others = [o for o in self.snowmen if o.id != sm.id]
                target = min(others, key=lambda o: abs(o.x - sm.x))
                if abs(target.x - sm.x) <= 520.0:
                    self.thrown_balls.append(sm.throw_at(target))
                else:
                    sm.throw_cooldown = random.uniform(3.0, 6.0)

        remaining_throws: list[ThrownSnowball] = []
        by_id = {s.id: s for s in self.snowmen}
        for tb in self.thrown_balls:
            tb.step(dt)
            target = by_id.get(tb.target_id)
            hit = False
            if target is not None and target.contains_point(tb.x, tb.y, pad=4.0):
                target.on_hit()
                self.ground.deposit(tb.x, min(2.0, SNOW_MAX_HEIGHT * 0.1), spread=6)
                hit = True
            elif tb.y >= self.ground.surface_y_at(tb.x) or tb.age > 2.4:
                self.ground.deposit(tb.x, min(1.2, SNOW_MAX_HEIGHT * 0.06), spread=4)
                hit = True
            if not hit:
                remaining_throws.append(tb)
        self.thrown_balls = remaining_throws

        self.update()

    def paintEvent(self, event):
        if not self.snow_enabled:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        if self.tree_enabled:
            self.tree_prop.draw(painter, float(self.height()), self.time_s)

        self.ground.draw(painter)

        for p in self.particles:
            p.draw(painter)

        ordered = sorted(self.snowmen, key=lambda s: s.x)
        for i in range(len(ordered) - 1):
            a, b = ordered[i], ordered[i + 1]
            if abs(b.x - a.x) <= self.HAND_HOLD_DISTANCE:
                a.draw_hand_link_to(painter, b)

        for sm in self.snowmen:
            sm.draw(painter)

        for ball in self.snowballs:
            ball.draw(painter)

        for tb in self.thrown_balls:
            tb.draw(painter)


# ---------------------------------------------------------------------------
# Sistem Tepsisi & Kontrolcü
# ---------------------------------------------------------------------------
def create_tray_icon() -> QIcon:
    pix = QPixmap(32, 32)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setPen(QPen(QColor(150, 170, 190), 1))
    p.setBrush(QColor(250, 252, 255))
    p.drawEllipse(QPointF(16, 22), 9, 8)
    p.drawEllipse(QPointF(16, 12), 6, 6)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(215, 38, 52))
    p.drawRoundedRect(QRectF(10, 16, 12, 3), 1.5, 1.5)
    p.end()
    return QIcon(pix)


class AppController:
    def __init__(self, app: QApplication):
        self.app = app
        self.overlay = SnowOverlayWidget()
        self.overlay.show()

        self.fs_hidden = False

        self.tray = QSystemTrayIcon(create_tray_icon(), self.app)
        self.tray.setToolTip("Görev Çubuğunda Kardan Adam")

        self.menu = QMenu()
        self.action_snow = QAction("Karı Göster", self.menu, checkable=True)
        self.action_snow.setChecked(True)
        self.action_snow.toggled.connect(self.toggle_snow)
        self.menu.addAction(self.action_snow)

        self.action_tree = QAction(
            "Sol Köşede Yılbaşı Ağacı ve Hediyeler", self.menu, checkable=True
        )
        self.action_tree.setChecked(True)
        self.action_tree.toggled.connect(self.toggle_tree)
        self.menu.addAction(self.action_tree)

        self.action_fight = QAction(
            "Otomatik Kartopu Savaşı", self.menu, checkable=True
        )
        self.action_fight.setChecked(True)
        self.action_fight.toggled.connect(self.toggle_auto_throw)
        self.menu.addAction(self.action_fight)

        action_throw_now = QAction("Şimdi Kartopu Attır", self.menu)
        action_throw_now.triggered.connect(self.overlay.trigger_snowball_fight)
        self.menu.addAction(action_throw_now)

        action_clear = QAction("Kardan Adam ve Topları Temizle", self.menu)
        action_clear.triggered.connect(self.overlay.clear_entities)
        self.menu.addAction(action_clear)

        self.action_autostart = QAction(
            "Windows Açılışında Başlat", self.menu, checkable=True
        )
        self.action_autostart.setChecked(is_autostart_enabled())
        self.action_autostart.toggled.connect(set_autostart)
        self.menu.addAction(self.action_autostart)

        self.menu.addSeparator()
        action_exit = QAction("Çıkış", self.menu)
        action_exit.triggered.connect(self.quit)
        self.menu.addAction(action_exit)

        self.tray.setContextMenu(self.menu)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()

        screen = self.app.primaryScreen()
        if screen:
            screen.availableGeometryChanged.connect(self.overlay.reposition_to_taskbar)
            screen.geometryChanged.connect(self.overlay.reposition_to_taskbar)

        self.frame_timer = QTimer()
        self.frame_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.frame_timer.setInterval(16)
        self.frame_timer.timeout.connect(self.on_frame)
        self.frame_timer.start()

        self.fs_timer = QTimer()
        self.fs_timer.setInterval(1000)
        self.fs_timer.timeout.connect(self.check_fullscreen)
        self.fs_timer.start()

    def toggle_snow(self, checked: bool) -> None:
        self.overlay.set_snow_enabled(checked and not self.fs_hidden)

    def toggle_tree(self, checked: bool) -> None:
        self.overlay.tree_enabled = checked
        self.overlay.update()

    def toggle_auto_throw(self, checked: bool) -> None:
        self.overlay.auto_throw_enabled = checked

    def check_fullscreen(self) -> None:
        fullscreen = is_fullscreen_app_active()
        if fullscreen and not self.fs_hidden:
            self.fs_hidden = True
            self.overlay.hide()
        elif not fullscreen and self.fs_hidden:
            self.fs_hidden = False
            if self.action_snow.isChecked():
                self.overlay.show()

    def on_frame(self) -> None:
        if self.fs_hidden:
            return
        self.overlay.step(1.0 / 60.0)

    def quit(self) -> None:
        self.frame_timer.stop()
        self.fs_timer.stop()
        self.tray.hide()
        self.overlay.close()
        self.app.quit()


def excepthook(exc_type, exc_value, exc_tb):
    log_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "snowman_error.log"
    )
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(
            "".join(traceback.format_exception(exc_type, exc_value, exc_tb)) + "\n"
        )
    sys.__excepthook__(exc_type, exc_value, exc_tb)


def main():
    sys.excepthook = excepthook
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    _controller = AppController(app)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()