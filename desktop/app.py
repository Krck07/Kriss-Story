"""StoryWriter Desktop Application Core."""

import logging
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal, QSettings
from PyQt6.QtWidgets import QApplication

from backend.config import get_settings, get_data_dir


class StoryWriterApp(QObject):
    """Core application logic for desktop."""

    # Signals
    story_opened = pyqtSignal(str)  # story_id
    story_closed = pyqtSignal()
    status_changed = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = get_settings()
        self.data_dir = get_data_dir()
        self.current_story_id: Optional[str] = None
        self.logger = logging.getLogger(__name__)

        # Load user preferences
        self.preferences = QSettings("StoryWriter", "StoryWriter")

    def get_preference(self, key: str, default=None):
        return self.preferences.value(key, default)

    def set_preference(self, key: str, value):
        self.preferences.setValue(key, value)

    def open_story(self, story_path: str) -> bool:
        """Open a story project."""
        try:
            # TODO: Load story from file
            self.current_story_id = story_path
            self.story_opened.emit(story_path)
            self.status_changed.emit(f"Opened: {Path(story_path).name}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to open story: {e}")
            self.error_occurred.emit(str(e))
            return False

    def close_story(self):
        """Close current story."""
        self.current_story_id = None
        self.story_closed.emit()
        self.status_changed.emit("No story open")

    def new_story(self):
        """Create a new story (show wizard)."""
        # TODO: Show wizard dialog
        pass


# Global app instance
_app_instance: Optional[StoryWriterApp] = None


def get_app() -> StoryWriterApp:
    global _app_instance
    if _app_instance is None:
        _app_instance = StoryWriterApp()
    return _app_instance