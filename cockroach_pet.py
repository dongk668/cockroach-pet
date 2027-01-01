# -*- coding: utf-8 -*-
"""
桌面宠物蟑螂应用程序（增强版）
核心功能：
- 透明无边框窗口，仅显示 Q 版卡通蟑螂
- 自主随机爬行，自然流畅的路径
- 左键点击：加速逃跑 3-5 秒
- 边界检测：自动反弹
- 右键菜单：退出程序

增强功能：
- 系统托盘菜单：多种模式切换、皮肤、大小、自动启动
- 休息模式：蟑螂蜷缩睡觉，有呼吸动画
- 鼠标跟随模式：蟑螂追逐鼠标光标
- 拖拽移动：拖动蟑螂到任意位置
- 对话气泡：随机冒出可爱的对话
- 皮肤切换：棕色、蓝色、绿色、粉色等多种颜色
- 体型缩放：可调节大小
- 自动启动：开机自启（Windows）
- 心情状态：根据互动改变心情
"""

import sys
import math
import random
import time
import os

from PyQt5.QtWidgets import (
    QApplication, QWidget, QMenu, QAction, QSystemTrayIcon, QLabel
)
from PyQt5.QtCore import Qt, QTimer, QPointF, QRectF, QPropertyAnimation
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QBrush, QPainterPath, QTransform, QIcon, QPixmap, QCursor
)


class SpeechBubble(QWidget):
    """对话气泡组件"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.text = ""
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.hide)
        self.hide()

    def show_text(self, text, x, y):
        self.text = text
        self._x = x
        self._y = y
        fm = self.fontMetrics()
        text_width = fm.horizontalAdvance(text) + 20
        text_height = 36
        self.resize(text_width, text_height)
        self._update_pos()
        self.show()
        self.timer.start(3000)

    def update_target(self, x, y):
        """蟑螂移动时更新气泡跟随位置"""
        self._x = x
        self._y = y
        if self.isVisible():
            self._update_pos()

    def _update_pos(self):
        self.move(int(self._x - self.width() / 2), int(self._y - self.height() - 30))

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        w, h = self.width(), self.height()

        # 气泡背景
        path = QPainterPath()
        path.addRoundedRect(4, 4, w - 8, h - 14, 10, 10)
        # 气泡尾巴
        tail_x = w / 2
        tail_y = h - 10
        path.moveTo(tail_x - 8, h - 14)
        path.lineTo(tail_x, tail_y)
        path.lineTo(tail_x + 8, h - 14)

        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.setPen(QPen(QColor(200, 200, 200), 1))
        painter.drawPath(path)

        # 文字
        painter.setPen(QPen(QColor(50, 50, 50)))
        painter.drawText(QRectF(4, 4, w - 8, h - 14), Qt.AlignCenter, self.text)


class CockroachPet(QWidget):
    """桌面宠物蟑螂主窗口"""

    PET_SIZE = 96
    BODY_RX = 20
    BODY_RY = 13

    BASE_SPEED = 1.6
    BOOST_SPEED = 7.0
    BOOST_DURATION_MIN = 3.0
    BOOST_DURATION_MAX = 5.0

    TIMER_INTERVAL_MS = 25

    # 皮肤配色方案
    SKINS = {
        "brown": {
            "name": "棕色",
            "body": QColor(139, 90, 60),
            "body_light": QColor(165, 110, 75),
            "body_highlight": QColor(180, 130, 90, 120),
            "leg": QColor(90, 55, 35),
            "wing_line": QColor(95, 60, 38, 200),
        },
        "blue": {
            "name": "蓝色",
            "body": QColor(65, 105, 225),
            "body_light": QColor(100, 140, 255),
            "body_highlight": QColor(130, 165, 255, 120),
            "leg": QColor(40, 60, 140),
            "wing_line": QColor(35, 50, 120, 200),
        },
        "green": {
            "name": "绿色",
            "body": QColor(34, 139, 34),
            "body_light": QColor(50, 170, 50),
            "body_highlight": QColor(70, 190, 70, 120),
            "leg": QColor(25, 90, 25),
            "wing_line": QColor(20, 70, 20, 200),
        },
        "pink": {
            "name": "粉色",
            "body": QColor(255, 105, 180),
            "body_light": QColor(255, 140, 200),
            "body_highlight": QColor(255, 170, 220, 120),
            "leg": QColor(200, 50, 120),
            "wing_line": QColor(150, 30, 90, 200),
        },
        "gold": {
            "name": "金色",
            "body": QColor(218, 165, 32),
            "body_light": QColor(230, 185, 60),
            "body_highlight": QColor(240, 200, 100, 120),
            "leg": QColor(150, 115, 20),
            "wing_line": QColor(120, 90, 15, 200),
        },
    }

    # 随机对话（按心情分组）
    CHATS_HAPPY = [
        "好开心!", "我最喜欢你了!", "耶~", "好有趣!",
        "爬呀爬~", "今天超棒的!", "摸摸头~", "蟑螂也要抱抱",
        "主人你好", "你好呀~", "我好可爱!",
    ]
    CHATS_NORMAL = [
        "今天天气真好", "爬呀爬~", "休息一下",
        "等等我!", "主人你好", "你好呀~",
    ]
    CHATS_SAD = [
        "我饿了...", "陪我玩嘛~", "不要追我!",
        "困了...", "好无聊...", "你在吗?",
    ]

    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFocusPolicy(Qt.StrongFocus)

        screen = QApplication.primaryScreen().geometry()
        self.screen_w = screen.width()
        self.screen_h = screen.height()

        self.x = self.screen_w / 2.0
        self.y = self.screen_h / 2.0

        self.angle = random.uniform(0, 2 * math.pi)
        self.target_angle = self.angle
        self.speed = self.BASE_SPEED
        self.boost_until = 0.0

        self.frame = 0
        self.direction_change_timer = 0
        self.next_direction_change = random.randint(30, 90)

        # ===== 增强功能状态 =====
        self.mode = "normal"  # normal, rest, follow
        self.current_skin = "brown"
        self.size_scale = 1.0
        self.mood = 50  # 0-100
        self.mood_timer = 0

        self.is_dragging = False
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.drag_has_moved = False  # 区分点击和拖拽
        self.is_moving = True  # 是否在移动（控制动画）



        self.resize(self.PET_SIZE, self.PET_SIZE)
        self._move_window()

        # ===== 定时器 =====
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(self.TIMER_INTERVAL_MS)

        self.chat_timer = QTimer(self)
        self.chat_timer.timeout.connect(self._random_chat)
        self.chat_timer.start(random.randint(5000, 15000))

        # ===== 对话气泡 =====
        self.speech_bubble = SpeechBubble()

        # ===== 系统托盘 =====
        self._init_tray_icon()

        self.setMouseTracking(True)

    def _init_tray_icon(self):
        """初始化系统托盘图标"""
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(self._create_tray_icon())
        self.tray_icon.setToolTip("桌面宠物蟑螂")

        tray_menu = QMenu()

        # 模式切换
        mode_submenu = QMenu("模式", tray_menu)
        self.mode_actions = {}
        for mode_name, label in [("normal", "自由爬行"), ("follow", "跟随鼠标"), ("rest", "休息睡觉")]:
            action = QAction(label, mode_submenu, checkable=True)
            action.setChecked(mode_name == self.mode)
            action.triggered.connect(lambda checked, m=mode_name: self._set_mode(m))
            self.mode_actions[mode_name] = action
            mode_submenu.addAction(action)
        tray_menu.addMenu(mode_submenu)

        # 皮肤切换
        skin_submenu = QMenu("皮肤颜色", tray_menu)
        for skin_key, skin_info in self.SKINS.items():
            action = QAction(skin_info["name"], skin_submenu, checkable=True)
            action.setChecked(skin_key == self.current_skin)
            action.triggered.connect(lambda checked, s=skin_key: self._set_skin(s))
            skin_submenu.addAction(action)
        tray_menu.addMenu(skin_submenu)

        # 大小调节
        size_submenu = QMenu("体型大小", tray_menu)
        sizes = [("small", "小", 0.7), ("normal", "中", 1.0), ("large", "大", 1.3), ("huge", "巨大", 1.6)]
        for key, label, scale in sizes:
            action = QAction(label, size_submenu, checkable=True)
            action.setChecked(scale == self.size_scale)
            action.triggered.connect(lambda checked, s=scale: self._set_size(s))
            size_submenu.addAction(action)
        tray_menu.addMenu(size_submenu)

        # 心情显示
        mood_action = QAction(f"心情: {'开心' if self.mood > 70 else '一般' if self.mood > 40 else '低落'}", tray_menu)
        mood_action.setEnabled(False)
        tray_menu.addAction(mood_action)
        self.mood_action = mood_action

        tray_menu.addSeparator()

        # 自动启动
        self.autostart_action = QAction("开机自动启动", tray_menu, checkable=True)
        self.autostart_action.setChecked(self._is_autostart_enabled())
        self.autostart_action.triggered.connect(self._toggle_autostart)
        tray_menu.addAction(self.autostart_action)

        tray_menu.addSeparator()

        # 退出
        exit_action = QAction("退出", tray_menu)
        exit_action.triggered.connect(QApplication.quit)
        tray_menu.addAction(exit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()

    def _create_tray_icon(self):
        """创建托盘图标（Windows 下手动绘制，fromTheme 无效）"""
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing, True)

        # 绘制一个简化的蟑螂图标
        skin = self.SKINS.get(self.current_skin, self.SKINS["brown"])
        # 身体
        painter.setBrush(QBrush(skin["body"]))
        painter.setPen(QPen(skin["leg"], 1))
        painter.drawEllipse(QPointF(16, 16), 8, 5)
        # 头
        painter.setBrush(QBrush(skin["body_light"]))
        painter.drawEllipse(QPointF(20, 16), 3, 3)
        # 眼睛
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(22, 15), 1.2, 1.2)
        painter.drawEllipse(QPointF(22, 17), 1.2, 1.2)
        # 触角
        painter.setPen(QPen(skin["leg"], 1, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(23, 14), QPointF(26, 10))
        painter.drawLine(QPointF(23, 18), QPointF(26, 22))

        painter.end()
        return QIcon(pixmap)

    def _set_mode(self, mode):
        """切换模式"""
        self.mode = mode
        for m, action in self.mode_actions.items():
            action.setChecked(m == mode)
        if mode == "rest":
            self.speed = 0
            self.show_chat("困了...zzZ")
        elif mode == "follow":
            self.speed = self.BASE_SPEED * 1.5
            self.mood = min(100, self.mood + 3)
            self._update_mood_display()
            self.show_chat("我跟着你~")
        else:
            self.speed = self.BASE_SPEED
            self.show_chat("自由啦~")

    def _set_skin(self, skin):
        """切换皮肤"""
        self.current_skin = skin
        # 刷新托盘图标颜色
        self.tray_icon.setIcon(self._create_tray_icon())
        self.show_chat(f"{self.SKINS[skin]['name']}蟑螂!")

    def _set_size(self, scale):
        """调节大小"""
        self.size_scale = scale
        self.resize(int(self.PET_SIZE * scale), int(self.PET_SIZE * scale))
        self.show_chat(f"变{'大' if scale > 1 else '小'}啦!")

    def _is_autostart_enabled(self):
        """检查是否已设置开机自启"""
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                  r"Software\Microsoft\Windows\CurrentVersion\Run",
                                  0, winreg.KEY_READ)
            value, _ = winreg.QueryValueEx(key, "CockroachPet")
            winreg.CloseKey(key)
            return value is not None
        except Exception:
            return False

    def _toggle_autostart(self, checked):
        """切换开机自启"""
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                  r"Software\Microsoft\Windows\CurrentVersion\Run",
                                  0, winreg.KEY_SET_VALUE)
            exe_path = sys.executable
            if not exe_path.endswith(".exe"):
                exe_path = os.path.join(os.path.dirname(sys.executable), "CockroachPet.exe")
            if checked:
                winreg.SetValueEx(key, "CockroachPet", 0, winreg.REG_SZ, exe_path)
                self.show_chat("开机就来陪你!")
            else:
                winreg.DeleteValue(key, "CockroachPet")
                self.show_chat("下次见~")
            winreg.CloseKey(key)
        except Exception as e:
            self.show_chat("设置失败...")

    def show_chat(self, text):
        """显示对话气泡"""
        self.speech_bubble.show_text(text, self.x, self.y)

    def _random_chat(self):
        """随机触发对话（根据心情选择不同台词）"""
        if self.mode == "normal" and random.random() > 0.4:
            if self.mood >= 70:
                self.show_chat(random.choice(self.CHATS_HAPPY))
            elif self.mood >= 40:
                self.show_chat(random.choice(self.CHATS_NORMAL))
            else:
                self.show_chat(random.choice(self.CHATS_SAD))
        # 重置定时器间隔
        self.chat_timer.start(random.randint(10000, 25000))

    def _move_window(self):
        self.move(
            int(self.x - self.PET_SIZE * self.size_scale / 2),
            int(self.y - self.PET_SIZE * self.size_scale / 2),
        )

    def _tick(self):
        now = time.time()

        # 加速状态处理：到期后恢复到对应模式的正常速度
        if now > self.boost_until and self.speed > self.BASE_SPEED:
            if self.mode == "follow":
                self.speed = self.BASE_SPEED * 1.5
            else:
                self.speed = self.BASE_SPEED

        # 心情自然衰减（很慢，约 20 秒降 1 点）
        self.mood_timer += 1
        if self.mood_timer > 800:
            self.mood = max(0, self.mood - 1)
            self.mood_timer = 0
            self._update_mood_display()

        if self.mode == "rest":
            self._tick_rest()
        elif self.mode == "follow":
            self._tick_follow()
        else:
            self._tick_normal()

        self._move_window()
        # 同步更新气泡位置
        self.speech_bubble.update_target(self.x, self.y)
        self.frame += 1
        self.update()

    def _tick_rest(self):
        """休息模式：蜷缩睡觉"""
        pass

    def _tick_follow(self):
        """跟随模式：追逐鼠标（使用全局光标位置）"""
        cursor = QCursor.pos()
        mx, my = cursor.x(), cursor.y()
        dx = mx - self.x
        dy = my - self.y
        dist = math.sqrt(dx * dx + dy * dy)
        # 距离小于 5 像素时停止，避免在鼠标附近原地抖动
        if dist > 5:
            self.is_moving = True
            self.target_angle = math.atan2(dy, dx)
            diff = self._angle_diff(self.target_angle, self.angle)
            self.angle += diff * 0.15
            self.x += math.cos(self.angle) * self.speed
            self.y += math.sin(self.angle) * self.speed
        else:
            self.is_moving = False
            # 靠近主人身边，心情缓慢回升
            if self.frame % 60 == 0 and self.mood < 100:
                self.mood = min(100, self.mood + 1)
                self._update_mood_display()

    def _tick_normal(self):
        """正常模式：随机爬行"""
        self.direction_change_timer += 1
        if self.direction_change_timer >= self.next_direction_change:
            turn = random.uniform(-math.pi / 2, math.pi / 2)
            if self.speed > self.BASE_SPEED:
                turn *= 0.4
            self.target_angle = self.angle + turn
            self.direction_change_timer = 0
            self.next_direction_change = random.randint(30, 90)

        diff = self._angle_diff(self.target_angle, self.angle)
        turn_rate = 0.12 if self.speed <= self.BASE_SPEED else 0.2
        self.angle += diff * turn_rate

        self.x += math.cos(self.angle) * self.speed
        self.y += math.sin(self.angle) * self.speed

        # 边界检测
        margin = self.BODY_RX * self.size_scale + 4
        bounced = False
        if self.x < margin:
            self.x = margin
            self.target_angle = self._reflect_angle(self.angle, vertical=True)
            bounced = True
        elif self.x > self.screen_w - margin:
            self.x = self.screen_w - margin
            self.target_angle = self._reflect_angle(self.angle, vertical=True)
            bounced = True

        if self.y < margin:
            self.y = margin
            self.target_angle = self._reflect_angle(self.angle, vertical=False)
            bounced = True
        elif self.y > self.screen_h - margin:
            self.y = self.screen_h - margin
            self.target_angle = self._reflect_angle(self.angle, vertical=False)
            bounced = True

        if bounced:
            self.angle += self._angle_diff(self.target_angle, self.angle) * 0.5
            self.direction_change_timer = 0
            self.next_direction_change = random.randint(20, 50)

    def _update_mood_display(self):
        """更新心情显示"""
        mood_text = "开心" if self.mood > 70 else "一般" if self.mood > 40 else "低落"
        self.mood_action.setText(f"心情: {mood_text} ({self.mood})")

    @staticmethod
    def _angle_diff(target, current):
        d = (target - current + math.pi) % (2 * math.pi) - math.pi
        return d

    @staticmethod
    def _reflect_angle(angle, vertical):
        if vertical:
            new_angle = math.pi - angle
        else:
            new_angle = -angle
        new_angle += random.uniform(-0.25, 0.25)
        return new_angle

    def _hit_cockroach(self, pos):
        cx = self.PET_SIZE * self.size_scale / 2
        cy = self.PET_SIZE * self.size_scale / 2
        dx = pos.x() - cx
        dy = pos.y() - cy
        cos_a = math.cos(-self.angle)
        sin_a = math.sin(-self.angle)
        lx = dx * cos_a - dy * sin_a
        ly = dx * sin_a + dy * cos_a
        rx = self.BODY_RX + 8
        ry = self.BODY_RY + 8
        return (lx * lx) / (rx * rx) + (ly * ly) / (ry * ry) <= 1.0

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self._show_context_menu(event.pos())
            return

        if event.button() == Qt.LeftButton:
            if self._hit_cockroach(event.pos()):
                # 只记录拖拽起点，不立即触发加速
                self.is_dragging = True
                self.drag_has_moved = False
                self.drag_start_x = event.globalX()
                self.drag_start_y = event.globalY()
                self.window_start_x = self.x
                self.window_start_y = self.y

    def mouseMoveEvent(self, event):
        if self.is_dragging:
            dx = event.globalX() - self.drag_start_x
            dy = event.globalY() - self.drag_start_y
            # 移动超过 5 像素才视为拖拽
            if not self.drag_has_moved and (abs(dx) > 5 or abs(dy) > 5):
                self.drag_has_moved = True
            if self.drag_has_moved:
                self.x = self.window_start_x + dx
                self.y = self.window_start_y + dy
                # 限制在屏幕内
                margin = self.BODY_RX * self.size_scale
                self.x = max(margin, min(self.screen_w - margin, self.x))
                self.y = max(margin, min(self.screen_h - margin, self.y))
                self._move_window()

    def mouseReleaseEvent(self, event):
        if self.is_dragging:
            self.is_dragging = False
            if self.drag_has_moved:
                # 拖拽结束：轻微加心情
                self.mood = min(100, self.mood + 3)
                self._update_mood_display()
            else:
                # 没有移动，视为点击：触发加速逃跑
                if self.mode == "rest":
                    self._set_mode("normal")
                    self.mood = min(100, self.mood + 15)
                    self._update_mood_display()
                else:
                    self.speed = self.BOOST_SPEED
                    self.boost_until = time.time() + random.uniform(
                        self.BOOST_DURATION_MIN, self.BOOST_DURATION_MAX
                    )
                    self.target_angle = self.angle + random.uniform(-0.6, 0.6)
                    self.mood = min(100, self.mood + 8)
                    self._update_mood_display()

    def _show_context_menu(self, pos):
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background: #fff; border: 1px solid #ccc; padding: 4px; }"
            "QMenu::item { padding: 4px 20px; }"
            "QMenu::item:selected { background: #d9534f; color: white; }"
        )

        # 模式切换
        mode_menu = menu.addMenu("模式")
        for mode_name, label in [("normal", "自由爬行"), ("follow", "跟随鼠标"), ("rest", "休息睡觉")]:
            action = mode_menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(mode_name == self.mode)
            action.triggered.connect(lambda checked, m=mode_name: self._set_mode(m))

        menu.addSeparator()

        # 皮肤切换
        skin_menu = menu.addMenu("皮肤颜色")
        for skin_key, skin_info in self.SKINS.items():
            action = skin_menu.addAction(skin_info["name"])
            action.setCheckable(True)
            action.setChecked(skin_key == self.current_skin)
            action.triggered.connect(lambda checked, s=skin_key: self._set_skin(s))

        menu.addSeparator()

        exit_action = menu.addAction("退出蟑螂")
        exit_action.triggered.connect(QApplication.quit)

        menu.exec_(self.mapToGlobal(pos))

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        cx = self.PET_SIZE * self.size_scale / 2
        cy = self.PET_SIZE * self.size_scale / 2

        painter.translate(cx, cy)
        painter.scale(self.size_scale, self.size_scale)

        if self.mode != "rest":
            painter.rotate(math.degrees(self.angle))

        is_boost = self.speed > self.BASE_SPEED
        is_rest = self.mode == "rest"

        if is_rest:
            # 休息模式：蜷缩
            self._draw_cockroach_rest(painter)
        else:
            if self.is_moving:
                # 移动中：身体起伏 + 加速抖动
                bob = math.sin(self.frame * 0.35) * 1.2
                painter.translate(0, bob)
                if is_boost:
                    jitter_x = random.uniform(-0.6, 0.6)
                    jitter_y = random.uniform(-0.6, 0.6)
                    painter.translate(jitter_x, jitter_y)

            self._draw_cockroach(painter, is_boost, self.is_moving)

    def _draw_cockroach_rest(self, painter):
        """绘制休息中的蟑螂（蜷缩睡觉）"""
        skin = self.SKINS[self.current_skin]

        breath = math.sin(self.frame * 0.15) * 0.8
        painter.translate(0, breath)

        # 蜷缩的身体
        painter.setBrush(QBrush(skin["body"]))
        painter.setPen(QPen(QColor(80, 50, 30), 1))
        painter.drawEllipse(QPointF(0, 0), 18, 10)

        # 闭着的眼睛
        painter.setPen(QPen(QColor(50, 35, 25), 1))
        painter.drawArc(QRectF(-8, -5, 6, 6), 20, 140)
        painter.drawArc(QRectF(2, -5, 6, 6), 20, 140)

        # Zzz 符号
        painter.setPen(QPen(QColor(150, 150, 150), 1))
        painter.setFont(painter.font())
        z_y = -12 + math.sin(self.frame * 0.2) * 3
        painter.drawText(QPointF(10, z_y), "Z")
        painter.drawText(QPointF(14, z_y - 3), "z")
        painter.drawText(QPointF(16, z_y - 6), "z")

    def _draw_cockroach(self, painter, is_boost, is_moving=True):
        """绘制活动中的蟑螂"""
        skin = self.SKINS[self.current_skin]

        # 地面阴影
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(0, 0, 0, 45)))
        painter.drawEllipse(QPointF(-1, 9), 20, 5)

        # 腿部（静止时停止摆动）
        if is_moving:
            leg_swing = math.sin(self.frame * 0.55) * 4
            if is_boost:
                leg_swing = math.sin(self.frame * 1.1) * 6
        else:
            leg_swing = 0
        painter.setPen(QPen(skin["leg"], 2.2, Qt.SolidLine, Qt.RoundCap))

        leg_x_positions = [-11, -2, 8]
        for i, lx in enumerate(leg_x_positions):
            swing = leg_swing if i % 2 == 0 else -leg_swing
            painter.drawLine(QPointF(lx, -9), QPointF(lx + swing - 2, -19))
            painter.drawLine(QPointF(lx, 9), QPointF(lx - swing + 2, 19))

        # 触角（静止时轻微晃动）
        if is_moving:
            antenna_swing = math.sin(self.frame * 0.22) * 2.5
            if is_boost:
                antenna_swing = math.sin(self.frame * 0.5) * 4
        else:
            antenna_swing = math.sin(self.frame * 0.08) * 1.0
        painter.setPen(QPen(skin["leg"], 1.6, Qt.SolidLine, Qt.RoundCap))

        path1 = QPainterPath()
        path1.moveTo(17, -4)
        path1.cubicTo(22, -8, 27, -12, 31 + antenna_swing, -17)
        painter.drawPath(path1)

        path2 = QPainterPath()
        path2.moveTo(17, 4)
        path2.cubicTo(22, 8, 27, 12, 31 + antenna_swing, 17)
        painter.drawPath(path2)

        painter.setBrush(QBrush(skin["leg"]))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(31 + antenna_swing, -17), 1.4, 1.4)
        painter.drawEllipse(QPointF(31 + antenna_swing, 17), 1.4, 1.4)

        # 身体
        body_color = skin["body"]
        if is_boost:
            body_color = skin["body_light"]
        painter.setBrush(QBrush(body_color))
        painter.setPen(QPen(QColor(80, 50, 30), 1))
        painter.drawEllipse(QPointF(-1, 0), self.BODY_RX, self.BODY_RY)

        # 身体高光
        painter.setBrush(QBrush(skin["body_highlight"]))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(-3, -4), 13, 6)

        # 翅膀分界线
        painter.setPen(QPen(skin["wing_line"], 1))
        painter.drawLine(QPointF(-3, -self.BODY_RY + 2),
                         QPointF(-3, self.BODY_RY - 2))
        painter.setPen(QPen(QColor(110, 70, 45, 120), 0.8))
        painter.drawLine(QPointF(-12, -6), QPointF(-6, -8))
        painter.drawLine(QPointF(-12, 6), QPointF(-6, 8))

        # 前胸背板
        painter.setBrush(QBrush(skin["body_light"]))
        painter.setPen(QPen(QColor(80, 50, 30), 1))
        painter.drawEllipse(QPointF(9, 0), 8, 8)

        # 眼睛
        eye_white = QColor(255, 255, 255)
        eye_outline = QColor(50, 35, 25)
        painter.setBrush(QBrush(eye_white))
        painter.setPen(QPen(eye_outline, 0.8))
        painter.drawEllipse(QPointF(14, -3.6), 2.3, 2.3)
        painter.drawEllipse(QPointF(14, 3.6), 2.3, 2.3)

        # 瞳孔
        pupil_color = QColor(25, 20, 20)
        if is_boost:
            pupil_color = QColor(180, 40, 40)
        elif self.mood < 30:
            pupil_color = QColor(100, 100, 100)
        painter.setBrush(QBrush(pupil_color))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(14.8, -3.6), 1.1, 1.1)
        painter.drawEllipse(QPointF(14.8, 3.6), 1.1, 1.1)

        # 眼睛高光
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.drawEllipse(QPointF(15.1, -4.1), 0.5, 0.5)
        painter.drawEllipse(QPointF(15.1, 3.1), 0.5, 0.5)

        # 腮红
        painter.setBrush(QBrush(QColor(255, 150, 160, 90)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(10, -5.5), 1.8, 1.2)
        painter.drawEllipse(QPointF(10, 5.5), 1.8, 1.2)

        # 加速速度线
        if is_boost:
            painter.setPen(QPen(QColor(255, 255, 255, 160), 1.2,
                                Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(QPointF(-18, -6), QPointF(-26, -6))
            painter.drawLine(QPointF(-20, 0), QPointF(-30, 0))
            painter.drawLine(QPointF(-18, 6), QPointF(-26, 6))


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    pet = CockroachPet()
    pet.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
