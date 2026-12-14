"""World state query API routes."""

import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from backend.models.story import EntityType, RelationType, WorldEntity, Relationship
from backend.services.state_service import get_state_service

logger = logging.getLogger(__name__)

router = APIRouter()


# Response models
class EntityResponse(BaseModel):
    id: UUID
    type: EntityType
    name: str
    aliases: List[str]
    properties: dict
    relationships: List[dict]
    created_at: str
    updated_at: str
    source: str


class RelationshipResponse(BaseModel):
    source_id: UUID
    target_id: UUID
    type: RelationType
    properties: dict
    confidence: float
    established_at: str


class LocationDetailResponse(BaseModel):
    location: EntityResponse
    entities: List[EntityResponse]
    relationships: List[RelationshipResponse]


class TimelineEvent(BaseModel):
    id: UUID
    name: str
    description: str
    timestamp: str
    location_id: Optional[UUID]
    characters: List[UUID]


@router.get("/{story_id}/world/entities", response_model=List[EntityResponse])
async def list_entities(
    story_id: UUID,
    entity_type: Optional[EntityType] = None,
    limit: int = Query(100, le=500),
    search: Optional[str] = None,
):
    """List world entities with optional filtering."""
    state_service = get_state_service()

    if search:
        entities = state_service.sqlite.search_entities(search, entity_type, limit)
    else:
        entities = state_service.sqlite.list_entities(entity_type, limit)

    return [_entity_to_response(e) for e in entities]


@router.get("/{story_id}/world/entities/{entity_id}", response_model=EntityResponse)
async def get_entity(story_id: UUID, entity_id: UUID):
    """Get detailed entity information."""
    state_service = get_state_service()
    entity = state_service.sqlite.get_entity(entity_id)
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")
    return _entity_to_response(entity)


@router.get("/{story_id}/world/relationships", response_model=List[RelationshipResponse])
async def list_relationships(
    story_id: UUID,
    entity_id: Optional[UUID] = None,
):
    """List relationships, optionally filtered by entity."""
    state_service = get_state_service()

    if entity_id:
        relationships = state_service.sqlite.get_relationships(entity_id)
    else:
        # Get all relationships (limited)
        entities = state_service.sqlite.list_entities(limit=100)
        relationships = []
        for entity in entities:
            relationships.extend(entity.relationships)
        # Deduplicate
        seen = set()
        unique = []
        for r in relationships:
            key = (r.source_id, r.target_id, r.type)
            if key not in seen:
                seen.add(key)
                unique.append(r)
        relationships = unique[:200]

    return [_relationship_to_response(r) for r in relationships]


@router.get("/{story_id}/world/location/{location_id}", response_model=LocationDetailResponse)
async def get_location_detail(story_id: UUID, location_id: UUID):
    """Get full location detail with entities and relationships."""
    state_service = get_state_service()

    location = state_service.sqlite.get_entity(location_id)
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")

    if location.type != EntityType.LOCATION:
        raise HTTPException(status_code=400, detail="Entity is not a location")

    entities = state_service.sqlite.get_entities_at_location(location_id)
    relationships = state_service.sqlite.get_relationships(location_id)

    return LocationDetailResponse(
        location=_entity_to_response(location),
        entities=[_entity_to_response(e) for e in entities],
        relationships=[_relationship_to_response(r) for r in relationships],
    )


@router.get("/{story_id}/world/timeline", response_model=List[TimelineEvent])
async def get_timeline(
    story_id: UUID,
    location_id: Optional[UUID] = None,
    limit: int = Query(50, le=200),
):
    """Get event timeline."""
    state_service = get_state_service()

    # Get event entities
    events = state_service.sqlite.list_entities(EntityType.EVENT, limit=limit)

    timeline = []
    for event in events:
        # Get location relationship
        loc_id = None
        for rel in event.relationships:
            if rel.type == RelationType.LOCATED_IN:
                loc_id = rel.target_id
                break

        if location_id and loc_id != location_id:
            continue

        timeline.append(TimelineEvent(
            id=event.id,
            name=event.name,
            description=event.properties.get("description", ""),
            timestamp=event.created_at.isoformat(),
            location_id=loc_id,
            characters=[],  # TODO: Get characters involved
        ))

    return timeline


@router.post("/{story_id}/world/query")
async def query_world(story_id: UUID, query: str):
    """Natural language query to world state."""
    state_service = get_state_service()

    # Simple keyword-based search for now
    # TODO: Implement proper NL to SQL
    entities = state_service.sqlite.search_entities(query, limit=20)

    return {
        "query": query,
        "results": [_entity_to_response(e) for e in entities],
        "count": len(entities),
    }


def _entity_to_response(entity: WorldEntity) -> EntityResponse:
    return EntityResponse(
        id=entity.id,
        type=entity.type,
        name=entity.name,
        aliases=entity.aliases,
        properties=entity.properties,
        relationships=[
            {
                "target_id": str(r.target_id),
                "type": r.type.value,
                "properties": r.properties,
            }
            for r in entity.relationships
        ],
        created_at=entity.created_at.isoformat(),
        updated_at=entity.updated_at.isoformat(),
        source=entity.source,
    )


def _relationship_to_response(rel: Relationship) -> RelationshipResponse:
    return RelationshipResponse(
        source_id=rel.source_id,
        target_id=rel.target_id,
        type=rel.type,
        properties=rel.properties,
        confidence=rel.confidence,
        established_at=rel.established_at.isoformat(),
    )