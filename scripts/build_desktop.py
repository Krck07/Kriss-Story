#!/usr/bin/env python3
"""Build desktop application with PyInstaller."""

import os
import sys
import subprocess
import shutil
from pathlib import Path


def build():
    project_root = Path(__file__).parent.parent
    desktop_dir = project_root / "desktop"
    dist_dir = project_root / "dist"
    
    # Clean previous builds
    for d in ["build", "dist", "__pycache__"]:
        path = desktop_dir / d
        if path.exists():
            shutil.rmtree(path)
    
    # PyInstaller command
    cmd = [
        "pyinstaller",
        "--name=StoryWriter",
        "--onefile",
        "--windowed",
        "--icon=resources/icon.ico",  # Will need to create
        "--add-data=resources:resources",
        "--hidden-import=PyQt6.QtCore",
        "--hidden-import=PyQt6.QtWidgets",
        "--hidden-import=PyQt6.QtGui",
        "--hidden-import=backend.services.llm_service",
        "--hidden-import=backend.services.image_service",
        "--hidden-import=backend.services.state_service",
        "--hidden-import=backend.services.context_assembler",
        "--hidden-import=chromadb",
        "--hidden-import=sqlalchemy",
        "main.py",
    ]
    
    # Run from desktop directory
    result = subprocess.run(cmd, cwd=desktop_dir)
    
    if result.returncode == 0:
        print("Build successful!")
        print(f"Executable: {dist_dir / 'StoryWriter'}")
    else:
        print("Build failed!")
        sys.exit(1)


if __name__ == "__main__":
    build()