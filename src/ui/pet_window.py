"""Main frameless transparent Windows 11 desktop pet window with physics, particles, tray & menu."""

from __future__ import annotations

from dataclasses import dataclass
import math
import random

from PyQt6.QtCore import QPoint, QPointF, Qt, QTimer
from PyQt6.QtGui import (
    QAction,
    QColor,
    QCursor,
    QFont,
    QIcon,
    QPainter,
    QPixmap,
    QTransform,
)
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

from src.config import ConfigManager, get_resource_path
from src.pet_state import (
    DRAG_LINES,
    DROP_LINES,
    FOOD_MENU,
    HIGH_CPU_LINES,
    PetController,
    PetMoodState,
)
from src.ui.chat_dialog import ChatDialog
from src.ui.settings_dialog import SettingsDialog
from src.ui.speech_bubble import SpeechBubble
from src.ui.tools_dialog import ToolsDialog
from src.win_utils import get_active_window_rect, get_system_metrics


@dataclass
class HeartParticle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    symbol: str
    color: QColor


class WhalePetWindow(QWidget):
    """Frameless, transparent, always-on-top DeepSeek Whale-Chan desktop pet."""

    BASE_SIZE = 512

    def __init__(self, config_manager: ConfigManager) -> None:
        super().__init__()
        self.config_manager = config_manager
        self.controller = PetController(config_manager.config.stats)

        self._sprites: dict[PetMoodState, QPixmap] = {}
        self._load_sprites()

        # Animation & physics state
        self._time = 0.0
        self._facing_left = False
        self._walking = False
        self._walk_vx = 0.0
        self._walk_ticks_left = 0

        self._dragging = False
        self._drag_moved = False
        self._drag_offset = QPoint()
        self._last_drag_pos = QPoint()
        self._vx = 0.0
        self._vy = 0.0
        self._falling = False
        self._tilt_deg = 0.0
        self._temporary_state_ticks = 0

        self._particles: list[HeartParticle] = []

        # Companion dialogs & bubble
        self.bubble = SpeechBubble()
        self.chat_dialog = ChatDialog(config_manager)
        self.chat_dialog.thinking_started.connect(self._on_ai_thinking)
        self.chat_dialog.reply_completed.connect(self._on_ai_replied)

        self.tools_dialog = ToolsDialog(config_manager)
        self.tools_dialog.pomodoro_finished.connect(self._on_pomodoro_done)
        self.tools_dialog.todo_completed.connect(self._on_todo_done)

        self.settings_dialog: SettingsDialog | None = None

        self._setup_window()
        self._setup_tray()
        self._setup_timers()
        self._restore_position()

        # Greeting on launch
        QTimer.singleShot(
            600,
            lambda: self.say("主人好呀！DeepSeek 鲸鱼娘已上线，双击我可以聊天，右键有投喂和工具箱哦~"),
        )

    def _load_sprites(self) -> None:
        for state in PetMoodState:
            path = get_resource_path(f"assets/sprites/{state.value}.png")
            pix = QPixmap(str(path))
            if pix.isNull():
                pix = QPixmap(self.BASE_SIZE, self.BASE_SIZE)
                pix.fill(Qt.GlobalColor.transparent)
            self._sprites[state] = pix

    def _setup_window(self) -> None:
        self._apply_window_flags()
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self._update_size_and_opacity()

    def _apply_window_flags(self) -> None:
        cfg = self.config_manager.config
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if cfg.always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        if cfg.click_through:
            flags |= Qt.WindowType.WindowTransparentForInput
        was_visible = self.isVisible()
        self.setWindowFlags(flags)
        if was_visible:
            self.show()

    def _update_size_and_opacity(self) -> None:
        cfg = self.config_manager.config
        side = max(110, int(round(self.BASE_SIZE * cfg.scale)))
        self.setFixedSize(side, side)
        self.setWindowOpacity(max(0.3, min(1.0, cfg.opacity)))
        self.update()

    def _restore_position(self) -> None:
        cfg = self.config_manager.config
        geo = self._screen_work_area()
        if cfg.last_x is not None and cfg.last_y is not None:
            x = max(geo.left(), min(cfg.last_x, geo.right() - self.width()))
            y = max(geo.top(), min(cfg.last_y, geo.bottom() - self.height()))
            self.move(x, y)
        else:
            self.move(geo.right() - self.width() - 48, geo.bottom() - self.height())

    def _screen_work_area(self):
        screen = QApplication.screenAt(self.frameGeometry().center()) or QApplication.primaryScreen()
        return screen.availableGeometry()

    def _setup_tray(self) -> None:
        icon_path = get_resource_path("assets/icon.png")
        icon = QIcon(str(icon_path)) if icon_path.exists() else QIcon()
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip("DeepSeek 鲸鱼娘桌面宠物")

        tray_menu = QMenu()
        act_show = QAction("🐋 显示 / 隐藏鲸鱼娘", self)
        act_show.triggered.connect(self._toggle_visible)
        act_chat = QAction("💬 打开 DeepSeek 对话", self)
        act_chat.triggered.connect(self.open_chat)
        act_tools = QAction("🍅 效率工具箱（番茄钟/待办/监控）", self)
        act_tools.triggered.connect(self.open_tools)
        act_click_through = QAction("👻 切换鼠标穿透", self)
        act_click_through.triggered.connect(self._toggle_click_through)
        act_settings = QAction("⚙️ 设置", self)
        act_settings.triggered.connect(self.open_settings)
        act_quit = QAction("❌ 退出", self)
        act_quit.triggered.connect(self.quit_app)

        for act in (act_show, act_chat, act_tools, act_click_through, act_settings):
            tray_menu.addAction(act)
        tray_menu.addSeparator()
        tray_menu.addAction(act_quit)

        self.tray.setContextMenu(tray_menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _setup_timers(self) -> None:
        # 30fps animation + physics loop
        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(33)
        self._anim_timer.timeout.connect(self._on_frame)
        self._anim_timer.start()

        # Autonomous behavior decision every 9 seconds
        self._behavior_timer = QTimer(self)
        self._behavior_timer.setInterval(9000)
        self._behavior_timer.timeout.connect(self._on_autonomous_behavior)
        self._behavior_timer.start()

        # Nurturing stats decay & high-CPU monitor every 60 seconds
        self._stats_timer = QTimer(self)
        self._stats_timer.setInterval(60000)
        self._stats_timer.timeout.connect(self._on_minute_tick)
        self._stats_timer.start()

        # Water / eye-care health reminder
        self._water_timer = QTimer(self)
        self._water_timer.timeout.connect(self._on_water_reminder)
        self._reset_water_timer()

    def _reset_water_timer(self) -> None:
        cfg = self.config_manager.config
        if cfg.water_reminder_enabled:
            self._water_timer.start(max(10, cfg.water_reminder_min) * 60 * 1000)
        else:
            self._water_timer.stop()

    # ---------- Animation & Physics ----------

    def _on_frame(self) -> None:
        self._time += 0.033

        if self._temporary_state_ticks > 0:
            self._temporary_state_ticks -= 1
            if self._temporary_state_ticks == 0 and self.controller.state not in (
                PetMoodState.SLEEP,
                PetMoodState.THINKING,
                PetMoodState.DRAG,
            ):
                self.controller.state = PetMoodState.IDLE

        # Gravity fall & landing (taskbar floor or active window top edge)
        if self._falling and not self._dragging:
            geo = self._screen_work_area()
            self._vy = min(self._vy + 1.35, 24.0)
            self._vx *= 0.96
            nx = int(round(self.x() + self._vx))
            ny = int(round(self.y() + self._vy))

            # Bounce off screen left/right walls
            if nx < geo.left():
                nx = geo.left()
                self._vx = -self._vx * 0.45
            elif nx > geo.right() - self.width():
                nx = geo.right() - self.width()
                self._vx = -self._vx * 0.45

            landed = False
            # Optional perch onto Windows 11 foreground window top edge
            if self.config_manager.config.snap_to_windows and self._vy > 0:
                win = get_active_window_rect(exclude_hwnd=int(self.winId()))
                if win is not None:
                    foot_y_prev = self.y() + self.height()
                    foot_y_next = ny + self.height()
                    center_x = nx + self.width() // 2
                    if (
                        win.left + 20 <= center_x <= win.right - 20
                        and foot_y_prev <= win.top + 14
                        and foot_y_next >= win.top
                    ):
                        ny = win.top - self.height() + 8
                        landed = True

            # Land on Windows taskbar work area bottom
            floor_y = geo.bottom() - self.height()
            if ny >= floor_y:
                ny = floor_y
                landed = True

            self.move(nx, ny)
            if landed:
                self._falling = False
                self._vx = 0.0
                self._vy = 0.0
                self._tilt_deg = 0.0
                self.controller.state = PetMoodState.IDLE
                self._save_position()

        # Autonomous walking along current level
        elif self._walking and not self._dragging and self.controller.state == PetMoodState.IDLE:
            geo = self._screen_work_area()
            nx = int(round(self.x() + self._walk_vx))
            if nx <= geo.left() + 8:
                nx = geo.left() + 8
                self._walk_vx = abs(self._walk_vx)
                self._facing_left = False
            elif nx >= geo.right() - self.width() - 8:
                nx = geo.right() - self.width() - 8
                self._walk_vx = -abs(self._walk_vx)
                self._facing_left = True
            self.move(nx, self.y())
            self._walk_ticks_left -= 1
            if self._walk_ticks_left <= 0:
                self._walking = False
                self._save_position()

        # Ease tilt back to 0 when not dragging
        if not self._dragging:
            self._tilt_deg *= 0.84

        # Update floating heart/sparkle particles
        if self._particles:
            alive: list[HeartParticle] = []
            for p in self._particles:
                p.x += p.vx
                p.y += p.vy
                p.life -= 0.033
                if p.life > 0:
                    alive.append(p)
            self._particles = alive

        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        pix = self._sprites.get(self.controller.state, self._sprites[PetMoodState.IDLE])
        w, h = self.width(), self.height()

        # Subtle procedural breathing + bobbing so the static sprite feels alive
        if self.controller.state == PetMoodState.SLEEP:
            breath = 1.0 + 0.018 * math.sin(self._time * 2.1)
            bob_y = 1.5 * math.sin(self._time * 2.1)
        elif self._walking:
            breath = 1.0
            bob_y = -abs(math.sin(self._time * 10.0)) * 5.0
        elif self.controller.state == PetMoodState.THINKING:
            breath = 1.0 + 0.012 * math.sin(self._time * 5.0)
            bob_y = 2.0 * math.sin(self._time * 5.0)
        else:
            breath = 1.0 + 0.014 * math.sin(self._time * 3.0)
            bob_y = 2.5 * math.sin(self._time * 3.0)

        painter.save()
        painter.translate(w / 2.0, h / 2.0 + bob_y)
        if abs(self._tilt_deg) > 0.2:
            painter.rotate(self._tilt_deg)
        sx = -1.0 if self._facing_left else 1.0
        painter.scale(sx * (1.0 / breath), breath)

        target_w = int(w * 0.92)
        target_h = int(h * 0.92)
        painter.drawPixmap(
            -target_w // 2,
            -target_h // 2,
            target_w,
            target_h,
            pix,
        )
        painter.restore()

        # Draw floating heart/sparkle particles on top
        if self._particles:
            font = QFont("Segoe UI Emoji", max(11, int(w * 0.09)))
            painter.setFont(font)
            for p in self._particles:
                alpha = int(255 * max(0.0, p.life / p.max_life))
                col = QColor(p.color)
                col.setAlpha(alpha)
                painter.setPen(col)
                painter.drawText(QPointF(p.x, p.y), p.symbol)

    def spawn_particles(self, symbol: str = "❤", color_hex: str = "#F472B6", count: int = 6) -> None:
        w, h = self.width(), self.height()
        for _ in range(count):
            self._particles.append(
                HeartParticle(
                    x=w * random.uniform(0.28, 0.72),
                    y=h * random.uniform(0.18, 0.45),
                    vx=random.uniform(-0.8, 0.8),
                    vy=random.uniform(-2.0, -1.0),
                    life=1.1,
                    max_life=1.1,
                    symbol=symbol,
                    color=QColor(color_hex),
                )
            )

    # ---------- Mouse Interaction ----------

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_moved = False
            self._falling = False
            self._walking = False
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._last_drag_pos = event.globalPosition().toPoint()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())
            event.accept()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if not self._dragging or self.config_manager.config.lock_position:
            return
        cur = event.globalPosition().toPoint()
        delta = cur - self._last_drag_pos
        if not self._drag_moved and delta.manhattanLength() > 5:
            self._drag_moved = True
            self.controller.state = PetMoodState.DRAG
            self.say(random.choice(DRAG_LINES), duration_ms=2600)

        if self._drag_moved:
            self.move(cur - self._drag_offset)
            self._vx = max(-18.0, min(18.0, float(delta.x()) * 0.6))
            self._vy = max(-18.0, min(18.0, float(delta.y()) * 0.6))
            self._tilt_deg = max(-18.0, min(18.0, float(delta.x()) * 1.1))
            self._last_drag_pos = cur

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self._dragging = False
        if self._drag_moved:
            self._falling = True
            self.say(random.choice(DROP_LINES), duration_ms=2800)
        else:
            # Single click without dragging -> pat head!
            state, line = self.controller.pat_head()
            self._set_temp_state(state, seconds=3.5)
            self.spawn_particles("❤", "#FB7185", count=6)
            self.config_manager.save()
            self.say(line)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.open_chat()

    # ---------- Context Menu & Actions ----------

    def _show_context_menu(self, global_pos: QPoint) -> None:
        cfg = self.config_manager.config
        menu = QMenu(self)
        menu.setStyleSheet(
            """
            QMenu {
                background-color: #0F172A;
                color: #F8FAFC;
                border: 1px solid #4D6BFE;
                border-radius: 8px;
                padding: 6px;
                font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
            }
            QMenu::item { padding: 6px 18px; border-radius: 4px; }
            QMenu::item:selected { background-color: #4D6BFE; }
            """
        )

        status_act = QAction(self.controller.format_status_summary(), self)
        status_act.setEnabled(False)
        menu.addAction(status_act)
        menu.addSeparator()

        act_chat = QAction("💬 和鲸鱼娘聊天 (DeepSeek AI)", self)
        act_chat.triggered.connect(self.open_chat)
        menu.addAction(act_chat)

        feed_menu = menu.addMenu("🍚 投喂鲸鱼娘")
        for food in FOOD_MENU.values():
            f_act = QAction(f"{food.emoji} {food.name} (+{int(food.hunger_delta)}饱食)", self)
            f_act.triggered.connect(lambda _=False, fid=food.id: self._feed_pet(fid))
            feed_menu.addAction(f_act)

        act_tease = QAction("😈 喊她「大肥鱼」（慎点）", self)
        act_tease.triggered.connect(self._tease_pet)
        menu.addAction(act_tease)

        sleep_label = "☀️ 叫醒鲸鱼娘" if self.controller.state == PetMoodState.SLEEP else "💤 摸鱼打盹"
        act_sleep = QAction(sleep_label, self)
        act_sleep.triggered.connect(self._toggle_sleep)
        menu.addAction(act_sleep)

        act_tools = QAction("🍅 效率工具箱（番茄钟/待办/监控）", self)
        act_tools.triggered.connect(self.open_tools)
        menu.addAction(act_tools)

        menu.addSeparator()

        act_lock = QAction("🔒 锁定位置", self, checkable=True)
        act_lock.setChecked(cfg.lock_position)
        act_lock.triggered.connect(self._toggle_lock)
        menu.addAction(act_lock)

        act_quiet = QAction("🔕 勿扰安静模式", self, checkable=True)
        act_quiet.setChecked(cfg.quiet_mode)
        act_quiet.triggered.connect(self._toggle_quiet)
        menu.addAction(act_quiet)

        act_settings = QAction("⚙️ 设置与 DeepSeek API", self)
        act_settings.triggered.connect(self.open_settings)
        menu.addAction(act_settings)

        act_hide = QAction("🔽 最小化到托盘", self)
        act_hide.triggered.connect(self.hide)
        menu.addAction(act_hide)

        act_quit = QAction("❌ 退出", self)
        act_quit.triggered.connect(self.quit_app)
        menu.addAction(act_quit)

        menu.exec(global_pos)

    def _feed_pet(self, food_id: str) -> None:
        state, msg = self.controller.feed(food_id)
        self._set_temp_state(state, seconds=4.5)
        self.spawn_particles("🍚" if food_id == "white_rice" else "✨", "#60A5FA", count=7)
        self.config_manager.save()
        self.say(msg)

    def _tease_pet(self) -> None:
        state, msg = self.controller.tease_fat_fish()
        self._set_temp_state(state, seconds=5.0)
        self.spawn_particles("💢", "#F87171", count=5)
        self.config_manager.save()
        self.say(msg)

    def _toggle_sleep(self) -> None:
        self._walking = False
        state, msg = self.controller.toggle_sleep()
        self.say(msg)
        self.update()

    def _toggle_lock(self, checked: bool) -> None:
        self.config_manager.config.lock_position = checked
        self.config_manager.save()

    def _toggle_quiet(self, checked: bool) -> None:
        self.config_manager.config.quiet_mode = checked
        self.config_manager.save()

    def _toggle_click_through(self) -> None:
        cfg = self.config_manager.config
        cfg.click_through = not cfg.click_through
        self.config_manager.save()
        self._apply_window_flags()
        if cfg.click_through:
            self.tray.showMessage("DeepSeek 鲸鱼娘", "已开启鼠标穿透模式，可通过右下角托盘图标关闭。")

    def _toggle_visible(self) -> None:
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show()
            self.raise_()

    # ---------- Autonomous Behaviors & Alerts ----------

    def _on_autonomous_behavior(self) -> None:
        cfg = self.config_manager.config
        if self._dragging or self._falling or self.controller.state in (
            PetMoodState.SLEEP,
            PetMoodState.THINKING,
        ):
            return

        roll = random.random()
        if cfg.auto_walk and not cfg.lock_position and roll < 0.35:
            self._walking = True
            speed = random.choice([-1.8, 1.8])
            self._walk_vx = speed
            self._facing_left = speed < 0
            self._walk_ticks_left = random.randint(45, 110)
        elif not cfg.quiet_mode and roll < 0.55:
            self.say(self.controller.random_idle_line(), duration_ms=4800)

    def _on_minute_tick(self) -> None:
        alert = self.controller.tick_decay(1.0)
        self.config_manager.save()
        cfg = self.config_manager.config

        if alert and not cfg.quiet_mode:
            self.say(alert, duration_ms=5500)
            return

        if not cfg.quiet_mode:
            metrics = get_system_metrics()
            if metrics.cpu_percent >= cfg.cpu_alert_threshold:
                self._set_temp_state(PetMoodState.ANGRY, seconds=4.0)
                self.say(
                    HIGH_CPU_LINES[0].format(cpu=metrics.cpu_percent),
                    duration_ms=5500,
                )
            elif metrics.memory_percent >= 90.0:
                self._set_temp_state(PetMoodState.THINKING, seconds=4.0)
                self.say(
                    HIGH_CPU_LINES[1].format(mem=metrics.memory_percent),
                    duration_ms=5500,
                )

    def _on_water_reminder(self) -> None:
        if not self.config_manager.config.quiet_mode:
            self._set_temp_state(PetMoodState.HAPPY, seconds=4.0)
            self.say("🫧 主人喝水时间到啦！顺便远眺 20 秒保护一下眼睛吧~", duration_ms=6500)

    # ---------- Dialog Callbacks ----------

    def open_chat(self) -> None:
        self.chat_dialog.refresh_mode_badge()
        self.chat_dialog.show()
        self.chat_dialog.raise_()
        self.chat_dialog.activateWindow()

    def open_tools(self) -> None:
        self.tools_dialog.show()
        self.tools_dialog.raise_()
        self.tools_dialog.activateWindow()

    def open_settings(self) -> None:
        if self.settings_dialog is None:
            self.settings_dialog = SettingsDialog(self.config_manager)
            self.settings_dialog.settings_applied.connect(self._on_settings_applied)
        self.settings_dialog.show()
        self.settings_dialog.raise_()
        self.settings_dialog.activateWindow()

    def _on_settings_applied(self) -> None:
        self._apply_window_flags()
        self._update_size_and_opacity()
        self._reset_water_timer()
        self.chat_dialog.refresh_mode_badge()
        self.say("设置已保存并立即生效啦！✨")

    def _on_ai_thinking(self) -> None:
        self._walking = False
        self.controller.state = PetMoodState.THINKING
        self.spawn_particles("✦", "#60A5FA", count=5)
        self.update()

    def _on_ai_replied(self, reply: str) -> None:
        if reply:
            self._set_temp_state(PetMoodState.HAPPY, seconds=3.5)
            preview = reply.replace("\n", " ").strip()
            if len(preview) > 52:
                preview = preview[:52] + "…"
            self.say(preview, duration_ms=5000)
        else:
            self.controller.state = PetMoodState.IDLE
            self.update()

    def _on_pomodoro_done(self, msg: str) -> None:
        self._set_temp_state(PetMoodState.HAPPY, seconds=5.0)
        self.spawn_particles("🎉", "#93C5FD", count=8)
        self.say(msg, duration_ms=7000)

    def _on_todo_done(self) -> None:
        msg = self.controller.reward_task_completed()
        self.config_manager.save()
        self._set_temp_state(PetMoodState.HAPPY, seconds=4.5)
        self.spawn_particles("🍚", "#93C5FD", count=6)
        self.say(msg, duration_ms=5500)

    def _set_temp_state(self, state: PetMoodState, seconds: float = 3.5) -> None:
        self.controller.state = state
        self._temporary_state_ticks = int(seconds * 30)
        self.update()

    def say(self, text: str, duration_ms: int = 5000) -> None:
        if not self.isVisible():
            return
        anchor = QPoint(self.x() + self.width() // 2, self.y() + 8)
        self.bubble.show_message(text, anchor, duration_ms=duration_ms)

    def _save_position(self) -> None:
        self.config_manager.config.last_x = self.x()
        self.config_manager.config.last_y = self.y()
        self.config_manager.save()

    def quit_app(self) -> None:
        self._save_position()
        self.bubble.close()
        self.chat_dialog.close()
        self.tools_dialog.close()
        self.tray.hide()
        QApplication.quit()
