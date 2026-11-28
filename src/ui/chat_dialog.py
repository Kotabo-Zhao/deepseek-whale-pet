"""DeepSeek Whale-Chan AI chat dialog with streaming responses & clipboard quick actions."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from src.ai_client import DeepSeekClient
from src.config import ConfigManager


class ChatStreamWorker(QThread):
    """Background worker for non-blocking SSE streaming from DeepSeek API."""

    chunk_received = pyqtSignal(str)
    finished_reply = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, client: DeepSeekClient, history: list[dict[str, str]], prompt: str) -> None:
        super().__init__()
        self.client = client
        self.history = list(history)
        self.prompt = prompt

    def run(self) -> None:
        parts: list[str] = []
        try:
            for chunk in self.client.stream_chat(self.history, self.prompt):
                parts.append(chunk)
                self.chunk_received.emit(chunk)
            self.finished_reply.emit("".join(parts))
        except Exception as exc:
            self.failed.emit(str(exc))


class ChatDialog(QDialog):
    """Windows 11 dark-ocean Fluent chat dialog with DeepSeek streaming & clipboard helpers."""

    thinking_started = pyqtSignal()
    reply_completed = pyqtSignal(str)

    def __init__(self, config_manager: ConfigManager, parent=None) -> None:
        super().__init__(parent)
        self.config_manager = config_manager
        self.history: list[dict[str, str]] = []
        self._worker: ChatStreamWorker | None = None

        self.setWindowTitle("DeepSeek 鲸鱼娘 · AI 桌面助手")
        self.resize(460, 560)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        self._build_ui()
        self._apply_style()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        header = QHBoxLayout()
        self.title_label = QLabel("🐋 DeepSeek 鲸鱼娘")
        self.title_label.setObjectName("HeaderTitle")
        self.mode_badge = QLabel("")
        self.mode_badge.setObjectName("ModeBadge")
        header.addWidget(self.title_label)
        header.addStretch()
        header.addWidget(self.mode_badge)
        root.addLayout(header)

        # Quick clipboard actions bar
        quick_bar = QHBoxLayout()
        quick_bar.setSpacing(6)
        for label, template in [
            ("📋 解释剪贴板代码", "请简洁清晰地解释下面这段代码的作用和潜在问题：\n\n"),
            ("🌐 翻译剪贴板", "请把下面内容自然流畅地翻译为中文（若已是中文则译为英文）：\n\n"),
            ("✨ 润色文字", "请帮我把下面这段文字润色得更专业自然：\n\n"),
        ]:
            btn = QPushButton(label)
            btn.setObjectName("QuickBtn")
            btn.clicked.connect(lambda _=False, t=template: self.ask_from_clipboard(t))
            quick_bar.addWidget(btn)
        root.addLayout(quick_bar)

        self.chat_view = QTextEdit()
        self.chat_view.setReadOnly(True)
        self.chat_view.setPlaceholderText(
            "双击鲸鱼娘随时唤醒我！\n"
            "• 已配置 DeepSeek API Key：支持 deepseek-chat / deepseek-reasoner 流式回答\n"
            "• 未配置 API Key：也可离线聊天互动~"
        )
        root.addWidget(self.chat_view, stretch=1)

        input_row = QHBoxLayout()
        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("和鲸鱼娘说点什么…（按 Enter 发送）")
        self.input_box.returnPressed.connect(self.send_current_input)

        self.send_btn = QPushButton("发送")
        self.send_btn.setObjectName("PrimaryBtn")
        self.send_btn.clicked.connect(self.send_current_input)

        self.clear_btn = QPushButton("清空")
        self.clear_btn.setObjectName("SecondaryBtn")
        self.clear_btn.clicked.connect(self.clear_chat)

        input_row.addWidget(self.input_box, stretch=1)
        input_row.addWidget(self.send_btn)
        input_row.addWidget(self.clear_btn)
        root.addLayout(input_row)

        self.refresh_mode_badge()

    def _apply_style(self) -> None:
        self.setStyleSheet(
            """
            QDialog {
                background-color: #0F172A;
                color: #F8FAFC;
                font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
            }
            #HeaderTitle {
                font-size: 16px;
                font-weight: 700;
                color: #93C5FD;
            }
            #ModeBadge {
                font-size: 11px;
                color: #E0F2FE;
                background-color: #1E3A8A;
                border-radius: 10px;
                padding: 3px 9px;
            }
            QTextEdit {
                background-color: #1E293B;
                color: #F1F5F9;
                border: 1px solid #334155;
                border-radius: 10px;
                padding: 10px;
                font-size: 13px;
            }
            QLineEdit {
                background-color: #1E293B;
                color: #F8FAFC;
                border: 1px solid #475569;
                border-radius: 8px;
                padding: 8px 10px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border-color: #4D6BFE;
            }
            #PrimaryBtn {
                background-color: #4D6BFE;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
            }
            #PrimaryBtn:hover {
                background-color: #3B5BDB;
            }
            #SecondaryBtn, #QuickBtn {
                background-color: #1E293B;
                color: #CBD5E1;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 6px 10px;
                font-size: 12px;
            }
            #SecondaryBtn:hover, #QuickBtn:hover {
                border-color: #4D6BFE;
                color: #FFFFFF;
            }
            """
        )

    def refresh_mode_badge(self) -> None:
        cfg = self.config_manager.config
        if cfg.api_key.strip():
            self.mode_badge.setText(f"在线 · {cfg.model}")
        else:
            self.mode_badge.setText("离线陪伴模式")

    def ask_from_clipboard(self, prefix: str) -> None:
        clipboard = QApplication.clipboard()
        clip_text = (clipboard.text() or "").strip() if clipboard else ""
        if not clip_text:
            self.chat_view.append("<b>鲸鱼娘：</b>剪贴板里空空的哦，先 Ctrl+C 复制一段文字或代码再来点我吧~")
            return
        self.send_prompt(prefix + clip_text[:3000])

    def send_current_input(self) -> None:
        text = self.input_box.text().strip()
        if not text:
            return
        self.input_box.clear()
        self.send_prompt(text)

    def send_prompt(self, user_text: str) -> None:
        if self._worker and self._worker.isRunning():
            return

        self.refresh_mode_badge()
        self.chat_view.append(f"<p style='color:#93C5FD;'><b>主人：</b>{self._escape(user_text)}</p>")
        self.chat_view.append("<p style='color:#E2E8F0;'><b>鲸鱼娘：</b></p>")

        cfg = self.config_manager.config
        client = DeepSeekClient(
            api_key=cfg.api_key,
            base_url=cfg.api_base_url,
            model=cfg.model,
            system_prompt=cfg.system_prompt,
            temperature=cfg.temperature,
        )

        self.send_btn.setEnabled(False)
        self.thinking_started.emit()

        self._worker = ChatStreamWorker(client, self.history, user_text)
        self._worker.chunk_received.connect(self._on_chunk)
        self._worker.finished_reply.connect(lambda full: self._on_finished(user_text, full))
        self._worker.failed.connect(self._on_failed)
        self._worker.start()

    def _on_chunk(self, chunk: str) -> None:
        cursor = self.chat_view.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText(chunk)
        self.chat_view.setTextCursor(cursor)
        self.chat_view.ensureCursorVisible()

    def _on_finished(self, user_text: str, full_reply: str) -> None:
        self.send_btn.setEnabled(True)
        self.history.append({"role": "user", "content": user_text})
        self.history.append({"role": "assistant", "content": full_reply})
        self.config_manager.config.stats.chat_count += 1
        self.config_manager.config.stats.affection += 2
        self.config_manager.save()
        self.reply_completed.emit(full_reply)

    def _on_failed(self, err: str) -> None:
        self.send_btn.setEnabled(True)
        self.chat_view.append(f"<p style='color:#FCA5A5;'>⚠️ 请求失败：{self._escape(err)}</p>")
        self.reply_completed.emit("")

    def clear_chat(self) -> None:
        self.history.clear()
        self.chat_view.clear()

    @staticmethod
    def _escape(text: str) -> str:
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br>")
        )
