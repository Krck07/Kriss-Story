"""StoryWriter Desktop - PyQt6 Application Entry Point."""

import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon

from desktop.app import StoryWriterApp
from desktop.windows.main_window import MainWindow


def main():
    """Main entry point."""
    # Enable high DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("StoryWriter")
    app.setApplicationVersion("0.1.0")
    app.setOrganizationName("StoryWriter")
    app.setOrganizationDomain("storywriter.local")

    # Load stylesheet
    style_path = Path(__file__).parent / "resources" / "styles.qss"
    if style_path.exists():
        with open(style_path, "r") as f:
            app.setStyleSheet(f.read())

    # Create main window
    window = MainWindow()
    window.show()

    # Check for command line arguments (story file to open)
    if len(sys.argv) > 1:
        story_path = sys.argv[1]
        if os.path.exists(story_path):
            QTimer.singleShot(100, lambda: window.open_story(story_path))

    sys.exit(app.exec())


if __name__ == "__main__":
    main()