"""Main Window for StoryWriter Desktop."""

import logging
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, QTimer, pyqtSlot, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QTextEdit, QLineEdit, QPushButton, QLabel, QScrollArea,
    QDockWidget, QTabWidget, QMenuBar, QMenu, QFileDialog,
    QMessageBox, QInputDialog, QStyle, QToolBar, QStatusBar,
    QTreeWidget, QTreeWidgetItem, QComboBox, QProgressBar
)
from PyQt6.QtGui import QAction, QIcon, QFont, QTextCursor, QPixmap

from desktop.app import get_app
from desktop.widgets.chat_view import ChatView
from desktop.widgets.choice_buttons import ChoiceButtons
from desktop.widgets.command_bar import CommandBar
from desktop.widgets.status_panel import StatusPanel
from desktop.widgets.image_display import ImageDisplay
from desktop.windows.wizard_window import WizardWindow
from desktop.windows.settings_dialog import SettingsDialog
from desktop.windows.world_browser import WorldBrowser
from desktop.windows.image_gallery import ImageGallery
from desktop.workers.llm_worker import LLMWorker
from desktop.workers.image_worker import ImageWorker


logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("StoryWriter")
        self.resize(1400, 900)

        self.app = get_app()
        self.current_session_id: Optional[str] = None
        self.current_story_id: Optional[str] = None

        self._setup_ui()
        self._setup_menu()
        self._setup_toolbar()
        self._setup_statusbar()
        self._connect_signals()

        # Show welcome screen
        self._show_welcome()

    def _setup_ui(self):
        """Setup main UI layout."""
        # Central widget with splitter
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)

        # Main splitter (left: world browser, center: chat, right: status)
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(self.main_splitter)

        # Left panel - World Browser (dockable)
        self.world_browser = WorldBrowser()
        self.world_dock = QDockWidget("World", self)
        self.world_dock.setWidget(self.world_browser)
        self.world_dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
        )
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.world_dock)

        # Center panel - Chat view
        self.chat_view = ChatView()
        self.main_splitter.addWidget(self.chat_view)

        # Right panel - Status/Info
        self.status_panel = StatusPanel()
        self.status_dock = QDockWidget("Status", self)
        self.status_dock.setWidget(self.status_panel)
        self.status_dock.setAllowedAreas(
            Qt.DockWidgetArea.RightDockWidgetArea | Qt.DockWidgetArea.LeftDockWidgetArea
        )
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.status_dock)

        # Bottom panel - Choices and Command bar
        self.bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(self.bottom_widget)
        bottom_layout.setContentsMargins(5, 5, 5, 5)

        self.choice_buttons = ChoiceButtons()
        self.choice_buttons.choice_selected.connect(self._on_choice_selected)
        bottom_layout.addWidget(self.choice_buttons)

        self.command_bar = CommandBar()
        self.command_bar.command_entered.connect(self._on_command_entered)
        self.command_bar.text_submitted.connect(self._on_text_submitted)
        bottom_layout.addWidget(self.command_bar)

        # Add bottom as a dock widget
        self.bottom_dock = QDockWidget("Input", self)
        self.bottom_dock.setWidget(self.bottom_widget)
        self.bottom_dock.setAllowedAreas(Qt.DockWidgetArea.BottomDockWidgetArea)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.bottom_dock)

        # Image gallery (tabbed with chat)
        self.image_gallery = ImageGallery()
        self.chat_tabs = QTabWidget()
        self.chat_tabs.addTab(self.chat_view, "Story")
        self.chat_tabs.addTab(self.image_gallery, "Images")
        self.main_splitter.replaceWidget(0, self.chat_tabs)

        # Set splitter sizes
        self.main_splitter.setSizes([800, 300])

    def _setup_menu(self):
        """Setup menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        new_action = QAction("&New Story...", self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self._new_story)
        file_menu.addAction(new_action)

        open_action = QAction("&Open Story...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._open_story)
        file_menu.addAction(open_action)

        file_menu.addSeparator()

        save_action = QAction("&Save", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self._save_story)
        file_menu.addAction(save_action)

        save_as_action = QAction("Save &As...", self)
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self._save_story_as)
        file_menu.addAction(save_as_action)

        file_menu.addSeparator()

        export_menu = file_menu.addMenu("&Export")
        export_html = QAction("Export as &HTML...", self)
        export_html.triggered.connect(lambda: self._export_story("html"))
        export_menu.addAction(export_html)
        export_pdf = QAction("Export as &PDF...", self)
        export_pdf.triggered.connect(lambda: self._export_story("pdf"))
        export_menu.addAction(export_pdf)
        export_epub = QAction("Export as &EPUB...", self)
        export_epub.triggered.connect(lambda: self._export_story("epub"))
        export_menu.addAction(export_epub)

        file_menu.addSeparator()

        quit_action = QAction("&Quit", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        # Edit menu
        edit_menu = menubar.addMenu("&Edit")

        undo_action = QAction("&Undo", self)
        undo_action.setShortcut("Ctrl+Z")
        edit_menu.addAction(undo_action)

        redo_action = QAction("&Redo", self)
        redo_action.setShortcut("Ctrl+Y")
        edit_menu.addAction(redo_action)

        edit_menu.addSeparator()

        retcon_action = QAction("&Retcon Last Turn", self)
        retcon_action.setShortcut("Ctrl+R")
        retcon_action.triggered.connect(self._retcon)
        edit_menu.addAction(retcon_action)

        # View menu
        view_menu = menubar.addMenu("&View")

        toggle_world = QAction("&World Browser", self)
        toggle_world.setCheckable(True)
        toggle_world.setChecked(True)
        toggle_world.toggled.connect(self.world_dock.setVisible)
        view_menu.addAction(toggle_world)

        toggle_status = QAction("&Status Panel", self)
        toggle_status.setCheckable(True)
        toggle_status.setChecked(True)
        toggle_status.toggled.connect(self.status_dock.setVisible)
        view_menu.addAction(toggle_status)

        toggle_images = QAction("&Image Gallery", self)
        toggle_images.setCheckable(True)
        toggle_images.setChecked(True)
        toggle_images.toggled.connect(lambda v: self.chat_tabs.setTabVisible(1, v))
        view_menu.addAction(toggle_images)

        # Tools menu
        tools_menu = menubar.addMenu("&Tools")

        settings_action = QAction("&Settings...", self)
        settings_action.triggered.connect(self._show_settings)
        tools_menu.addAction(settings_action)

        generate_image_action = QAction("&Generate Image...", self)
        generate_image_action.setShortcut("Ctrl+I")
        generate_image_action.triggered.connect(self._generate_image_dialog)
        tools_menu.addAction(generate_image_action)

        # Help menu
        help_menu = menubar.addMenu("&Help")

        about_action = QAction("&About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _setup_toolbar(self):
        """Setup toolbar."""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        # New story
        new_action = QAction(self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon), "New", self)
        new_action.triggered.connect(self._new_story)
        toolbar.addAction(new_action)

        # Open story
        open_action = QAction(self.style().standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon), "Open", self)
        open_action.triggered.connect(self._open_story)
        toolbar.addAction(open_action)

        # Save
        save_action = QAction(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogSaveButton), "Save", self)
        save_action.triggered.connect(self._save_story)
        toolbar.addAction(save_action)

        toolbar.addSeparator()

        # Retcon
        retcon_action = QAction(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowBack), "Retcon", self)
        retcon_action.triggered.connect(self._retcon)
        toolbar.addAction(retcon_action)

        # Generate image
        img_action = QAction(self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView), "Image", self)
        img_action.triggered.connect(self._generate_image_dialog)
        toolbar.addAction(img_action)

        toolbar.addSeparator()

        # Model selector
        toolbar.addWidget(QLabel("Model:"))
        self.model_combo = QComboBox()
        self.model_combo.addItems(["llama3.1:8b", "mistral:7b", "codellama:7b"])
        toolbar.addWidget(self.model_combo)

    def _setup_statusbar(self):
        """Setup status bar."""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self.status_label = QLabel("Ready")
        self.status_bar.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)

        # Connection indicator
        self.connection_label = QLabel("● Disconnected")
        self.connection_label.setStyleSheet("color: red;")
        self.status_bar.addPermanentWidget(self.connection_label)

    def _connect_signals(self):
        """Connect application signals."""
        self.app.story_opened.connect(self._on_story_opened)
        self.app.story_closed.connect(self._on_story_closed)
        self.app.status_changed.connect(self.status_label.setText)
        self.app.error_occurred.connect(self._show_error)

    def _show_welcome(self):
        """Show welcome screen in chat view."""
        welcome_text = """
        <h1>Welcome to StoryWriter</h1>
        <p>An interactive storytelling application powered by local AI.</p>
        <h3>Getting Started:</h3>
        <ul>
            <li>Click <b>New Story</b> (Ctrl+N) to start a new adventure</li>
            <li>Click <b>Open Story</b> (Ctrl+O) to continue an existing story</li>
            <li>Configure your AI backends in <b>Tools → Settings</b></li>
        </ul>
        <h3>Quick Commands:</h3>
        <ul>
            <li><code>/look [target]</code> - Examine something</li>
            <li><code>/inventory</code> - Check your inventory</li>
            <li><code>/character [name]</code> - Recall info about an NPC</li>
            <li><code>/map [region]</code> - View location map</li>
            <li><code>/recall [query]</code> - Search story memory</li>
            <li><code>/image [prompt]</code> - Generate an image</li>
            <li><code>/retcon</code> - Undo last turn</li>
        </ul>
        """
        self.chat_view.set_html(welcome_text)

    def _new_story(self):
        """Show story creation wizard."""
        wizard = WizardWindow(self)
        if wizard.exec() == WizardWindow.DialogCode.Accepted:
            # Wizard returns story data
            story_data = wizard.get_story_data()
            self._create_story_from_wizard(story_data)

    def _create_story_from_wizard(self, story_data: dict):
        """Create story from wizard output."""
        # TODO: Send to backend API
        logger.info(f"Creating story from wizard: {story_data}")

    def _open_story(self):
        """Open story file dialog."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Story", str(self.app.data_dir / "stories"),
            "Story Files (*.story);;All Files (*)"
        )
        if file_path:
            self.open_story(file_path)

    def open_story(self, path: str):
        """Open a story file."""
        self.app.open_story(path)

    def _on_story_opened(self, story_id: str):
        """Handle story opened."""
        self.current_story_id = story_id
        self.chat_view.clear()
        self.status_panel.set_story(story_id)
        self.world_browser.set_story(story_id)
        self.image_gallery.set_story(story_id)

    def _on_story_closed(self):
        """Handle story closed."""
        self.current_story_id = None
        self.current_session_id = None
        self._show_welcome()
        self.status_panel.clear()
        self.world_browser.clear()
        self.image_gallery.clear()

    def _save_story(self):
        """Save current story."""
        if self.current_story_id:
            # TODO: Save to file
            self.status_label.setText("Story saved")
        else:
            self._save_story_as()

    def _save_story_as(self):
        """Save story as new file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Story", str(self.app.data_dir / "stories"),
            "Story Files (*.story);;All Files (*)"
        )
        if file_path:
            # TODO: Save to file
            self.status_label.setText(f"Saved to {Path(file_path).name}")

    def _export_story(self, format: str):
        """Export story to different format."""
        # TODO: Implement export
        QMessageBox.information(self, "Export", f"Export to {format.upper()} not yet implemented.")

    def _retcon(self):
        """Undo last turn."""
        # TODO: Implement retcon
        QMessageBox.information(self, "Retcon", "Retcon not yet implemented.")

    def _generate_image_dialog(self):
        """Show image generation dialog."""
        prompt, ok = QInputDialog.getMultiLineText(
            self, "Generate Image", "Enter image prompt:",
            "A fantasy landscape with ancient ruins, golden hour lighting"
        )
        if ok and prompt:
            self._generate_image(prompt)

    def _generate_image(self, prompt: str):
        """Generate an image."""
        # TODO: Send to backend
        self.status_label.setText("Generating image...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate

    def _show_settings(self):
        """Show settings dialog."""
        dialog = SettingsDialog(self)
        dialog.exec()

    def _show_about(self):
        """Show about dialog."""
        QMessageBox.about(self, "About StoryWriter",
            "StoryWriter 0.1.0\n\n"
            "Interactive storytelling with local AI.\n\n"
            "Built with PyQt6 and FastAPI."
        )

    def _show_error(self, message: str):
        """Show error message."""
        QMessageBox.critical(self, "Error", message)

    @pyqtSlot(str)
    def _on_choice_selected(self, choice_id: str):
        """Handle choice selection."""
        self.command_bar.set_text(f"/choice {choice_id}")
        self._on_text_submitted(f"/choice {choice_id}")

    @pyqtSlot(str)
    def _on_command_entered(self, command: str):
        """Handle slash command."""
        self._process_command(command)

    @pyqtSlot(str)
    def _on_text_submitted(self, text: str):
        """Handle text input."""
        if text.startswith("/"):
            self._process_command(text)
        else:
            self._send_player_input(text)

    def _process_command(self, command: str):
        """Process a slash command."""
        parts = command.split(maxsplit=1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        if cmd == "/look":
            target = args.strip()
            self.chat_view.append_system(f"You look at {target or 'around'}.")
            # TODO: Trigger image generation

        elif cmd == "/inventory":
            self.chat_view.append_system("Inventory: (empty)")

        elif cmd == "/character":
            name = args.strip()
            self.chat_view.append_system(f"Character info for {name}: Not yet implemented.")

        elif cmd == "/map":
            region = args.strip()
            self.chat_view.append_system(f"Map of {region or 'current area'}: Not yet implemented.")

        elif cmd == "/recall":
            query = args.strip()
            self.chat_view.append_system(f"Searching memory for: {query}")
            # TODO: Query vector store

        elif cmd == "/image":
            prompt = args.strip()
            if prompt:
                self._generate_image(prompt)
            else:
                self._generate_image_dialog()

        elif cmd == "/retcon":
            self._retcon()

        elif cmd == "/summarize":
            self.chat_view.append_system("Generating summary...")
            # TODO: Get summary from backend

        elif cmd == "/choice":
            choice_id = args.strip()
            self._send_player_input(f"[CHOICE: {choice_id}]")

        else:
            self.chat_view.append_system(f"Unknown command: {cmd}")

    def _send_player_input(self, text: str):
        """Send player input to backend."""
        if not self.current_story_id:
            self.chat_view.append_system("No story open. Create or open a story first.")
            return

        # Add to chat
        self.chat_view.append_user(text)

        # Clear choices
        self.choice_buttons.clear_choices()

        # Show typing indicator
        self.chat_view.show_typing_indicator()

        # TODO: Send to backend via WebSocket
        # For now, simulate response
        QTimer.singleShot(1000, self._simulate_response)

    def _simulate_response(self):
        """Simulate LLM response for testing."""
        self.chat_view.hide_typing_indicator()

        narration = "The wind howls through the ancient stones as you take your first steps into the unknown. The path ahead splits in three directions."
        self.chat_view.append_narration(narration)

        # Add choices
        self.choice_buttons.add_choice("choice_1", "Take the left path into the dark forest", "movement")
        self.choice_buttons.add_choice("choice_2", "Follow the middle road toward the distant mountains", "movement")
        self.choice_buttons.add_choice("choice_3", "Turn right toward the sound of running water", "movement")
        self.choice_buttons.add_choice("choice_4", "Stay and examine the standing stones", "investigation")

        # Simulate image generation
        self.image_gallery.add_image("img_test.png", "A dark forest path", "location_change")

    def closeEvent(self, event):
        """Handle window close."""
        if self.current_story_id:
            reply = QMessageBox.question(
                self, "Quit",
                "Save current story before quitting?",
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel
            )
            if reply == QMessageBox.StandardButton.Save:
                self._save_story()
                event.accept()
            elif reply == QMessageBox.StandardButton.Discard:
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()