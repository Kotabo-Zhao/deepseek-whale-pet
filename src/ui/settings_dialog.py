"""Settings dialog for DeepSeek API, appearance, behavior, and Windows 11 autostart."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
)

from src.config import ConfigManager, DEFAULT_SYSTEM_PROMPT
from src.win_utils import set_windows_autostart


class SettingsDialog(QDialog):
    """User preferences dialog synced directly to ConfigManager."""

    settings_applied = pyqtSignal()

    def __init__(self, config_manager: ConfigManager, parent=None) -> None:
        super().__init__(parent)
        self.config_manager = config_manager
        self.setWindowTitle("DeepSeek 鲸鱼娘 · 设置")
        self.resize(460, 560)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        self._build_ui()
        self._apply_style()

    def _build_ui(self) -> None:
        cfg = self.config_manager.config
        root = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self.api_key_edit = QLineEdit(cfg.api_key)
        self.api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_edit.setPlaceholderText("sk-...（留空则使用离线陪伴模式）")

        self.base_url_edit = QLineEdit(cfg.api_base_url)
        self.base_url_edit.setPlaceholderText("https://api.deepseek.com")

        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        self.model_combo.addItems(["deepseek-chat", "deepseek-reasoner", "qwen2.5:7b"])
        self.model_combo.setCurrentText(cfg.model)

        self.prompt_edit = QTextEdit(cfg.system_prompt)
        self.prompt_edit.setMaximumHeight(95)

        self.scale_slider = QSlider(Qt.Orientation.Horizontal)
        self.scale_slider.setRange(22, 65)  # 0.22x to 0.65x of 512px
        self.scale_slider.setValue(int(round(cfg.scale * 100)))

        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(35, 100)
        self.opacity_slider.setValue(int(round(cfg.opacity * 100)))

        self.water_spin = QSpinBox()
        self.water_spin.setRange(10, 180)
        self.water_spin.setValue(cfg.water_reminder_min)
        self.water_spin.setSuffix(" 分钟")

        self.chk_top = QCheckBox("窗口始终置顶")
        self.chk_top.setChecked(cfg.always_on_top)
        self.chk_walk = QCheckBox("允许鲸鱼娘自主散步与互动")
        self.chk_walk.setChecked(cfg.auto_walk)
        self.chk_snap = QCheckBox("允许拖拽停靠到 Windows 活动窗口顶边")
        self.chk_snap.setChecked(cfg.snap_to_windows)
        self.chk_quiet = QCheckBox("勿扰/安静模式（关闭随机吐槽气泡）")
        self.chk_quiet.setChecked(cfg.quiet_mode)
        self.chk_water = QCheckBox("启用定时喝水与护眼提醒")
        self.chk_water.setChecked(cfg.water_reminder_enabled)
        self.chk_autostart = QCheckBox("Windows 11 开机自动启动")
        self.chk_autostart.setChecked(cfg.start_with_windows)

        form.addRow("DeepSeek API Key：", self.api_key_edit)
        form.addRow("API Base URL：", self.base_url_edit)
        form.addRow("模型名称：", self.model_combo)
        form.addRow("人设 Prompt：", self.prompt_edit)
        form.addRow("桌宠大小：", self.scale_slider)
        form.addRow("透明度：", self.opacity_slider)
        form.addRow("喝水提醒间隔：", self.water_spin)
        root.addLayout(form)

        for chk in (
            self.chk_top,
            self.chk_walk,
            self.chk_snap,
            self.chk_quiet,
            self.chk_water,
            self.chk_autostart,
        ):
            root.addWidget(chk)

        btn_row = QHBoxLayout()
        reset_prompt_btn = QPushButton("恢复默认鲸鱼娘人设")
        reset_prompt_btn.clicked.connect(lambda: self.prompt_edit.setPlainText(DEFAULT_SYSTEM_PROMPT))
        save_btn = QPushButton("保存并应用")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._save)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)

        btn_row.addWidget(reset_prompt_btn)
        btn_row.addStretch()
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(save_btn)
        root.addLayout(btn_row)

    def _apply_style(self) -> None:
        self.setStyleSheet(
            """
            QDialog {
                background-color: #0F172A;
                color: #F8FAFC;
                font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
            }
            QLineEdit, QComboBox, QTextEdit, QSpinBox {
                background-color: #1E293B;
                color: #F8FAFC;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 5px 8px;
            }
            QPushButton {
                background-color: #334155;
                color: #F8FAFC;
                border: none;
                border-radius: 6px;
                padding: 7px 14px;
            }
            #PrimaryBtn { background-color: #4D6BFE; font-weight: 600; }
            #PrimaryBtn:hover { background-color: #3B5BDB; }
            """
        )

    def _save(self) -> None:
        cfg = self.config_manager.config
        cfg.api_key = self.api_key_edit.text().strip()
        cfg.api_base_url = self.base_url_edit.text().strip() or "https://api.deepseek.com"
        cfg.model = self.model_combo.currentText().strip() or "deepseek-chat"
        cfg.system_prompt = self.prompt_edit.toPlainText().strip() or DEFAULT_SYSTEM_PROMPT
        cfg.scale = self.scale_slider.value() / 100.0
        cfg.opacity = self.opacity_slider.value() / 100.0
        cfg.water_reminder_min = self.water_spin.value()
        cfg.always_on_top = self.chk_top.isChecked()
        cfg.auto_walk = self.chk_walk.isChecked()
        cfg.snap_to_windows = self.chk_snap.isChecked()
        cfg.quiet_mode = self.chk_quiet.isChecked()
        cfg.water_reminder_enabled = self.chk_water.isChecked()
        cfg.start_with_windows = self.chk_autostart.isChecked()

        set_windows_autostart(cfg.start_with_windows)
        self.config_manager.save()
        self.settings_applied.emit()
        self.accept()
