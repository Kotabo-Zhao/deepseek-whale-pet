"""Productivity toolbox: Pomodoro timer, Todo list (earns white rice!), and Windows system monitor."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from src.config import ConfigManager, TodoItem
from src.win_utils import get_system_metrics


class ToolsDialog(QDialog):
    """Compact dark-Fluent productivity hub for Pomodoro, Todos, and System Monitor."""

    pomodoro_finished = pyqtSignal(str)
    todo_completed = pyqtSignal()

    def __init__(self, config_manager: ConfigManager, parent=None) -> None:
        super().__init__(parent)
        self.config_manager = config_manager
        self.setWindowTitle("鲸鱼娘效率工具箱")
        self.resize(400, 440)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)

        self._pomo_seconds = config_manager.config.pomodoro_work_min * 60
        self._pomo_running = False
        self._pomo_is_break = False

        self._pomo_timer = QTimer(self)
        self._pomo_timer.setInterval(1000)
        self._pomo_timer.timeout.connect(self._on_pomo_tick)

        self._sys_timer = QTimer(self)
        self._sys_timer.setInterval(2000)
        self._sys_timer.timeout.connect(self._refresh_sys_metrics)

        self._build_ui()
        self._apply_style()
        self._refresh_todos()
        self._refresh_sys_metrics()
        self._sys_timer.start()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        tabs = QTabWidget()

        # Tab 1: Pomodoro
        pomo_tab = QWidget()
        p_layout = QVBoxLayout(pomo_tab)
        p_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        p_layout.setSpacing(14)

        self.pomo_status = QLabel("专注模式 · 鲸鱼娘陪你一起冲刺！")
        self.pomo_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pomo_clock = QLabel(self._fmt_time(self._pomo_seconds))
        self.pomo_clock.setObjectName("ClockLabel")
        self.pomo_clock.setAlignment(Qt.AlignmentFlag.AlignCenter)

        btn_row = QHBoxLayout()
        self.pomo_toggle_btn = QPushButton("▶ 开始专注")
        self.pomo_toggle_btn.setObjectName("PrimaryBtn")
        self.pomo_toggle_btn.clicked.connect(self._toggle_pomo)

        reset_btn = QPushButton("↺ 重置")
        reset_btn.clicked.connect(self._reset_pomo)

        mode_btn = QPushButton("☕ 切换休息/专注")
        mode_btn.clicked.connect(self._switch_pomo_mode)

        btn_row.addWidget(self.pomo_toggle_btn)
        btn_row.addWidget(reset_btn)
        btn_row.addWidget(mode_btn)

        self.pomo_count_label = QLabel(
            f"已累计完成番茄钟：{self.config_manager.config.stats.pomodoro_done} 个"
        )
        self.pomo_count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        p_layout.addWidget(self.pomo_status)
        p_layout.addWidget(self.pomo_clock)
        p_layout.addLayout(btn_row)
        p_layout.addWidget(self.pomo_count_label)
        tabs.addTab(pomo_tab, "🍅 番茄钟")

        # Tab 2: Todos
        todo_tab = QWidget()
        t_layout = QVBoxLayout(todo_tab)
        hint = QLabel("💡 每勾选完成 1 项待办，奖励鲸鱼娘 1 碗白米饭 +5 好感！")
        hint.setWordWrap(True)
        t_layout.addWidget(hint)

        add_row = QHBoxLayout()
        self.todo_input = QLineEdit()
        self.todo_input.setPlaceholderText("添加一条待办任务…")
        self.todo_input.returnPressed.connect(self._add_todo)
        add_btn = QPushButton("添加")
        add_btn.setObjectName("PrimaryBtn")
        add_btn.clicked.connect(self._add_todo)
        add_row.addWidget(self.todo_input, stretch=1)
        add_row.addWidget(add_btn)
        t_layout.addLayout(add_row)

        self.todo_list = QListWidget()
        self.todo_list.itemChanged.connect(self._on_todo_toggled)
        t_layout.addWidget(self.todo_list, stretch=1)

        del_btn = QPushButton("清理已完成项")
        del_btn.clicked.connect(self._clear_done_todos)
        t_layout.addWidget(del_btn)
        tabs.addTab(todo_tab, "📝 待办便签")

        # Tab 3: Windows System Monitor & Pet Status
        sys_tab = QWidget()
        s_layout = QVBoxLayout(sys_tab)
        s_layout.setSpacing(12)

        self.cpu_label = QLabel("CPU 占用：--%")
        self.cpu_bar = QProgressBar()
        self.cpu_bar.setRange(0, 100)

        self.mem_label = QLabel("内存占用：--%")
        self.mem_bar = QProgressBar()
        self.mem_bar.setRange(0, 100)

        self.pet_stats_label = QLabel("")
        self.pet_stats_label.setWordWrap(True)

        s_layout.addWidget(QLabel("🖥️ Windows 实时系统状态"))
        s_layout.addWidget(self.cpu_label)
        s_layout.addWidget(self.cpu_bar)
        s_layout.addWidget(self.mem_label)
        s_layout.addWidget(self.mem_bar)
        s_layout.addSpacing(8)
        s_layout.addWidget(QLabel("🐋 鲸鱼娘养成档案"))
        s_layout.addWidget(self.pet_stats_label)
        s_layout.addStretch()
        tabs.addTab(sys_tab, "📊 状态监控")

        root.addWidget(tabs)

    def _apply_style(self) -> None:
        self.setStyleSheet(
            """
            QDialog {
                background-color: #0F172A;
                color: #F8FAFC;
                font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                border-radius: 8px;
                background: #1E293B;
                padding: 8px;
            }
            QTabBar::tab {
                background: #1E293B;
                color: #94A3B8;
                padding: 8px 14px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 4px;
            }
            QTabBar::tab:selected {
                background: #4D6BFE;
                color: #FFFFFF;
                font-weight: 600;
            }
            #ClockLabel {
                font-size: 46px;
                font-weight: 700;
                color: #93C5FD;
                letter-spacing: 2px;
            }
            QLineEdit, QListWidget {
                background-color: #0F172A;
                color: #F8FAFC;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 6px;
            }
            QPushButton {
                background-color: #334155;
                color: #F8FAFC;
                border: none;
                border-radius: 6px;
                padding: 7px 12px;
            }
            QPushButton:hover { background-color: #475569; }
            #PrimaryBtn { background-color: #4D6BFE; font-weight: 600; }
            #PrimaryBtn:hover { background-color: #3B5BDB; }
            QProgressBar {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-radius: 6px;
                text-align: center;
                height: 18px;
            }
            QProgressBar::chunk {
                background-color: #4D6BFE;
                border-radius: 5px;
            }
            """
        )

    @staticmethod
    def _fmt_time(seconds: int) -> str:
        m, s = divmod(max(0, seconds), 60)
        return f"{m:02d}:{s:02d}"

    def _toggle_pomo(self) -> None:
        if self._pomo_running:
            self._pomo_running = False
            self._pomo_timer.stop()
            self.pomo_toggle_btn.setText("▶ 继续")
        else:
            self._pomo_running = True
            self._pomo_timer.start()
            self.pomo_toggle_btn.setText("⏸ 暂停")

    def _reset_pomo(self) -> None:
        self._pomo_running = False
        self._pomo_timer.stop()
        cfg = self.config_manager.config
        mins = cfg.pomodoro_break_min if self._pomo_is_break else cfg.pomodoro_work_min
        self._pomo_seconds = mins * 60
        self.pomo_clock.setText(self._fmt_time(self._pomo_seconds))
        self.pomo_toggle_btn.setText("▶ 开始专注" if not self._pomo_is_break else "▶ 开始休息")

    def _switch_pomo_mode(self) -> None:
        self._pomo_is_break = not self._pomo_is_break
        self.pomo_status.setText(
            "休息模式 · 站起来喝口水吧~" if self._pomo_is_break else "专注模式 · 鲸鱼娘陪你一起冲刺！"
        )
        self._reset_pomo()

    def _on_pomo_tick(self) -> None:
        self._pomo_seconds -= 1
        self.pomo_clock.setText(self._fmt_time(self._pomo_seconds))
        if self._pomo_seconds <= 0:
            self._pomo_timer.stop()
            self._pomo_running = False
            if not self._pomo_is_break:
                self.config_manager.config.stats.pomodoro_done += 1
                self.config_manager.config.stats.affection += 6
                self.config_manager.save()
                self.pomo_count_label.setText(
                    f"已累计完成番茄钟：{self.config_manager.config.stats.pomodoro_done} 个"
                )
                self.pomodoro_finished.emit("叮咚！专注番茄钟完成啦！快休息 5 分钟喝口水，本鲸鱼娘给你点赞！")
            else:
                self.pomodoro_finished.emit("休息结束啦主人！准备开启下一轮高效冲刺吧~")
            self._switch_pomo_mode()

    def _refresh_todos(self) -> None:
        self.todo_list.blockSignals(True)
        self.todo_list.clear()
        for item in self.config_manager.config.todos:
            lw = QListWidgetItem(item.text)
            lw.setFlags(lw.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            lw.setCheckState(Qt.CheckState.Checked if item.done else Qt.CheckState.Unchecked)
            self.todo_list.addItem(lw)
        self.todo_list.blockSignals(False)

    def _add_todo(self) -> None:
        text = self.todo_input.text().strip()
        if not text:
            return
        self.todo_input.clear()
        self.config_manager.config.todos.append(TodoItem(text=text, done=False))
        self.config_manager.save()
        self._refresh_todos()

    def _on_todo_toggled(self, item: QListWidgetItem) -> None:
        row = self.todo_list.row(item)
        todos = self.config_manager.config.todos
        if 0 <= row < len(todos):
            was_done = todos[row].done
            now_done = item.checkState() == Qt.CheckState.Checked
            todos[row].done = now_done
            self.config_manager.save()
            if not was_done and now_done:
                self.todo_completed.emit()

    def _clear_done_todos(self) -> None:
        self.config_manager.config.todos = [
            t for t in self.config_manager.config.todos if not t.done
        ]
        self.config_manager.save()
        self._refresh_todos()

    def _refresh_sys_metrics(self) -> None:
        m = get_system_metrics()
        self.cpu_label.setText(f"CPU 占用：{m.cpu_percent:.1f}%")
        self.cpu_bar.setValue(int(round(m.cpu_percent)))
        self.mem_label.setText(
            f"内存占用：{m.memory_percent:.1f}% ({m.memory_used_gb:.1f} / {m.memory_total_gb:.1f} GB)"
        )
        self.mem_bar.setValue(int(round(m.memory_percent)))

        st = self.config_manager.config.stats
        self.pet_stats_label.setText(
            f"等级：Lv.{st.level}   好感度：{st.affection}\n"
            f"饱食度：{st.hunger:.0f}%   心情：{st.mood:.0f}%   精力：{st.energy:.0f}%\n"
            f"摸头：{st.pet_count} 次 · 投喂：{st.feed_count} 次 · 对话：{st.chat_count} 次"
        )
