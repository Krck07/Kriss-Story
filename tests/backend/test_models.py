"""Tests for data models."""

import pytest
from uuid import uuid4

from backend.models.story import (
    EntityType, RelationType, MemoryType, ProseStyle, DialogueStyle,
    Pacing, ContentBoundary, ChoiceType, ImageTrigger, AspectRatio,
    WorldEntity, Relationship, NarrativeMemory, MemoryMetadata,
    Choice, DialogueLine, WorldUpdate, ImagePrompt, LLMResponse, Scene, Turn
)
from backend.models.wizard import GenreConfig, WorldConfig, CharacterConfig, NarrativeSeed, SystemPromptConfig


def test_entity_types():
    """Test entity type enum."""
    assert EntityType.LOCATION.value == "location"
    assert EntityType.CHARACTER.value == "character"
    assert EntityType.ITEM.value == "item"
    assert EntityType.FACTION.value == "faction"
    assert EntityType.EVENT.value == "event"
    assert EntityType.CONCEPT.value == "concept"


def test_relation_types():
    """Test relation type enum."""
    assert RelationType.LOCATED_IN.value == "located_in"
    assert RelationType.OWNS.value == "owns"
    assert RelationType.KNOWS.value == "knows"


def test_world_entity():
    """Test WorldEntity model."""
    entity = WorldEntity(
        type=EntityType.LOCATION,
        name="Test Location",
        properties={"description": "A test location"},
    )
    assert entity.type == EntityType.LOCATION
    assert entity.name == "Test Location"
    assert entity.properties["description"] == "A test location"
    assert len(entity.aliases) == 0
    assert len(entity.relationships) == 0


def test_relationship():
    """Test Relationship model."""
    source_id = uuid4()
    target_id = uuid4()
    rel = Relationship(
        source_id=source_id,
        target_id=target_id,
        type=RelationType.LOCATED_IN,
        properties={"since": "2024-01-01"},
        confidence=0.9,
    )
    assert rel.source_id == source_id
    assert rel.target_id == target_id
    assert rel.type == RelationType.LOCATED_IN
    assert rel.confidence == 0.9


def test_narrative_memory():
    """Test NarrativeMemory model."""
    memory = NarrativeMemory(
        text="The hero entered the dungeon.",
        metadata=MemoryMetadata(
            session_id="test-session",
            type=MemoryType.NARRATION,
            importance=0.8,
        )
    )
    assert memory.text == "The hero entered the dungeon."
    assert memory.metadata.type == MemoryType.NARRATION
    assert memory.metadata.importance == 0.8


def test_llm_response():
    """Test LLMResponse model."""
    response = LLMResponse(
        narration="You enter the dark cave.",
        dialogue=[
            DialogueLine(speaker="Guide", text="Be careful!"),
        ],
        choices=[
            Choice(id="choice_1", text="Light a torch", type=ChoiceType.ACTION),
            Choice(id="choice_2", text="Proceed in darkness", type=ChoiceType.MOVEMENT),
        ],
        world_updates=[
            WorldUpdate(type="fact_establish", data={"fact": "Cave is dark", "confidence": 1.0}),
        ],
        image_prompts=[
            ImagePrompt(
                trigger=ImageTrigger.LOCATION_CHANGE,
                prompt="Dark cave entrance with glowing fungi",
                aspect_ratio=AspectRatio.LANDSCAPE,
            ),
        ],
    )
    assert response.narration == "You enter the dark cave."
    assert len(response.dialogue) == 1
    assert len(response.choices) == 2
    assert len(response.world_updates) == 1
    assert len(response.image_prompts) == 1


def test_wizard_models():
    """Test wizard models."""
    genre = GenreConfig(
        name="fantasy",
        display_name="Fantasy",
        description="Magic and adventure",
        tone_sliders={"gritty_heroic": 0.3},
    )
    assert genre.name == "fantasy"
    assert genre.tone_sliders["gritty_heroic"] == 0.3

    world = WorldConfig(
        name="Test World",
        magic_system="soft",
        technology_level="medieval",
    )
    assert world.magic_system == "soft"

    character = CharacterConfig(
        name="Hero",
        archetype="chosen_one",
        background="Farm boy",
        motivation="Save the world",
        flaw="Overconfident",
    )
    assert character.archetype == "chosen_one"

    seed = NarrativeSeed(
        type="inciting_incident",
        title="The Call",
        description="A messenger arrives",
    )
    assert seed.type == "inciting_incident"

    prompt = SystemPromptConfig(
        prose_style=ProseStyle.LITERARY,
        dialogue_style=DialogueStyle.REALISTIC,
        pacing=Pacing.BALANCED,
    )
    assert prompt.prose_style == ProseStyle.LITERARY