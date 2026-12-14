"""Chat View Widget - Displays story narration, dialogue, and choices."""

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QScrollArea, QLabel, QFrame,
    QSizePolicy, QTextEdit
)
from PyQt6.QtGui import QFont, QTextCursor, QColor, QPalette
from PyQt6.QtCore import QPropertyAnimation, QEasingCurve


class MessageWidget(QFrame):
    """A single message in the chat."""

    def __init__(self, role: str, content: str, html: bool = False):
        super().__init__()
        self.setFrameStyle(QFrame.Shape.NoFrame)
        self.role = role

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(5)

        # Role label
        if role != "narration":
            role_label = QLabel(role.capitalize())
            role_label.setStyleSheet(self._get_role_style(role))
            role_label.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            layout.addWidget(role_label)

        # Content
        if html:
            self.content = QTextEdit()
            self.content.setHtml(content)
            self.content.setReadOnly(True)
            self.content.setFrameStyle(QFrame.Shape.NoFrame)
            self.content.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.content.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            # Auto-height
            self.content.document().contentsChanged.connect(self._adjust_height)
        else:
            self.content = QLabel(content)
            self.content.setWordWrap(True)
            self.content.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.content.setStyleSheet(self._get_content_style(role))
        layout.addWidget(self.content)

    def _get_role_style(self, role: str) -> str:
        styles = {
            "user": "color: #4CAF50;",
            "assistant": "color: #2196F3;",
            "system": "color: #FF9800;",
            "narration": "color: #9C27B0;",
            "dialogue": "color: #E91E63;",
        }
        return styles.get(role, "color: #666;")

    def _get_content_style(self, role: str) -> str:
        base = "font-size: 13px; line-height: 1.5; "
        styles = {
            "user": base + "color: #333; background: #E8F5E9; border-radius: 8px; padding: 8px;",
            "assistant": base + "color: #333; background: #E3F2FD; border-radius: 8px; padding: 8px;",
            "system": base + "color: #666; background: #FFF3E0; border-radius: 8px; padding: 8px; font-style: italic;",
            "narration": base + "color: #222; background: #F3E5F5; border-radius: 8px; padding: 10px;",
            "dialogue": base + "color: #222; background: #FCE4EC; border-radius: 8px; padding: 8px;",
        }
        return styles.get(role, base + "color: #333;")

    def _adjust_height(self):
        doc = self.content.document()
        height = doc.size().height()
        self.content.setFixedHeight(int(height) + 10)


class TypingIndicator(QWidget):
    """Animated typing indicator."""

    def __init__(self):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)

        self.dots = []
        for i in range(3):
            dot = QLabel("●")
            dot.setStyleSheet("color: #999; font-size: 16px;")
            layout.addWidget(dot)
            self.dots.append(dot)

        layout.addStretch()

        self.animations = []
        for i, dot in enumerate(self.dots):
            anim = QPropertyAnimation(dot, b"pos")
            anim.setDuration(600)
            anim.setLoopCount(-1)
            anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
            self.animations.append(anim)

        self._start_animations()

    def _start_animations(self):
        for i, (dot, anim) in enumerate(zip(self.dots, self.animations)):
            anim.setStartValue(dot.pos())
            anim.setEndValue(dot.pos())
            anim.setKeyValueAt(0.5, dot.pos())
            anim.start()


class ChatView(QScrollArea):
    """Scrollable chat view with message history."""

    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        # Container widget
        self.container = QWidget()
        self.layout = QVBoxLayout(self.container)
        self.layout.setContentsMargins(10, 10, 10, 10)
        self.layout.setSpacing(8)
        self.layout.addStretch()

        self.setWidget(self.container)

        # Typing indicator
        self.typing_indicator = TypingIndicator()
        self.typing_indicator.hide()

        # Style
        self.setStyleSheet("""
            QScrollArea {
                background-color: #FAFAFA;
                border: none;
            }
            QWidget {
                background-color: #FAFAFA;
            }
        """)

    def append_message(self, role: str, content: str, html: bool = False):
        """Add a message to the chat."""
        # Remove stretch
        self.layout.removeItem(self.layout.itemAt(self.layout.count() - 1))

        msg = MessageWidget(role, content, html)
        self.layout.addWidget(msg)

        # Add stretch back
        self.layout.addStretch()

        # Auto-scroll to bottom
        QTimer.singleShot(50, self._scroll_to_bottom)

    def append_narration(self, text: str):
        """Add narration message."""
        self.append_message("narration", text)

    def append_dialogue(self, speaker: str, text: str):
        """Add dialogue message."""
        self.append_message("dialogue", f"<b>{speaker}:</b> {text}", html=True)

    def append_user(self, text: str):
        """Add user message."""
        self.append_message("user", f"<b>You:</b> {text}", html=True)

    def append_system(self, text: str):
        """Add system message."""
        self.append_message("system", text)

    def show_typing_indicator(self):
        """Show typing animation."""
        self.layout.removeItem(self.layout.itemAt(self.layout.count() - 1))
        self.layout.addWidget(self.typing_indicator)
        self.typing_indicator.show()
        self.layout.addStretch()
        QTimer.singleShot(50, self._scroll_to_bottom)

    def hide_typing_indicator(self):
        """Hide typing animation."""
        self.typing_indicator.hide()
        self.layout.removeWidget(self.typing_indicator)

    def set_html(self, html: str):
        """Set entire content as HTML (for welcome screen)."""
        self.clear()
        self.layout.removeItem(self.layout.itemAt(self.layout.count() - 1))

        content = QTextEdit()
        content.setHtml(html)
        content.setReadOnly(True)
        content.setFrameStyle(QFrame.Shape.NoFrame)
        content.setStyleSheet("background: transparent; font-size: 13px;")
        self.layout.addWidget(content)
        self.layout.addStretch()

    def clear(self):
        """Clear all messages."""
        while self.layout.count() > 1:  # Keep stretch
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _scroll_to_bottom(self):
        """Scroll to bottom."""
        self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())