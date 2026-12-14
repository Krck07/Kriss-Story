"""Core data models for StoryWriter."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class EntityType(str, Enum):
    """Types of world entities."""
    LOCATION = "location"
    CHARACTER = "character"
    ITEM = "item"
    FACTION = "faction"
    EVENT = "event"
    CONCEPT = "concept"


class RelationType(str, Enum):
    """Types of relationships between entities."""
    LOCATED_IN = "located_in"
    OWNS = "owns"
    KNOWS = "knows"
    ENEMY_OF = "enemy_of"
    ALLY_OF = "ally_of"
    PART_OF = "part_of"
    MEMBER_OF = "member_of"
    LEADER_OF = "leader_of"
    CREATED_BY = "created_by"
    CAUSED_BY = "caused_by"
    RELATED_TO = "related_to"


class MemoryType(str, Enum):
    """Types of narrative memories."""
    NARRATION = "narration"
    DIALOGUE = "dialogue"
    ACTION = "action"
    CHOICE = "choice"
    SYSTEM = "system"
    IMAGE_PROMPT = "image_prompt"


class ProseStyle(str, Enum):
    """Prose style options."""
    LITERARY = "literary"
    CINEMATIC = "cinematic"
    CONVERSATIONAL = "conversational"
    MINIMALIST = "minimalist"
    ATMOSPHERIC = "atmospheric"


class DialogueStyle(str, Enum):
    """Dialogue style options."""
    REALISTIC = "realistic"
    STYLIZED = "stylized"
    MINIMAL = "minimal"
    VERBOSE = "verbose"


class Pacing(str, Enum):
    """Pacing options."""
    SLOW_BURN = "slow_burn"
    BALANCED = "balanced"
    FAST = "fast"


class ContentBoundary(str, Enum):
    """Content boundary levels."""
    NONE = "none"
    MILD = "mild"
    MODERATE = "moderate"
    EXPLICIT = "explicit"


class ChoiceType(str, Enum):
    """Types of player choices."""
    ACTION = "action"
    DIALOGUE = "dialogue"
    INVESTIGATION = "investigation"
    MOVEMENT = "movement"
    INTERNAL = "internal"


class ImageTrigger(str, Enum):
    """Triggers for image generation."""
    LOCATION_CHANGE = "location_change"
    MAJOR_EVENT = "major_event"
    CHARACTER_INTRO = "character_intro"
    PLAYER_REQUEST = "player_request"
    SCENE_DESCRIPTION = "scene_description"


class AspectRatio(str, Enum):
    """Image aspect ratios."""
    LANDSCAPE = "16:9"
    PORTRAIT = "2:3"
    SQUARE = "1:1"
    MAP = "1:1"
    ULTRAWIDE = "21:9"


# Core Models

class Relationship(BaseModel):
    """Relationship between two entities."""
    source_id: UUID
    target_id: UUID
    type: RelationType
    properties: Dict[str, Any] = Field(default_factory=dict)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    established_at: datetime = Field(default_factory=datetime.utcnow)


class WorldEntity(BaseModel):
    """A world entity (location, character, item, etc.)."""
    id: UUID = Field(default_factory=uuid4)
    type: EntityType
    name: str
    aliases: List[str] = Field(default_factory=list)
    properties: Dict[str, Any] = Field(default_factory=dict)
    relationships: List[Relationship] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    source: str = "ai_generated"  # wizard, ai_generated, player_action


class MemoryMetadata(BaseModel):
    """Metadata for a narrative memory."""
    session_id: str
    scene_id: Optional[UUID] = None
    characters_present: List[UUID] = Field(default_factory=list)
    location_id: Optional[UUID] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    type: MemoryType
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    tags: List[str] = Field(default_factory=list)


class NarrativeMemory(BaseModel):
    """A narrative memory entry with embedding."""
    id: UUID = Field(default_factory=uuid4)
    text: str
    embedding: Optional[List[float]] = None
    metadata: MemoryMetadata


class Choice(BaseModel):
    """A player choice option."""
    id: str
    text: str
    type: ChoiceType = ChoiceType.ACTION
    required_entities: List[UUID] = Field(default_factory=list)  # Entities that must exist


class DialogueLine(BaseModel):
    """A line of dialogue."""
    speaker: str
    text: str
    speaker_id: Optional[UUID] = None


class WorldUpdate(BaseModel):
    """A world state update from the LLM."""
    type: Literal[
        "entity_create", "entity_update", "entity_delete",
        "relationship_create", "relationship_update", "relationship_delete",
        "fact_establish", "fact_retract"
    ]
    data: Dict[str, Any]


class ImagePrompt(BaseModel):
    """An image generation prompt from the LLM."""
    trigger: ImageTrigger
    prompt: str
    aspect_ratio: AspectRatio = AspectRatio.LANDSCAPE
    style_preset: Optional[str] = None
    negative_prompt: Optional[str] = None


class LLMResponse(BaseModel):
    """Structured response from the LLM."""
    narration: str
    dialogue: List[DialogueLine] = Field(default_factory=list)
    choices: List[Choice] = Field(default_factory=list)
    world_updates: List[WorldUpdate] = Field(default_factory=list)
    image_prompts: List[ImagePrompt] = Field(default_factory=list)


class Scene(BaseModel):
    """Current scene state."""
    id: UUID = Field(default_factory=uuid4)
    location_id: Optional[UUID] = None
    characters_present: List[UUID] = Field(default_factory=list)
    description: str = ""
    atmosphere: str = ""
    time_of_day: Optional[str] = None
    weather: Optional[str] = None


class Turn(BaseModel):
    """A single turn in the story."""
    turn_number: int
    player_input: str
    llm_response: LLMResponse
    images_generated: List[str] = Field(default_factory=list)  # Image filenames
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class StoryMetadata(BaseModel):
    """Story metadata."""
    title: str
    genre: str
    author: str = "Player"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    version: str = "1.0"


class StoryProject(BaseModel):
    """Complete story project."""
    id: UUID = Field(default_factory=uuid4)
    metadata: StoryMetadata
    wizard_state: Dict[str, Any] = Field(default_factory=dict)
    world_state: Dict[str, Any] = Field(default_factory=dict)  # Serialized entities
    narrative_memory: Dict[str, Any] = Field(default_factory=dict)  # ChromaDB collection ref
    session_log: List[Turn] = Field(default_factory=list)
    current_scene: Optional[Scene] = None