"""Command Bar Widget - Input field with slash command support."""

from PyQt6.QtCore import Qt, pyqtSignal, QStringListModel
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QLineEdit, QCompleter,
    QLabel, QSizePolicy
)
from PyQt6.QtGui import QFont, QIcon


class CommandBar(QWidget):
    """Input bar with command completion."""

    text_submitted = pyqtSignal(str)
    command_entered = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        # Prompt label
        self.prompt_label = QLabel(">")
        self.prompt_label.setFont(QFont("Consolas", 12, QFont.Weight.Bold))
        self.prompt_label.setStyleSheet("color: #4CAF50;")
        layout.addWidget(self.prompt_label)

        # Input field
        self.input = QLineEdit()
        self.input.setPlaceholderText("Type your action or /command...")
        self.input.setFont(QFont("Segoe UI", 12))
        self.input.returnPressed.connect(self._on_return_pressed)
        layout.addWidget(self.input)

        # Send button
        self.send_btn = QLabel("↵")
        self.send_btn.setFont(QFont("Segoe UI", 14))
        self.send_btn.setStyleSheet("color: #2196F3; padding: 0 10px;")
        self.send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        # TODO: Make clickable
        layout.addWidget(self.send_btn)

        # Command completer
        self.commands = [
            "/look", "/inventory", "/character", "/map",
            "/recall", "/retcon", "/summarize", "/image",
            "/choice", "/save", "/load", "/export",
        ]
        self.completer = QCompleter(self.commands)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.input.setCompleter(self.completer)

        # Style
        self.setStyleSheet("""
            CommandBar {
                background-color: #FFFFFF;
                border-top: 1px solid #E0E0E0;
            }
            QLineEdit {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 8px 12px;
                background: #FAFAFA;
                font-size: 13px;
            }
            QLineEdit:focus {
                border-color: #2196F3;
                background: white;
            }
        """)

    def _on_return_pressed(self):
        text = self.input.text().strip()
        if text:
            self.text_submitted.emit(text)
            if text.startswith("/"):
                self.command_entered.emit(text)
            self.input.clear()

    def set_text(self, text: str):
        """Set input text programmatically."""
        self.input.setText(text)

    def get_text(self) -> str:
        """Get current input text."""
        return self.input.text()

    def clear(self):
        """Clear input."""
        self.input.clear()

    def set_placeholder(self, text: str):
        """Set placeholder text."""
        self.input.setPlaceholderText(text)

    def set_enabled(self, enabled: bool):
        """Enable/disable input."""
        self.input.setEnabled(enabled)
        self.send_btn.setEnabled(enabled)