"""Status Panel Widget - Shows current location, inventory, stats."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QTreeWidget, QTreeWidgetItem,
    QGroupBox, QScrollArea, QSizePolicy
)
from PyQt6.QtGui import QFont


class StatusPanel(QWidget):
    """Right-side status panel showing game state."""

    def __init__(self):
        super().__init__()
        self.setMinimumWidth(250)
        self.setMaximumWidth(350)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(10)

        # Scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameStyle(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(10)
        self.content_layout.addStretch()

        scroll.setWidget(content)
        layout.addWidget(scroll)

        # Sections
        self._setup_location_section()
        self._setup_characters_section()
        self._setup_inventory_section()
        self._setup_stats_section()

        self.clear()

    def _setup_location_section(self):
        """Current location display."""
        self.location_group = QGroupBox("📍 Location")
        loc_layout = QVBoxLayout(self.location_group)
        self.location_name = QLabel("Nowhere")
        self.location_name.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.location_name.setWordWrap(True)
        loc_layout.addWidget(self.location_name)

        self.location_desc = QLabel("")
        self.location_desc.setWordWrap(True)
        self.location_desc.setStyleSheet("color: #666; font-size: 12px;")
        loc_layout.addWidget(self.location_desc)

        self.content_layout.insertWidget(0, self.location_group)

    def _setup_characters_section(self):
        """Characters present."""
        self.characters_group = QGroupBox("👥 Characters Present")
        char_layout = QVBoxLayout(self.characters_group)
        self.characters_tree = QTreeWidget()
        self.characters_tree.setHeaderHidden(True)
        self.characters_tree.setRootIsDecorated(False)
        self.characters_tree.setMaximumHeight(150)
        char_layout.addWidget(self.characters_tree)
        self.content_layout.addWidget(self.characters_group)

    def _setup_inventory_section(self):
        """Inventory display."""
        self.inventory_group = QGroupBox("🎒 Inventory")
        inv_layout = QVBoxLayout(self.inventory_group)
        self.inventory_tree = QTreeWidget()
        self.inventory_tree.setHeaderHidden(True)
        self.inventory_tree.setRootIsDecorated(False)
        self.inventory_tree.setMaximumHeight(150)
        inv_layout.addWidget(self.inventory_tree)
        self.content_layout.addWidget(self.inventory_group)

    def _setup_stats_section(self):
        """Stats display."""
        self.stats_group = QGroupBox("📊 Stats")
        stats_layout = QVBoxLayout(self.stats_group)
        self.stats_tree = QTreeWidget()
        self.stats_tree.setHeaderHidden(True)
        self.stats_tree.setRootIsDecorated(False)
        stats_layout.addWidget(self.stats_tree)
        self.content_layout.addWidget(self.stats_group)

    def set_story(self, story_id: str):
        """Set current story."""
        self.story_id = story_id
        # TODO: Load story state

    def clear(self):
        """Clear all sections."""
        self.location_name.setText("No story loaded")
        self.location_desc.setText("")
        self.characters_tree.clear()
        self.inventory_tree.clear()
        self.stats_tree.clear()

    def update_location(self, name: str, description: str = ""):
        """Update location display."""
        self.location_name.setText(name)
        self.location_desc.setText(description)

    def update_characters(self, characters: list):
        """Update characters present."""
        self.characters_tree.clear()
        for char in characters:
            item = QTreeWidgetItem([char.get("name", "Unknown")])
            if char.get("description"):
                item.setToolTip(0, char["description"])
            self.characters_tree.addTopLevelItem(item)

    def update_inventory(self, items: list):
        """Update inventory."""
        self.inventory_tree.clear()
        for item_data in items:
            item = QTreeWidgetItem([item_data.get("name", "Unknown")])
            if item_data.get("quantity", 1) > 1:
                item.setText(0, f"{item.text(0)} ×{item_data['quantity']}")
            if item_data.get("description"):
                item.setToolTip(0, item_data["description"])
            self.inventory_tree.addTopLevelItem(item)

    def update_stats(self, stats: dict):
        """Update stats."""
        self.stats_tree.clear()
        for key, value in stats.items():
            item = QTreeWidgetItem([key.replace("_", " ").title(), str(value)])
            self.stats_tree.addTopLevelItem(item)