"""Image Gallery Window - View generated images."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea,
    QLabel, QPushButton, QLineEdit, QComboBox,
    QFrame, QSizePolicy, QMenu
)
from PyQt6.QtGui import QPixmap, QFont, QAction
from PyQt6.QtWidgets import QFileDialog, QMessageBox

from desktop.widgets.image_display import ImageWidget


class ImageGallery(QWidget):
    """Gallery of generated images."""

    def __init__(self):
        super().__init__()
        self.current_story_id = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Toolbar
        toolbar = QHBoxLayout()

        self.generate_btn = QPushButton("Generate Image")
        self.generate_btn.clicked.connect(self._generate_image)
        toolbar.addWidget(self.generate_btn)

        toolbar.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search images...")
        self.search_input.setMaximumWidth(200)
        self.search_input.textChanged.connect(self._filter_images)
        toolbar.addWidget(self.search_input)

        self.trigger_filter = QComboBox()
        self.trigger_filter.addItems(["All", "Location Change", "Major Event", "Character Intro", "Player Request"])
        self.trigger_filter.currentTextChanged.connect(self._filter_images)
        toolbar.addWidget(self.trigger_filter)

        layout.addLayout(toolbar)

        # Scroll area for images
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.container = QWidget()
        self.grid_layout = QVBoxLayout(self.container)
        self.grid_layout.setContentsMargins(10, 10, 10, 10)
        self.grid_layout.setSpacing(10)
        self.grid_layout.addStretch()

        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll)

        self.image_widgets = []

    def set_story(self, story_id: str):
        """Set current story."""
        self.current_story_id = story_id
        self._load_images()

    def clear(self):
        """Clear gallery."""
        self.current_story_id = None
        for widget in self.image_widgets:
            self.grid_layout.removeWidget(widget)
            widget.deleteLater()
        self.image_widgets.clear()

    def _load_images(self):
        """Load images from backend."""
        # TODO: Load from backend API
        # For now, add placeholder
        pass

    def add_image(self, filename: str, prompt: str = "", trigger: str = ""):
        """Add an image to the gallery."""
        self.grid_layout.removeItem(self.grid_layout.itemAt(self.grid_layout.count() - 1))

        widget = ImageWidget(filename, prompt, trigger)
        widget.clicked.connect(self._on_image_clicked)
        widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        widget.customContextMenuRequested.connect(lambda pos, w=widget: self._show_context_menu(pos, w))

        self.grid_layout.addWidget(widget)
        self.image_widgets.append(widget)

        self.grid_layout.addStretch()

    def _filter_images(self):
        """Filter images by search and trigger."""
        search_text = self.search_input.text().lower()
        trigger_filter = self.trigger_filter.currentText().lower()

        for widget in self.image_widgets:
            match = True
            if search_text:
                match = search_text in widget.image_path.lower()
            if match and trigger_filter != "all":
                # Would need to store trigger on widget
                pass
            widget.setVisible(match)

    def _on_image_clicked(self, path: str):
        """Handle image click - open full size."""
        self._open_full_size(path)

    def _show_context_menu(self, pos, widget: ImageWidget):
        """Show context menu for image."""
        menu = QMenu(self)

        open_action = QAction("Open Full Size", self)
        open_action.triggered.connect(lambda: self._open_full_size(widget.image_path))
        menu.addAction(open_action)

        save_action = QAction("Save As...", self)
        save_action.triggered.connect(lambda: self._save_image(widget.image_path))
        menu.addAction(save_action)

        menu.addSeparator()

        delete_action = QAction("Delete", self)
        delete_action.triggered.connect(lambda: self._delete_image(widget))
        menu.addAction(delete_action)

        menu.exec(widget.mapToGlobal(pos))

    def _open_full_size(self, path: str):
        """Open full-size image viewer."""
        # TODO: Implement full-size viewer dialog
        pass

    def _save_image(self, path: str):
        """Save image to file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Image", path, "PNG Files (*.png);;All Files (*)"
        )
        if file_path:
            # TODO: Copy image
            pass

    def _delete_image(self, widget: ImageWidget):
        """Delete image."""
        reply = QMessageBox.question(
            self, "Delete Image",
            "Delete this image permanently?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.grid_layout.removeWidget(widget)
            widget.deleteLater()
            self.image_widgets.remove(widget)

    def _generate_image(self):
        """Open image generation dialog."""
        # TODO: Implement
        pass