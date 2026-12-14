"""World Browser Widget - Explore entities and relationships."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
    QLineEdit, QComboBox, QLabel, QSplitter, QTextEdit,
    QGroupBox, QPushButton, QMenu
)
from PyQt6.QtGui import QFont, QAction


class WorldBrowser(QWidget):
    """World browser with entity tree and detail view."""

    entity_selected = pyqtSignal(str)  # entity_id

    def __init__(self):
        super().__init__()
        self.setMinimumWidth(250)
        self.current_story_id = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Toolbar
        toolbar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search entities...")
        self.search_input.textChanged.connect(self._filter_entities)
        toolbar.addWidget(self.search_input)

        self.type_filter = QComboBox()
        self.type_filter.addItems(["All", "Location", "Character", "Item", "Faction", "Event", "Concept"])
        self.type_filter.currentTextChanged.connect(self._filter_entities)
        toolbar.addWidget(self.type_filter)

        layout.addLayout(toolbar)

        # Splitter: tree on left, details on right
        splitter = QSplitter(Qt.Orientation.Vertical)

        # Entity tree
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Entity", "Type"])
        self.tree.setColumnWidth(0, 200)
        self.tree.itemClicked.connect(self._on_item_clicked)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_context_menu)
        splitter.addWidget(self.tree)

        # Detail view
        self.detail = QTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setFont(QFont("Consolas", 10))
        splitter.addWidget(self.detail)

        splitter.setSizes([400, 200])
        layout.addWidget(splitter)

    def set_story(self, story_id: str):
        """Set current story."""
        self.current_story_id = story_id
        self._load_entities()

    def clear(self):
        """Clear browser."""
        self.tree.clear()
        self.detail.clear()
        self.current_story_id = None

    def _load_entities(self):
        """Load entities from backend."""
        # TODO: Load from backend API
        # For now, add sample data
        self._add_sample_entities()

    def _add_sample_entities(self):
        """Add sample entities for testing."""
        categories = {
            "Locations": [
                ("The Capital City", "location"),
                ("Ancient Forest", "location"),
                ("Dwarven Mines", "location"),
            ],
            "Characters": [
                ("Aric the Brave", "character"),
                ("Elena the Wise", "character"),
                ("Grim the Blacksmith", "character"),
            ],
            "Items": [
                ("Sword of Dawn", "item"),
                ("Ancient Map", "item"),
                ("Healing Potion", "item"),
            ],
            "Factions": [
                ("Royal Guard", "faction"),
                ("Forest Druids", "faction"),
                ("Merchant Guild", "faction"),
            ],
            "Events": [
                ("Festival of Light", "event"),
                ("The Great War", "event"),
            ],
            "Concepts": [
                ("The Prophecy", "concept"),
                ("Ancient Magic", "concept"),
            ],
        }

        for cat_name, entities in categories.items():
            cat_item = QTreeWidgetItem([cat_name, ""])
            cat_item.setFont(0, QFont("Segoe UI", 10, QFont.Weight.Bold))
            cat_item.setData(0, Qt.ItemDataRole.UserRole, {"type": "category"})
            self.tree.addTopLevelItem(cat_item)

            for name, etype in entities:
                item = QTreeWidgetItem([name, etype.capitalize()])
                item.setData(0, Qt.ItemDataRole.UserRole, {
                    "type": "entity",
                    "entity_type": etype,
                    "name": name,
                })
                cat_item.addChild(item)

            cat_item.setExpanded(True)

    def _filter_entities(self):
        """Filter entities by search text and type."""
        search_text = self.search_input.text().lower()
        type_filter = self.type_filter.currentText().lower()

        def matches(item):
            data = item.data(0, Qt.ItemDataRole.UserRole)
            if not data or data.get("type") != "entity":
                return True  # Always show categories

            name_match = search_text in item.text(0).lower()
            type_match = type_filter == "all" or item.text(1).lower() == type_filter
            return name_match and type_match

        def update_visibility(item):
            visible = matches(item)
            item.setHidden(not visible)
            # If any child is visible, show parent
            for i in range(item.childCount()):
                child = item.child(i)
                update_visibility(child)
                if not child.isHidden():
                    visible = True
            item.setHidden(not visible)

        for i in range(self.tree.topLevelItemCount()):
            update_visibility(self.tree.topLevelItem(i))

    def _on_item_clicked(self, item: QTreeWidgetItem, column: int):
        """Handle entity selection."""
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if data and data.get("type") == "entity":
            self._show_entity_detail(data)

    def _show_entity_detail(self, data: dict):
        """Show entity details."""
        name = data.get("name", "Unknown")
        etype = data.get("entity_type", "unknown")

        detail = f"<h2>{name}</h2>"
        detail += f"<p><b>Type:</b> {etype.capitalize()}</p>"
        detail += "<p><i>Detail view not yet fully implemented. Would show properties, relationships, and history.</i></p>"

        self.detail.setHtml(detail)

    def _show_context_menu(self, pos):
        """Show context menu for entity."""
        item = self.tree.itemAt(pos)
        if not item:
            return

        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data or data.get("type") != "entity":
            return

        menu = QMenu(self)
        view_action = QAction("View Details", self)
        view_action.triggered.connect(lambda: self._show_entity_detail(data))
        menu.addAction(view_action)

        edit_action = QAction("Edit", self)
        edit_action.triggered.connect(lambda: self._edit_entity(data))
        menu.addAction(edit_action)

        menu.addSeparator()

        delete_action = QAction("Delete", self)
        delete_action.triggered.connect(lambda: self._delete_entity(data))
        menu.addAction(delete_action)

        menu.exec(self.tree.mapToGlobal(pos))

    def _edit_entity(self, data: dict):
        """Edit entity (placeholder)."""
        pass

    def _delete_entity(self, data: dict):
        """Delete entity (placeholder)."""
        pass