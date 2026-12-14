"""Image Display Widget - Shows generated images with metadata."""

from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QScrollArea,
    QSizePolicy, QFrame
)
from PyQt6.QtGui import QPixmap, QFont, QImage
from PyQt6.QtCore import QThread, pyqtSlot

import requests
from io import BytesIO


class ImageWidget(QFrame):
    """Single image with metadata."""

    clicked = pyqtSignal(str)  # image_path

    def __init__(self, image_path: str, prompt: str = "", trigger: str = ""):
        super().__init__()
        self.image_path = image_path
        self.setFrameStyle(QFrame.Shape.Box)
        self.setLineWidth(1)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        # Image label
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumSize(200, 150)
        self.image_label.setMaximumSize(400, 300)
        self.image_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.image_label.setStyleSheet("border: 1px solid #DDD; background: #F5F5F5;")
        layout.addWidget(self.image_label)

        # Metadata
        if prompt:
            prompt_label = QLabel(f"Prompt: {prompt[:80]}{'...' if len(prompt) > 80 else ''}")
            prompt_label.setWordWrap(True)
            prompt_label.setStyleSheet("color: #666; font-size: 11px;")
            layout.addWidget(prompt_label)

        if trigger:
            trigger_label = QLabel(f"Trigger: {trigger}")
            trigger_label.setStyleSheet("color: #999; font-size: 10px;")
            layout.addWidget(trigger_label)

        self.load_image()

    def load_image(self):
        """Load image from file or URL."""
        try:
            if self.image_path.startswith("http"):
                # Load from URL (async would be better)
                response = requests.get(self.image_path, timeout=10)
                pixmap = QPixmap()
                pixmap.loadFromData(response.content)
            else:
                pixmap = QPixmap(self.image_path)

            if not pixmap.isNull():
                # Scale to fit
                scaled = pixmap.scaled(
                    350, 250,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
                self.image_label.setPixmap(scaled)
            else:
                self.image_label.setText("Failed to load")
        except Exception as e:
            self.image_label.setText(f"Error: {e}")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.image_path)
        super().mousePressEvent(event)


class ImageDisplay(QScrollArea):
    """Scrollable image gallery."""

    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.container = QWidget()
        self.layout = QVBoxLayout(self.container)
        self.layout.setContentsMargins(10, 10, 10, 10)
        self.layout.setSpacing(10)
        self.layout.addStretch()

        self.setWidget(self.container)
        self.setStyleSheet("background: #FAFAFA; border: none;")

    def add_image(self, image_path: str, prompt: str = "", trigger: str = ""):
        """Add an image to the gallery."""
        self.layout.removeItem(self.layout.itemAt(self.layout.count() - 1))

        widget = ImageWidget(image_path, prompt, trigger)
        widget.clicked.connect(self._on_image_clicked)
        self.layout.addWidget(widget)

        self.layout.addStretch()

    def _on_image_clicked(self, path: str):
        """Handle image click - could open full size viewer."""
        # TODO: Open full-size viewer dialog
        pass

    def clear(self):
        """Clear all images."""
        while self.layout.count() > 1:
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()