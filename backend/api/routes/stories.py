"""Story management API routes."""

import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from backend.models.story import Scene, StoryMetadata, StoryProject, Turn
from backend.models.wizard import WizardState, WizardStep, WIZARD_STEPS, DEFAULT_GENRES
from backend.services.state_service import get_state_service

logger = logging.getLogger(__name__)

router = APIRouter()


# Request/Response models
class CreateStoryRequest(BaseModel):
    metadata: StoryMetadata
    wizard_state: WizardState


class StorySummary(BaseModel):
    id: UUID
    title: str
    genre: str
    author: str
    created_at: str
    updated_at: str
    turn_count: int = 0


class WizardStepsResponse(BaseModel):
    steps: List[WizardStep]
    genres: dict


@router.get("/wizard/config", response_model=WizardStepsResponse)
async def get_wizard_config():
    """Get wizard configuration (steps and genres)."""
    return WizardStepsResponse(
        steps=WIZARD_STEPS,
        genres={k: v.model_dump() for k, v in DEFAULT_GENRES.items()}
    )


@router.post("", response_model=StoryProject, status_code=status.HTTP_201_CREATED)
async def create_story(request: CreateStoryRequest):
    """Create a new story from wizard output."""
    state_service = get_state_service()

    # Create story project
    project = StoryProject(
        metadata=request.metadata,
        wizard_state=request.wizard_state.model_dump(),
    )

    # TODO: Save to file storage
    # For now, initialize world state in SQLite
    story_id = str(project.id)

    # Generate initial entities from wizard
    entities = _wizard_to_entities(request.wizard_state)
    state_service.create_story_world(story_id, entities)

    # Create initial scene
    starting_location = _get_starting_location(entities)
    if starting_location:
        project.current_scene = Scene(
            location_id=starting_location.id,
            characters_present=[e.id for e in entities if e.type.value == "character"][:3],
            description=starting_location.properties.get("description", ""),
            atmosphere="The beginning of an adventure.",
        )
        state_service.sqlite.save_scene(project.current_scene)

    logger.info(f"Created story: {project.metadata.title} ({story_id})")
    return project


@router.get("", response_model=List[StorySummary])
async def list_stories():
    """List all stories."""
    # TODO: Implement file-based listing
    return []


@router.get("/{story_id}", response_model=StorySummary)
async def get_story(story_id: UUID):
    """Get story summary."""
    # TODO: Implement
    raise HTTPException(status_code=404, detail="Story not found")


@router.get("/{story_id}/full", response_model=StoryProject)
async def get_story_full(story_id: UUID):
    """Get full story project."""
    # TODO: Implement
    raise HTTPException(status_code=404, detail="Story not found")


@router.put("/{story_id}", response_model=StoryProject)
async def update_story(story_id: UUID, project: StoryProject):
    """Update story metadata."""
    # TODO: Implement
    raise HTTPException(status_code=404, detail="Story not found")


@router.delete("/{story_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_story(story_id: UUID):
    """Delete a story."""
    # TODO: Implement
    pass


@router.post("/{story_id}/export")
async def export_story(story_id: UUID, format: str = Query("json", pattern="^(json|html|epub|pdf)$")):
    """Export story in various formats."""
    # TODO: Implement
    raise HTTPException(status_code=501, detail="Not implemented")


def _wizard_to_entities(wizard: WizardState) -> List:
    """Convert wizard state to initial world entities."""
    from backend.models.story import WorldEntity, EntityType, Relationship, RelationType
    from uuid import uuid4
    from datetime import datetime

    entities = []

    # World entity
    world = WorldEntity(
        type=EntityType.LOCATION,
        name=wizard.world.name or "The World",
        properties={
            "description": wizard.world.cosmology,
            "magic_system": wizard.world.magic_system,
            "technology_level": wizard.world.technology_level,
        },
        source="wizard"
    )
    entities.append(world)

    # Factions
    for i, faction_data in enumerate(wizard.world.key_factions):
        faction = WorldEntity(
            type=EntityType.FACTION,
            name=faction_data.get("name", f"Faction {i+1}"),
            properties={
                "description": faction_data.get("description", ""),
                "goals": faction_data.get("goals", ""),
                "relationship": faction_data.get("relationship", "neutral"),
            },
            source="wizard"
        )
        entities.append(faction)
        # Relationship to world
        world.relationships.append(Relationship(
            source_id=faction.id,
            target_id=world.id,
            type=RelationType.PART_OF,
        ))

    # Protagonist
    protagonist = WorldEntity(
        type=EntityType.CHARACTER,
        name=wizard.protagonist.name or "Protagonist",
        properties={
            "description": wizard.protagonist.background,
            "archetype": wizard.protagonist.archetype,
            "motivation": wizard.protagonist.motivation,
            "flaw": wizard.protagonist.flaw,
            "appearance": wizard.protagonist.appearance,
        },
        source="wizard"
    )
    entities.append(protagonist)
    # Relationship to world
    if wizard.protagonist.starting_location_id:
        protagonist.relationships.append(Relationship(
            source_id=protagonist.id,
            target_id=wizard.protagonist.starting_location_id,
            type=RelationType.LOCATED_IN,
        ))
    else:
        protagonist.relationships.append(Relationship(
            source_id=protagonist.id,
            target_id=world.id,
            type=RelationType.LOCATED_IN,
        ))

    # Companions
    for companion in wizard.companions:
        comp_entity = WorldEntity(
            type=EntityType.CHARACTER,
            name=companion.name,
            properties={
                "description": companion.background,
                "archetype": companion.archetype,
                "motivation": companion.motivation,
                "flaw": companion.flaw,
                "appearance": companion.appearance,
            },
            source="wizard"
        )
        entities.append(comp_entity)
        # Relationship to protagonist
        comp_entity.relationships.append(Relationship(
            source_id=comp_entity.id,
            target_id=protagonist.id,
            type=RelationType.KNOWS,
            properties={"relationship": "companion"}
        ))
        # Relationship to world
        comp_entity.relationships.append(Relationship(
            source_id=comp_entity.id,
            target_id=world.id,
            type=RelationType.LOCATED_IN,
        ))

    # Narrative seeds as concept entities
    for seed in wizard.narrative_seeds:
        seed_entity = WorldEntity(
            type=EntityType.CONCEPT,
            name=seed.title,
            properties={
                "description": seed.description,
                "seed_type": seed.type,
            },
            source="wizard"
        )
        entities.append(seed_entity)

    return entities


def _get_starting_location(entities: List) -> Optional[object]:
    """Find the starting location entity."""
    for entity in entities:
        if entity.type.value == "location":
            return entity
    return None