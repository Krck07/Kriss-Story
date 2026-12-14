"""LLM Worker - Background thread for LLM streaming."""

from PyQt6.QtCore import QThread, pyqtSignal
from typing import List, Dict, Any


class LLMWorker(QThread):
    """Worker thread for LLM chat completion with streaming."""

    chunk_received = pyqtSignal(str)
    finished = pyqtSignal(dict)  # Full response
    error = pyqtSignal(str)

    def __init__(self, messages: List[Dict], backend: str = "ollama", model: str = None):
        super().__init__()
        self.messages = messages
        self.backend = backend
        self.model = model

    def run(self):
        """Run the LLM request."""
        try:
            # TODO: Implement actual LLM call
            # This is a placeholder that simulates streaming
            import time

            response = {
                "narration": "The wind howls through the ancient stones as you take your first steps into the unknown.",
                "dialogue": [],
                "choices": [
                    {"id": "choice_1", "text": "Take the left path", "type": "movement"},
                    {"id": "choice_2", "text": "Follow the middle road", "type": "movement"},
                ],
                "world_updates": [],
                "image_prompts": [],
            }

            # Simulate streaming
            text = response["narration"]
            for i in range(0, len(text), 3):
                chunk = text[i:i+3]
                self.chunk_received.emit(chunk)
                time.sleep(0.02)

            self.finished.emit(response)

        except Exception as e:
            self.error.emit(str(e))