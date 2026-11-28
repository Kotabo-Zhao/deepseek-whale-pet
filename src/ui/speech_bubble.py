"""Floating Fluent-style speech bubble anchored above the whale-girl pet."""

from __future__ import annotations

from PyQt6.QtCore import QPoint, Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget


class SpeechBubble(QWidget):
    """Translucent rounded floating speech bubble that auto-hides."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 20)

        self.label = QLabel("")
        self.label.setWordWrap(True)
        self.label.setMaximumWidth(260)
        self.label.setStyleSheet(
            """
            QLabel {
                color: #F8FAFC;
                font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
                font-size: 13px;
                line-height: 1.4;
                background: transparent;
            }
            """
        )
        layout.addWidget(self.label)

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)

    def show_message(self, text: str, anchor_global: QPoint, duration_ms: int = 5500) -> None:
        if not text:
            return
        self.label.setText(text)
        self.adjustSize()

        screen = QApplication.screenAt(anchor_global) or QApplication.primaryScreen()
        geo = screen.availableGeometry() if screen else None

        x = anchor_global.x() - self.width() // 2
        y = anchor_global.y() - self.height() - 6

        if geo:
            x = max(geo.left() + 8, min(x, geo.right() - self.width() - 8))
            if y < geo.top() + 8:
                y = anchor_global.y() + 18

        self.move(x, y)
        self.show()
        self._hide_timer.start(duration_ms)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(2, 2, -2, -10)
        path = QPainterPath()
        path.addRoundedRect(
            float(rect.x()),
            float(rect.y()),
            float(rect.width()),
            float(rect.height()),
            14.0,
            14.0,
        )

        # Speech tail triangle at bottom center
        mid_x = self.width() / 2.0
        tail = QPainterPath()
        tail.moveTo(mid_x - 8, rect.bottom())
        tail.lineTo(mid_x, rect.bottom() + 9)
        tail.lineTo(mid_x + 8, rect.bottom())
        tail.closeSubpath()
        path = path.united(tail)

        painter.setBrush(QColor(15, 23, 42, 232))
        painter.setPen(QPen(QColor(77, 107, 254, 210), 1.5))
        painter.drawPath(path)
