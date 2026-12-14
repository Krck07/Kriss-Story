"""Story Creation Wizard Window."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QLabel, QPushButton, QLineEdit, QTextEdit, QComboBox,
    QSlider, QGroupBox, QFormLayout, QScrollArea,
    QWidget, QListWidget, QListWidgetItem, QMessageBox
)
from PyQt6.QtGui import QFont


class WizardWindow(QDialog):
    """Multi-step story creation wizard."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create New Story")
        self.resize(800, 600)
        self.setModal(True)

        self.current_step = 0
        self.steps = []
        self.data = {}

        self._setup_ui()
        self._create_steps()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Header
        header = QWidget()
        header.setStyleSheet("background: #2196F3; color: white; padding: 20px;")
        header_layout = QVBoxLayout(header)

        self.title_label = QLabel("Create New Story")
        self.title_label.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        header_layout.addWidget(self.title_label)

        self.subtitle_label = QLabel("Step 1 of 6: Concept & Genre")
        self.subtitle_label.setFont(QFont("Segoe UI", 11))
        header_layout.addWidget(self.subtitle_label)

        layout.addWidget(header)

        # Progress indicator
        self.progress_widget = QWidget()
        self.progress_layout = QHBoxLayout(self.progress_widget)
        self.progress_layout.setContentsMargins(20, 10, 20, 10)
        self.step_indicators = []
        for i in range(6):
            indicator = QLabel(f"● {i+1}")
            indicator.setAlignment(Qt.AlignmentFlag.AlignCenter)
            indicator.setStyleSheet("color: #BBB; font-size: 12px;")
            if i == 0:
                indicator.setStyleSheet("color: #2196F3; font-weight: bold; font-size: 12px;")
            self.step_indicators.append(indicator)
            self.progress_layout.addWidget(indicator)
        layout.addWidget(self.progress_widget)

        # Stacked widget for steps
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        # Navigation buttons
        nav = QWidget()
        nav_layout = QHBoxLayout(nav)
        nav_layout.setContentsMargins(20, 10, 20, 20)

        self.back_btn = QPushButton("← Back")
        self.back_btn.clicked.connect(self._go_back)
        self.back_btn.setEnabled(False)
        nav_layout.addWidget(self.back_btn)

        nav_layout.addStretch()

        self.next_btn = QPushButton("Next →")
        self.next_btn.clicked.connect(self._go_next)
        nav_layout.addWidget(self.next_btn)

        self.finish_btn = QPushButton("Create Story")
        self.finish_btn.clicked.connect(self._finish)
        self.finish_btn.hide()
        nav_layout.addWidget(self.finish_btn)

        layout.addWidget(nav)

    def _create_steps(self):
        """Create all wizard steps."""
        self.steps = [
            self._create_step_1_genre(),
            self._create_step_2_world(),
            self._create_step_3_protagonist(),
            self._create_step_4_seeds(),
            self._create_step_5_prompt(),
            self._create_step_6_review(),
        ]

        for step in self.steps:
            self.stack.addWidget(step)

    def _create_step_1_genre(self):
        """Step 1: Concept & Genre."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(20, 20, 20, 20)

        # Genre selection
        genre_group = QGroupBox("Genre")
        genre_layout = QFormLayout(genre_group)

        self.genre_combo = QComboBox()
        self.genre_combo.addItems(["Fantasy", "Sci-Fi", "Horror", "Mystery", "Romance", "Custom"])
        genre_layout.addRow("Genre:", self.genre_combo)

        # Tone sliders
        tone_group = QGroupBox("Tone")
        tone_layout = QFormLayout(tone_group)

        self.gritty_heroic = QSlider(Qt.Orientation.Horizontal)
        self.gritty_heroic.setRange(0, 100)
        self.gritty_heroic.setValue(30)
        tone_layout.addRow("Gritty ←→ Heroic:", self.gritty_heroic)

        self.serious_light = QSlider(Qt.Orientation.Horizontal)
        self.serious_light.setRange(0, 100)
        self.serious_light.setValue(40)
        tone_layout.addRow("Serious ←→ Lighthearted:", self.serious_light)

        layout.addWidget(genre_group)
        layout.addWidget(tone_group)

        # Premise
        premise_group = QGroupBox("Setting Premise")
        premise_layout = QVBoxLayout(premise_group)
        self.premise_edit = QTextEdit()
        self.premise_edit.setPlaceholderText("Describe your setting in 1-2 paragraphs...")
        self.premise_edit.setMaximumHeight(150)
        premise_layout.addWidget(self.premise_edit)
        layout.addWidget(premise_group)

        # Target length
        length_group = QGroupBox("Target Length")
        length_layout = QFormLayout(length_group)
        self.length_combo = QComboBox()
        self.length_combo.addItems(["Short Story", "Novella", "Campaign"])
        length_layout.addRow("Length:", self.length_combo)
        layout.addWidget(length_group)

        layout.addStretch()
        return widget

    def _create_step_2_world(self):
        """Step 2: World Foundation."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(20, 20, 20, 20)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content_layout = QVBoxLayout(content)

        # World name
        name_group = QGroupBox("World Name")
        name_layout = QFormLayout(name_group)
        self.world_name = QLineEdit()
        self.world_name.setPlaceholderText("Enter world name...")
        name_layout.addRow("Name:", self.world_name)
        content_layout.addWidget(name_group)

        # Cosmology
        cosmo_group = QGroupBox("Cosmology / Origin")
        cosmo_layout = QVBoxLayout(cosmo_group)
        self.cosmology = QTextEdit()
        self.cosmology.setPlaceholderText("How did the world come to be?")
        self.cosmology.setMaximumHeight(100)
        cosmo_layout.addWidget(self.cosmology)
        content_layout.addWidget(cosmo_group)

        # Magic/Tech system
        system_group = QGroupBox("Magic / Technology System")
        system_layout = QFormLayout(system_group)
        self.magic_system = QComboBox()
        self.magic_system.addItems(["Hard Magic", "Soft Magic", "No Magic", "Technology"])
        system_layout.addRow("System:", self.magic_system)

        self.tech_level = QComboBox()
        self.tech_level.addItems(["Stone Age", "Medieval", "Renaissance", "Industrial", "Modern", "Sci-Fi"])
        system_layout.addRow("Tech Level:", self.tech_level)
        content_layout.addWidget(system_group)

        # Factions (simplified)
        factions_group = QGroupBox("Key Factions")
        factions_layout = QVBoxLayout(factions_group)
        self.factions_list = QListWidget()
        self.factions_list.setMaximumHeight(150)
        factions_layout.addWidget(self.factions_list)

        faction_btns = QHBoxLayout()
        add_faction = QPushButton("Add Faction")
        add_faction.clicked.connect(lambda: self._add_list_item(self.factions_list, "New Faction"))
        remove_faction = QPushButton("Remove")
        remove_faction.clicked.connect(lambda: self._remove_list_item(self.factions_list))
        faction_btns.addWidget(add_faction)
        faction_btns.addWidget(remove_faction)
        faction_btns.addStretch()
        factions_layout.addLayout(faction_btns)
        content_layout.addWidget(factions_group)

        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)
        return widget

    def _create_step_3_protagonist(self):
        """Step 3: Protagonist & Party."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(20, 20, 20, 20)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content_layout = QVBoxLayout(content)

        # Protagonist
        proto_group = QGroupBox("Protagonist")
        proto_layout = QFormLayout(proto_group)

        self.proto_name = QLineEdit()
        proto_layout.addRow("Name:", self.proto_name)

        self.proto_archetype = QComboBox()
        self.proto_archetype.addItems([
            "Farm Boy", "Reluctant Hero", "Chosen One", "Grizzled Veteran",
            "Cunning Rogue", "Wise Mentor", "Custom"
        ])
        proto_layout.addRow("Archetype:", self.proto_archetype)

        self.proto_bg = QTextEdit()
        self.proto_bg.setPlaceholderText("Background story...")
        self.proto_bg.setMaximumHeight(80)
        proto_layout.addRow("Background:", self.proto_bg)

        self.proto_motivation = QLineEdit()
        self.proto_motivation.setPlaceholderText("What drives them?")
        proto_layout.addRow("Motivation:", self.proto_motivation)

        self.proto_flaw = QLineEdit()
        self.proto_flaw.setPlaceholderText("Their greatest flaw...")
        proto_layout.addRow("Flaw:", self.proto_flaw)

        self.proto_appearance = QLineEdit()
        self.proto_appearance.setPlaceholderText("Physical description...")
        proto_layout.addRow("Appearance:", self.proto_appearance)

        content_layout.addWidget(proto_group)

        # Companions
        comp_group = QGroupBox("Companions (0-3)")
        comp_layout = QVBoxLayout(comp_group)
        self.companions_list = QListWidget()
        self.companions_list.setMaximumHeight(150)
        comp_layout.addWidget(self.companions_list)

        comp_btns = QHBoxLayout()
        add_comp = QPushButton("Add Companion")
        add_comp.clicked.connect(lambda: self._add_list_item(self.companions_list, "New Companion"))
        remove_comp = QPushButton("Remove")
        remove_comp.clicked.connect(lambda: self._remove_list_item(self.companions_list))
        comp_btns.addWidget(add_comp)
        comp_btns.addWidget(remove_comp)
        comp_btns.addStretch()
        comp_layout.addLayout(comp_btns)
        content_layout.addWidget(comp_group)

        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)
        return widget

    def _create_step_4_seeds(self):
        """Step 4: Narrative Seeds."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(20, 20, 20, 20)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content_layout = QVBoxLayout(content)

        # Inciting incidents
        inciting_group = QGroupBox("Inciting Incidents (3-5)")
        inciting_layout = QVBoxLayout(inciting_group)
        self.inciting_list = QListWidget()
        self.inciting_list.setMaximumHeight(150)
        inciting_layout.addWidget(self.inciting_list)
        inc_btns = QHBoxLayout()
        add_inc = QPushButton("Add")
        add_inc.clicked.connect(lambda: self._add_list_item(self.inciting_list, "Inciting incident..."))
        rem_inc = QPushButton("Remove")
        rem_inc.clicked.connect(lambda: self._remove_list_item(self.inciting_list))
        inc_btns.addWidget(add_inc)
        inc_btns.addWidget(rem_inc)
        inc_btns.addStretch()
        inciting_layout.addLayout(inc_btns)
        content_layout.addWidget(inciting_group)

        # Long-term goals
        goals_group = QGroupBox("Long-term Goals (2-3)")
        goals_layout = QVBoxLayout(goals_group)
        self.goals_list = QListWidget()
        self.goals_list.setMaximumHeight(100)
        goals_layout.addWidget(self.goals_list)
        goals_btns = QHBoxLayout()
        add_goal = QPushButton("Add")
        add_goal.clicked.connect(lambda: self._add_list_item(self.goals_list, "Long-term goal..."))
        rem_goal = QPushButton("Remove")
        rem_goal.clicked.connect(lambda: self._remove_list_item(self.goals_list))
        goals_btns.addWidget(add_goal)
        goals_btns.addWidget(rem_goal)
        goals_btns.addStretch()
        goals_layout.addLayout(goals_btns)
        content_layout.addWidget(goals_group)

        # Antagonists
        antag_group = QGroupBox("Potential Antagonists (2-3)")
        antag_layout = QVBoxLayout(antag_group)
        self.antagonists_list = QListWidget()
        self.antagonists_list.setMaximumHeight(100)
        antag_layout.addWidget(self.antagonists_list)
        antag_btns = QHBoxLayout()
        add_ant = QPushButton("Add")
        add_ant.clicked.connect(lambda: self._add_list_item(self.antagonists_list, "Antagonist..."))
        rem_ant = QPushButton("Remove")
        rem_ant.clicked.connect(lambda: self._remove_list_item(self.antagonists_list))
        antag_btns.addWidget(add_ant)
        antag_btns.addWidget(rem_ant)
        antag_btns.addStretch()
        antag_layout.addLayout(antag_btns)
        content_layout.addWidget(antag_group)

        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)
        return widget

    def _create_step_5_prompt(self):
        """Step 5: System Prompt Configuration."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(20, 20, 20, 20)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content_layout = QVBoxLayout(content)

        # Prose style
        prose_group = QGroupBox("Prose Style")
        prose_layout = QFormLayout(prose_group)
        self.prose_combo = QComboBox()
        self.prose_combo.addItems([
            "Literary", "Cinematic", "Conversational", "Minimalist", "Atmospheric"
        ])
        prose_layout.addRow("Style:", self.prose_combo)
        content_layout.addWidget(prose_group)

        # Dialogue style
        dialogue_group = QGroupBox("Dialogue Style")
        dialogue_layout = QFormLayout(dialogue_group)
        self.dialogue_combo = QComboBox()
        self.dialogue_combo.addItems([
            "Realistic", "Stylized", "Minimal", "Verbose"
        ])
        dialogue_layout.addRow("Style:", self.dialogue_combo)
        content_layout.addWidget(dialogue_group)

        # Pacing
        pace_group = QGroupBox("Pacing")
        pace_layout = QFormLayout(pace_group)
        self.pacing_combo = QComboBox()
        self.pacing_combo.addItems(["Slow Burn", "Balanced", "Fast"])
        pace_layout.addRow("Pacing:", self.pacing_combo)
        content_layout.addWidget(pace_group)

        # Content boundaries
        bounds_group = QGroupBox("Content Boundaries")
        bounds_layout = QFormLayout(bounds_group)
        self.violence_combo = QComboBox()
        self.violence_combo.addItems(["None", "Mild", "Moderate", "Explicit"])
        self.violence_combo.setCurrentIndex(2)
        bounds_layout.addRow("Violence:", self.violence_combo)

        self.romance_combo = QComboBox()
        self.romance_combo.addItems(["None", "Mild", "Moderate", "Explicit"])
        self.romance_combo.setCurrentIndex(1)
        bounds_layout.addRow("Romance:", self.romance_combo)

        self.horror_combo = QComboBox()
        self.horror_combo.addItems(["None", "Mild", "Moderate", "Explicit"])
        self.horror_combo.setCurrentIndex(1)
        bounds_layout.addRow("Horror:", self.horror_combo)
        content_layout.addWidget(bounds_group)

        # Custom instructions
        custom_group = QGroupBox("Custom Instructions")
        custom_layout = QVBoxLayout(custom_group)
        self.custom_instructions = QTextEdit()
        self.custom_instructions.setPlaceholderText("Any special instructions for the narrator...")
        self.custom_instructions.setMaximumHeight(100)
        custom_layout.addWidget(self.custom_instructions)
        content_layout.addWidget(custom_group)

        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)
        return widget

    def _create_step_6_review(self):
        """Step 6: Review & Generate."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(20, 20, 20, 20)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content_layout = QVBoxLayout(content)

        self.review_text = QTextEdit()
        self.review_text.setReadOnly(True)
        self.review_text.setFont(QFont("Consolas", 11))
        content_layout.addWidget(self.review_text)

        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)
        return widget

    def _add_list_item(self, list_widget: QListWidget, text: str):
        item = QListWidgetItem(text)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
        list_widget.addItem(item)
        list_widget.setCurrentItem(item)

    def _remove_list_item(self, list_widget: QListWidget):
        current = list_widget.currentRow()
        if current >= 0:
            list_widget.takeItem(current)

    def _go_back(self):
        if self.current_step > 0:
            self.current_step -= 1
            self._update_step()

    def _go_next(self):
        if self._validate_current_step():
            if self.current_step < len(self.steps) - 1:
                self.current_step += 1
                self._update_step()
            elif self.current_step == len(self.steps) - 1:
                self._finish()

    def _update_step(self):
        self.stack.setCurrentIndex(self.current_step)
        self.subtitle_label.setText(f"Step {self.current_step + 1} of 6: {self._get_step_title()}")

        # Update progress indicators
        for i, indicator in enumerate(self.step_indicators):
            if i < self.current_step:
                indicator.setStyleSheet("color: #4CAF50; font-size: 12px;")
                indicator.setText(f"✓ {i+1}")
            elif i == self.current_step:
                indicator.setStyleSheet("color: #2196F3; font-weight: bold; font-size: 12px;")
                indicator.setText(f"● {i+1}")
            else:
                indicator.setStyleSheet("color: #BBB; font-size: 12px;")
                indicator.setText(f"● {i+1}")

        # Update buttons
        self.back_btn.setEnabled(self.current_step > 0)
        self.next_btn.setVisible(self.current_step < len(self.steps) - 1)
        self.finish_btn.setVisible(self.current_step == len(self.steps) - 1)

        # Update review on last step
        if self.current_step == len(self.steps) - 1:
            self._update_review()

    def _get_step_title(self) -> str:
        titles = [
            "Concept & Genre",
            "World Foundation",
            "Protagonist & Party",
            "Narrative Seeds",
            "System Prompt",
            "Review & Generate",
        ]
        return titles[self.current_step] if self.current_step < len(titles) else ""

    def _validate_current_step(self) -> bool:
        """Validate current step before proceeding."""
        if self.current_step == 0:
            if not self.premise_edit.toPlainText().strip():
                QMessageBox.warning(self, "Validation", "Please enter a setting premise.")
                return False
        return True

    def _update_review(self):
        """Update review summary."""
        review = []
        review.append(f"<b>Genre:</b> {self.genre_combo.currentText()}")
        review.append(f"<b>Tone:</b> Gritty/Heroic: {self.gritty_heroic.value()}, Serious/Light: {self.serious_light.value()}")
        review.append(f"<b>Premise:</b> {self.premise_edit.toPlainText()[:200]}...")
        review.append(f"<b>World:</b> {self.world_name.text()}")
        review.append(f"<b>Protagonist:</b> {self.proto_name.text()} ({self.proto_archetype.currentText()})")
        review.append(f"<b>Prose Style:</b> {self.prose_combo.currentText()}")
        review.append(f"<b>Dialogue:</b> {self.dialogue_combo.currentText()}")
        review.append(f"<b>Pacing:</b> {self.pacing_combo.currentText()}")

        self.review_text.setHtml("<br><br>".join(review))

    def _finish(self):
        """Finish wizard and collect data."""
        self.data = {
            "genre": self.genre_combo.currentText().lower(),
            "tone": {
                "gritty_heroic": self.gritty_heroic.value() / 100.0,
                "serious_lighthearted": self.serious_light.value() / 100.0,
            },
            "premise": self.premise_edit.toPlainText(),
            "target_length": self.length_combo.currentText().lower().replace(" ", "_"),
            "world": {
                "name": self.world_name.text(),
                "cosmology": self.cosmology.toPlainText(),
                "magic_system": self.magic_system.currentText().lower().replace(" ", "_"),
                "technology_level": self.tech_level.currentText().lower().replace(" ", "_"),
                "factions": [self.factions_list.item(i).text() for i in range(self.factions_list.count())],
            },
            "protagonist": {
                "name": self.proto_name.text(),
                "archetype": self.proto_archetype.currentText(),
                "background": self.proto_bg.toPlainText(),
                "motivation": self.proto_motivation.text(),
                "flaw": self.proto_flaw.text(),
                "appearance": self.proto_appearance.text(),
            },
            "companions": [self.companions_list.item(i).text() for i in range(self.companions_list.count())],
            "narrative_seeds": {
                "inciting_incidents": [self.inciting_list.item(i).text() for i in range(self.inciting_list.count())],
                "goals": [self.goals_list.item(i).text() for i in range(self.goals_list.count())],
                "antagonists": [self.antagonists_list.item(i).text() for i in range(self.antagonists_list.count())],
            },
            "system_prompt": {
                "prose_style": self.prose_combo.currentText().lower(),
                "dialogue_style": self.dialogue_combo.currentText().lower(),
                "pacing": self.pacing_combo.currentText().lower().replace(" ", "_"),
                "content_boundaries": {
                    "violence": self.violence_combo.currentText().lower(),
                    "romance": self.romance_combo.currentText().lower(),
                    "horror": self.horror_combo.currentText().lower(),
                },
                "custom_instructions": self.custom_instructions.toPlainText(),
            },
        }
        self.accept()

    def get_story_data(self) -> dict:
        """Get collected story data."""
        return self.data