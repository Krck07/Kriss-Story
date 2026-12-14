"""Settings Dialog for StoryWriter Desktop."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget,
    QWidget, QFormLayout, QLineEdit, QComboBox,
    QPushButton, QLabel, QGroupBox, QCheckBox,
    QSpinBox, QDoubleSpinBox, QMessageBox
)
from PyQt6.QtGui import QFont

from backend.config import get_settings


class SettingsDialog(QDialog):
    """Application settings dialog."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.resize(600, 500)
        self.setModal(True)

        self.settings = get_settings()
        self._setup_ui()
        self._load_settings()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # Tabs
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # LLM Backends tab
        self.tabs.addTab(self._create_llm_tab(), "LLM Backends")

        # Image Providers tab
        self.tabs.addTab(self._create_image_tab(), "Image Providers")

        # Application tab
        self.tabs.addTab(self._create_app_tab(), "Application")

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.test_btn = QPushButton("Test Connection")
        self.test_btn.clicked.connect(self._test_connection)
        btn_layout.addWidget(self.test_btn)

        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self._save_settings)
        btn_layout.addWidget(self.save_btn)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)

    def _create_llm_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Default backend
        default_group = QGroupBox("Default Backend")
        default_layout = QFormLayout(default_group)
        self.default_backend = QComboBox()
        self.default_backend.addItems(["ollama", "lm_studio", "custom"])
        default_layout.addRow("Default:", self.default_backend)
        layout.addWidget(default_group)

        # Backend configurations
        backends_group = QGroupBox("Backend Configurations")
        backends_layout = QVBoxLayout(backends_group)

        self.backend_tabs = QTabWidget()
        backends_layout.addWidget(self.backend_tabs)

        # Ollama
        self.ollama_widget = self._create_backend_config("ollama")
        self.backend_tabs.addTab(self.ollama_widget, "Ollama")

        # LM Studio
        self.lm_studio_widget = self._create_backend_config("lm_studio")
        self.backend_tabs.addTab(self.lm_studio_widget, "LM Studio")

        # Custom
        self.custom_widget = self._create_backend_config("custom")
        self.backend_tabs.addTab(self.custom_widget, "Custom")

        layout.addWidget(backends_group)
        layout.addStretch()
        return widget

    def _create_backend_config(self, name: str):
        widget = QWidget()
        layout = QFormLayout(widget)

        base_url = QLineEdit()
        base_url.setPlaceholderText(f"http://localhost:11434/v1")
        setattr(self, f"{name}_base_url", base_url)
        layout.addRow("Base URL:", base_url)

        api_key = QLineEdit()
        api_key.setPlaceholderText("Optional API key")
        api_key.setEchoMode(QLineEdit.EchoMode.Password)
        setattr(self, f"{name}_api_key", api_key)
        layout.addRow("API Key:", api_key)

        default_model = QLineEdit()
        default_model.setPlaceholderText("e.g., llama3.1:8b")
        setattr(self, f"{name}_default_model", default_model)
        layout.addRow("Default Model:", default_model)

        timeout = QSpinBox()
        timeout.setRange(10, 600)
        timeout.setValue(120)
        timeout.setSuffix(" sec")
        setattr(self, f"{name}_timeout", timeout)
        layout.addRow("Timeout:", timeout)

        return widget

    def _create_image_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Default provider
        default_group = QGroupBox("Default Provider")
        default_layout = QFormLayout(default_group)
        self.default_provider = QComboBox()
        self.default_provider.addItems(["automatic1111", "comfyui", "local_sd"])
        default_layout.addRow("Default:", self.default_provider)
        layout.addWidget(default_group)

        # Provider configurations
        providers_group = QGroupBox("Provider Configurations")
        providers_layout = QVBoxLayout(providers_group)

        self.provider_tabs = QTabWidget()
        providers_layout.addWidget(self.provider_tabs)

        # Automatic1111
        a1111_widget = QWidget()
        a1111_layout = QFormLayout(a1111_widget)
        self.a1111_url = QLineEdit()
        self.a1111_url.setPlaceholderText("http://localhost:7860")
        a1111_layout.addRow("Base URL:", self.a1111_url)

        self.a1111_model = QLineEdit()
        self.a1111_model.setPlaceholderText("sd_xl_base_1.0")
        a1111_layout.addRow("Default Model:", self.a1111_model)

        self.a1111_timeout = QSpinBox()
        self.a1111_timeout.setRange(10, 600)
        self.a1111_timeout.setValue(300)
        self.a1111_timeout.setSuffix(" sec")
        a1111_layout.addRow("Timeout:", self.a1111_timeout)
        self.provider_tabs.addTab(a1111_widget, "Automatic1111")

        # ComfyUI
        comfy_widget = QWidget()
        comfy_layout = QFormLayout(comfy_widget)
        self.comfy_url = QLineEdit()
        self.comfy_url.setPlaceholderText("http://localhost:8188")
        comfy_layout.addRow("Base URL:", self.comfy_url)

        self.comfy_workflow = QLineEdit()
        self.comfy_workflow.setPlaceholderText("workflows/txt2img.json")
        comfy_layout.addRow("Workflow File:", self.comfy_workflow)

        self.comfy_timeout = QSpinBox()
        self.comfy_timeout.setRange(10, 600)
        self.comfy_timeout.setValue(300)
        self.comfy_timeout.setSuffix(" sec")
        comfy_layout.addRow("Timeout:", self.comfy_timeout)
        self.provider_tabs.addTab(comfy_widget, "ComfyUI")

        # Local SD
        local_widget = QWidget()
        local_layout = QFormLayout(local_widget)
        self.local_model_path = QLineEdit()
        self.local_model_path.setPlaceholderText("~/.storywriter/models/sdxl")
        local_layout.addRow("Model Path:", self.local_model_path)

        self.local_device = QComboBox()
        self.local_device.addItems(["cuda", "mps", "cpu"])
        local_layout.addRow("Device:", self.local_device)

        self.local_timeout = QSpinBox()
        self.local_timeout.setRange(10, 600)
        self.local_timeout.setValue(300)
        self.local_timeout.setSuffix(" sec")
        local_layout.addRow("Timeout:", self.local_timeout)
        self.provider_tabs.addTab(local_widget, "Local SD")

        layout.addWidget(providers_group)
        layout.addStretch()
        return widget

    def _create_app_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Data directory
        data_group = QGroupBox("Data")
        data_layout = QFormLayout(data_group)
        self.data_dir = QLineEdit()
        self.data_dir.setPlaceholderText("~/.storywriter")
        data_layout.addRow("Data Directory:", self.data_dir)
        layout.addWidget(data_group)

        # Logging
        log_group = QGroupBox("Logging")
        log_layout = QFormLayout(log_group)
        self.log_level = QComboBox()
        self.log_level.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        log_layout.addRow("Log Level:", self.log_level)
        layout.addWidget(log_group)

        # Auto-save
        autosave_group = QGroupBox("Auto-save")
        autosave_layout = QFormLayout(autosave_group)
        self.autosave_interval = QSpinBox()
        self.autosave_interval.setRange(10, 300)
        self.autosave_interval.setValue(30)
        self.autosave_interval.setSuffix(" sec")
        autosave_layout.addRow("Interval:", self.autosave_interval)
        layout.addWidget(autosave_group)

        # Context tokens
        context_group = QGroupBox("Context")
        context_layout = QFormLayout(context_group)
        self.max_tokens = QSpinBox()
        self.max_tokens.setRange(1024, 32768)
        self.max_tokens.setValue(8192)
        self.max_tokens.setSingleStep(1024)
        context_layout.addRow("Max Context Tokens:", self.max_tokens)
        layout.addWidget(context_group)

        layout.addStretch()
        return widget

    def _load_settings(self):
        """Load current settings into UI."""
        # LLM
        self.default_backend.setCurrentText(self.settings.llm.default_backend)

        for name in ["ollama", "lm_studio", "custom"]:
            config = self.settings.llm.backends.get(name)
            if config:
                getattr(self, f"{name}_base_url").setText(config.base_url)
                getattr(self, f"{name}_api_key").setText(config.api_key)
                getattr(self, f"{name}_default_model").setText(config.default_model)
                getattr(self, f"{name}_timeout").setValue(config.timeout)

        # Image
        self.default_provider.setCurrentText(self.settings.image.default_provider)

        a1111 = self.settings.image.providers.get("automatic1111")
        if a1111:
            self.a1111_url.setText(a1111.base_url)
            self.a1111_model.setText(a1111.default_model)
            self.a1111_timeout.setValue(a1111.timeout)

        comfy = self.settings.image.providers.get("comfyui")
        if comfy:
            self.comfy_url.setText(comfy.base_url)
            self.comfy_workflow.setText(comfy.workflow_file)
            self.comfy_timeout.setValue(comfy.timeout)

        local = self.settings.image.providers.get("local_sd")
        if local:
            self.local_model_path.setText(local.model_path)
            self.local_device.setCurrentText(local.device)
            self.local_timeout.setValue(local.timeout)

        # App
        self.data_dir.setText(self.settings.app.data_dir)
        self.log_level.setCurrentText(self.settings.app.log_level)
        self.autosave_interval.setValue(self.settings.app.auto_save_interval)
        self.max_tokens.setValue(self.settings.app.max_context_tokens)

    def _save_settings(self):
        """Save settings to user.yaml."""
        # TODO: Implement YAML saving
        QMessageBox.information(self, "Settings", "Settings saved (persistence not yet implemented).")
        self.accept()

    def _test_connection(self):
        """Test connection to selected backend."""
        # TODO: Implement connection testing
        QMessageBox.information(self, "Test", "Connection test not yet implemented.")