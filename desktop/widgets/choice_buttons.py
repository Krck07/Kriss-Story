"""Choice Buttons Widget - Displays interactive story choices."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QScrollArea, QSizePolicy
)
from PyQt6.QtGui import QFont


class ChoiceButton(QPushButton):
    """A single choice button."""

    def __init__(self, choice_id: str, text: str, choice_type: str = "action"):
        super().__init__()
        self.choice_id = choice_id
        self.choice_type = choice_type
        self.setText(text)
        self.setWordWrap(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setMinimumHeight(50)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        # Style based on type
        type_colors = {
            "action": "#2196F3",
            "dialogue": "#E91E63",
            "investigation": "#FF9800",
            "movement": "#4CAF50",
            "internal": "#9C27B0",
        }
        color = type_colors.get(choice_type, "#607D8B")

        self.setStyleSheet(f"""
            ChoiceButton {{
                background-color: white;
                border: 2px solid {color};
                border-radius: 8px;
                padding: 10px 15px;
                text-align: left;
                font-size: 13px;
                color: #333;
            }}
            ChoiceButton:hover {{
                background-color: {color}15;
            }}
            ChoiceButton:pressed {{
                background-color: {color}30;
            }}
        """)


class ChoiceButtons(QWidget):
    """Widget displaying multiple choice buttons."""

    choice_selected = pyqtSignal(str)  # choice_id

    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(8)

        # Header
        self.header = QLabel("What do you do?")
        self.header.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.header.setStyleSheet("color: #666; padding: 5px;")
        self.header.hide()
        layout.addWidget(self.header)

        # Scroll area for choices
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setMaximumHeight(300)
        self.scroll.setFrameStyle(QScrollArea.Shape.NoFrame)

        self.choices_container = QWidget()
        self.choices_layout = QVBoxLayout(self.choices_container)
        self.choices_layout.setContentsMargins(0, 0, 0, 0)
        self.choices_layout.setSpacing(6)
        self.choices_layout.addStretch()

        self.scroll.setWidget(self.choices_container)
        layout.addWidget(self.scroll)

        self.choice_buttons = []

    def add_choice(self, choice_id: str, text: str, choice_type: str = "action"):
        """Add a choice button."""
        self.header.show()

        button = ChoiceButton(choice_id, text, choice_type)
        button.clicked.connect(lambda: self.choice_selected.emit(choice_id))

        # Insert before stretch
        self.choices_layout.insertWidget(self.choices_layout.count() - 1, button)
        self.choice_buttons.append(button)

    def clear_choices(self):
        """Remove all choice buttons."""
        self.header.hide()
        for button in self.choice_buttons:
            self.choices_layout.removeWidget(button)
            button.deleteLater()
        self.choice_buttons.clear()