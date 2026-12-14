"""Story Creation Wizard models."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from backend.models.story import (
    EntityType, RelationType, ProseStyle, DialogueStyle,
    Pacing, ContentBoundary, AspectRatio
)


class GenreConfig(BaseModel):
    """Genre configuration."""
    name: str
    display_name: str
    description: str
    tone_sliders: Dict[str, float] = Field(default_factory=dict)  # e.g., "gritty_heroic": 0.5
    default_prose_style: ProseStyle = ProseStyle.LITERARY
    default_dialogue_style: DialogueStyle = DialogueStyle.REALISTIC
    default_pacing: Pacing = Pacing.BALANCED
    content_boundaries: Dict[str, ContentBoundary] = Field(default_factory=dict)
    archetypes: List[str] = Field(default_factory=list)
    setting_templates: List[str] = Field(default_factory=list)


class WorldConfig(BaseModel):
    """World foundation configuration."""
    name: str = ""
    cosmology: str = ""
    magic_system: str = ""  # hard, soft, none, tech
    technology_level: str = "medieval"  # stone_age, medieval, renaissance, industrial, modern, sci_fi
    key_factions: List[Dict[str, Any]] = Field(default_factory=list)
    geography: Dict[str, Any] = Field(default_factory=dict)  # regions, notable locations
    history_timeline: List[Dict[str, Any]] = Field(default_factory=list)


class CharacterConfig(BaseModel):
    """Character configuration."""
    name: str = ""
    archetype: str = ""
    background: str = ""
    motivation: str = ""
    flaw: str = ""
    appearance: str = ""
    starting_location_id: Optional[UUID] = None
    starting_items: List[str] = Field(default_factory=list)
    relationships: List[Dict[str, Any]] = Field(default_factory=list)


class NarrativeSeed(BaseModel):
    """Narrative seed for story hooks."""
    type: str  # inciting_incident, long_term_goal, antagonist, mystery_hook
    title: str
    description: str
    related_entities: List[UUID] = Field(default_factory=list)


class ContentBoundariesConfig(BaseModel):
    """Content boundaries configuration."""
    violence: ContentBoundary = ContentBoundary.MODERATE
    romance: ContentBoundary = ContentBoundary.MILD
    horror: ContentBoundary = ContentBoundary.MILD
    profanity: ContentBoundary = ContentBoundary.MILD
    substance_use: ContentBoundary = ContentBoundary.NONE
    sexual_content: ContentBoundary = ContentBoundary.NONE


class SystemPromptConfig(BaseModel):
    """System prompt configuration."""
    prose_style: ProseStyle = ProseStyle.LITERARY
    dialogue_style: DialogueStyle = DialogueStyle.REALISTIC
    pacing: Pacing = Pacing.BALANCED
    content_boundaries: ContentBoundariesConfig = Field(default_factory=ContentBoundariesConfig)
    custom_instructions: str = ""
    tense: str = "past"  # past, present
    perspective: str = "third_person"  # first_person, second_person, third_person


class WizardState(BaseModel):
    """Complete wizard state."""
    genre: GenreConfig
    world: WorldConfig
    protagonist: CharacterConfig
    companions: List[CharacterConfig] = Field(default_factory=list)
    narrative_seeds: List[NarrativeSeed] = Field(default_factory=list)
    system_prompt: SystemPromptConfig = Field(default_factory=SystemPromptConfig)
    target_length: str = "novella"  # short_story, novella, campaign
    current_step: int = 1
    completed_steps: List[int] = Field(default_factory=list)


class WizardStep(BaseModel):
    """A single wizard step."""
    step_number: int
    title: str
    description: str
    fields: List[Dict[str, Any]] = Field(default_factory=list)
    validation_rules: List[str] = Field(default_factory=list)
    llm_assisted_fields: List[str] = Field(default_factory=list)  # Fields that can be auto-generated


# Default genre configurations
DEFAULT_GENRES: Dict[str, GenreConfig] = {
    "fantasy": GenreConfig(
        name="fantasy",
        display_name="Fantasy",
        description="Magic, mythical creatures, and epic quests in imaginary worlds",
        tone_sliders={
            "gritty_heroic": 0.3,
            "serious_lighthearted": 0.4,
            "low_high_magic": 0.6,
        },
        archetypes=["farm_boy", "reluctant_hero", "chosen_one", "grizzled_veteran", "cunning_rogue", "wise_mentor"],
        setting_templates=["classic_high_fantasy", "dark_fantasy", "urban_fantasy", "fairy_tale", "sword_and_sorcery"],
    ),
    "sci_fi": GenreConfig(
        name="sci_fi",
        display_name="Science Fiction",
        description="Future technology, space exploration, and speculative science",
        tone_sliders={
            "gritty_heroic": 0.5,
            "serious_lighthearted": 0.6,
            "hard_soft_sci_fi": 0.5,
        },
        archetypes=["space_captain", "xenobiologist", "corporate_spy", "ai_consciousness", "genetic_engineer", "colonist"],
        setting_templates=["space_opera", "cyberpunk", "post_apocalyptic", "time_travel", "first_contact"],
    ),
    "horror": GenreConfig(
        name="horror",
        display_name="Horror",
        description="Fear, dread, and the unknown lurking in shadows",
        tone_sliders={
            "gritty_heroic": 0.8,
            "serious_lighthearted": 0.9,
            "psychological_supernatural": 0.5,
        },
        default_prose_style=ProseStyle.ATMOSPHERIC,
        archetypes=["skeptic", "believer", "survivor", "investigator", "cursed", "innocent"],
        setting_templates=["cosmic_horror", "supernatural", "slasher", "psychological", "body_horror"],
        content_boundaries={
            "violence": ContentBoundary.EXPLICIT,
            "horror": ContentBoundary.EXPLICIT,
        },
    ),
    "mystery": GenreConfig(
        name="mystery",
        display_name="Mystery",
        description="Puzzles, secrets, and the pursuit of truth",
        tone_sliders={
            "gritty_heroic": 0.4,
            "serious_lighthearted": 0.3,
            "cozy_noir": 0.5,
        },
        archetypes=["detective", "amateur_sleuth", "femme_fatal", "corrupt_official", "eccentric_genius", "witness"],
        setting_templates=["noir", "cozy", "police_procedural", "historical", "locked_room"],
    ),
    "romance": GenreConfig(
        name="romance",
        display_name="Romance",
        description="Love, relationships, and emotional journeys",
        tone_sliders={
            "gritty_heroic": 0.1,
            "serious_lighthearted": 0.3,
            "slow_burn_instant": 0.6,
        },
        default_prose_style=ProseStyle.CONVERSATIONAL,
        archetypes=["childhood_friends", "enemies_to_lovers", "fake_dating", "second_chance", "forbidden_love", "soulmates"],
        setting_templates=["contemporary", "historical", "paranormal", "rom_com", "dark_romance"],
        content_boundaries={
            "romance": ContentBoundary.MODERATE,
        },
    ),
    "custom": GenreConfig(
        name="custom",
        display_name="Custom",
        description="Create your own genre blend",
        tone_sliders={},
        archetypes=[],
        setting_templates=[],
    ),
}


# Wizard step definitions
WIZARD_STEPS: List[WizardStep] = [
    WizardStep(
        step_number=1,
        title="Concept & Genre",
        description="Choose your story's genre, tone, and core premise",
        fields=[
            {"name": "genre", "type": "select", "options": [g.name for g in DEFAULT_GENRES.values()], "required": True},
            {"name": "tone_sliders", "type": "sliders", "config_key": "tone_sliders"},
            {"name": "premise", "type": "textarea", "placeholder": "Describe your setting in 1-2 paragraphs...", "required": True},
            {"name": "target_length", "type": "select", "options": ["short_story", "novella", "campaign"]},
        ],
        llm_assisted_fields=["premise"],
    ),
    WizardStep(
        step_number=2,
        title="World Foundation",
        description="Build the world your story takes place in",
        fields=[
            {"name": "name", "type": "text", "label": "World Name"},
            {"name": "cosmology", "type": "textarea", "label": "Cosmology/Origin"},
            {"name": "magic_system", "type": "select", "options": ["hard", "soft", "none", "tech"], "label": "Magic/Tech System"},
            {"name": "technology_level", "type": "select", "options": ["stone_age", "medieval", "renaissance", "industrial", "modern", "sci_fi"]},
            {"name": "key_factions", "type": "faction_builder", "label": "Key Factions"},
            {"name": "geography", "type": "geography_builder", "label": "Geography"},
            {"name": "history_timeline", "type": "timeline_builder", "label": "History Timeline"},
        ],
        llm_assisted_fields=["cosmology", "key_factions", "geography", "history_timeline"],
    ),
    WizardStep(
        step_number=3,
        title="Protagonist & Party",
        description="Create your main character and starting companions",
        fields=[
            {"name": "protagonist", "type": "character_builder", "label": "Main Character"},
            {"name": "companions", "type": "character_builder", "label": "Companions", "max": 3},
            {"name": "starting_location", "type": "location_select", "label": "Starting Location"},
            {"name": "starting_equipment", "type": "item_selector", "label": "Starting Equipment"},
        ],
        llm_assisted_fields=["protagonist", "companions"],
    ),
    WizardStep(
        step_number=4,
        title="Narrative Seeds",
        description="Plant the seeds of your story's conflicts and mysteries",
        fields=[
            {"name": "inciting_incidents", "type": "seed_generator", "label": "Inciting Incidents", "count": 5},
            {"name": "long_term_goals", "type": "seed_generator", "label": "Long-term Goals", "count": 3},
            {"name": "antagonists", "type": "seed_generator", "label": "Potential Antagonists", "count": 3},
            {"name": "mystery_hooks", "type": "seed_generator", "label": "Mystery Hooks", "count": 4},
        ],
        llm_assisted_fields=["inciting_incidents", "long_term_goals", "antagonists", "mystery_hooks"],
    ),
    WizardStep(
        step_number=5,
        title="System Prompt Configuration",
        description="Configure how the AI narrates your story",
        fields=[
            {"name": "prose_style", "type": "select", "options": [s.value for s in ProseStyle]},
            {"name": "dialogue_style", "type": "select", "options": [s.value for s in DialogueStyle]},
            {"name": "pacing", "type": "select", "options": [s.value for s in Pacing]},
            {"name": "content_boundaries", "type": "boundary_sliders", "config_key": "content_boundaries"},
            {"name": "custom_instructions", "type": "textarea", "placeholder": "Any special instructions for the narrator..."},
            {"name": "tense", "type": "select", "options": ["past", "present"]},
            {"name": "perspective", "type": "select", "options": ["first_person", "second_person", "third_person"]},
        ],
    ),
    WizardStep(
        step_number=6,
        title="Review & Generate",
        description="Review your choices and generate the opening scene",
        fields=[
            {"name": "summary", "type": "review", "label": "Configuration Summary"},
            {"name": "estimated_tokens", "type": "display", "label": "Estimated Context Tokens"},
            {"name": "generate", "type": "action", "label": "Generate Opening Scene"},
        ],
    ),
]