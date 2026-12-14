"""Play session API routes."""

import json
import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from backend.models.story import LLMResponse, Scene, Turn
from backend.services.llm_service import get_llm_service
from backend.services.state_service import get_state_service
from backend.services.context_assembler import get_context_assembler

logger = logging.getLogger(__name__)

router = APIRouter()


# Request/Response models
class StartSessionRequest(BaseModel):
    story_id: str


class StartSessionResponse(BaseModel):
    session_id: str
    scene: Scene
    opening_narration: str
    choices: List[dict]


class TurnRequest(BaseModel):
    player_input: str
    story_id: str
    session_id: str


class TurnResponse(BaseModel):
    turn_number: int
    llm_response: LLMResponse
    scene: Scene
    images_generated: List[str] = []


class CommandRequest(BaseModel):
    command: str
    args: dict = {}


@router.post("/{story_id}/session/start", response_model=StartSessionResponse)
async def start_session(story_id: UUID, request: StartSessionRequest):
    """Start a new play session."""
    state_service = get_state_service()
    context_assembler = get_context_assembler()
    llm_service = get_llm_service()

    # Create session in database
    session_id = state_service.sqlite.create_session(str(story_id))

    # Load story project (TODO: from file)
    # For now, create a default scene
    scene = Scene(
        description="You stand at the threshold of adventure.",
        atmosphere="Anticipation hangs in the air."
    )
    state_service.sqlite.save_scene(scene)

    # Generate opening narration
    system_config = _get_default_system_config()
    protagonist = _get_protagonist(state_service, story_id)

    messages = context_assembler.assemble_messages(
        story_id=str(story_id),
        session_id=session_id,
        genre="fantasy",
        system_config=system_config,
        current_scene=scene,
        player_input="[BEGIN STORY]",
        protagonist=protagonist,
    )

    # Get LLM response
    llm_response = await llm_service.chat_completion(messages=messages, stream=False)

    # Store in memory
    state_service.store_turn_memory(
        story_id=str(story_id),
        session_id=session_id,
        turn_number=0,
        player_input="[BEGIN STORY]",
        llm_response=llm_response.model_dump(mode="json"),
        scene=scene,
    )

    return StartSessionResponse(
        session_id=session_id,
        scene=scene,
        opening_narration=llm_response.narration,
        choices=[c.model_dump() for c in llm_response.choices],
    )


@router.post("/{story_id}/session/turn", response_model=TurnResponse)
async def play_turn(story_id: UUID, request: TurnRequest):
    """Process a player turn."""
    state_service = get_state_service()
    context_assembler = get_context_assembler()
    llm_service = get_llm_service()
    image_service = get_image_service()

    # Verify session belongs to story
    session = state_service.sqlite.get_session(request.session_id, str(story_id))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found for this story")

    # Load current scene
    # TODO: Get from session
    scene = Scene(description="Current scene")

    # Get system config from story
    system_config = _get_default_system_config()
    protagonist = _get_protagonist(state_service, story_id)

    # Assemble context
    messages = context_assembler.assemble_messages(
        story_id=str(story_id),
        session_id=request.session_id,
        genre="fantasy",
        system_config=system_config,
        current_scene=scene,
        player_input=request.player_input,
        protagonist=protagonist,
    )

    # Get LLM response
    llm_response = await llm_service.chat_completion(messages=messages, stream=False)

    # Apply world updates
    state_service.apply_world_updates(str(story_id), llm_response.world_updates)

    # Generate images if requested
    images_generated = []
    for img_prompt in llm_response.image_prompts:
        try:
            filename = await image_service.generate_image(img_prompt)
            images_generated.append(filename)
        except Exception as e:
            logger.error(f"Image generation failed: {e}")

    # Save turn to database (atomically allocates turn number)
    _, turn_number = state_service.sqlite.save_turn(
        request.session_id,
        request.player_input, llm_response.model_dump(mode="json"), images_generated
    )

    # Store turn in memory
    state_service.store_turn_memory(
        story_id=str(story_id),
        session_id=request.session_id,
        turn_number=turn_number,
        player_input=request.player_input,
        llm_response=llm_response.model_dump(mode="json"),
        scene=scene,
    )

    return TurnResponse(
        turn_number=turn_number,
        llm_response=llm_response,
        scene=scene,
        images_generated=images_generated,
    )


@router.get("/{story_id}/session/history")
async def get_session_history(story_id: UUID, session_id: str, limit: int = 50):
    """Get turn history for a session."""
    state_service = get_state_service()
    
    # Verify session belongs to story
    session = state_service.sqlite.get_session(session_id, str(story_id))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found for this story")
    
    turns = state_service.sqlite.get_turns(session_id, limit)
    return {"turns": turns}


@router.post("/{story_id}/session/command")
async def execute_command(story_id: UUID, session_id: str, request: CommandRequest):
    """Execute a special command."""
    state_service = get_state_service()
    
    # Verify session belongs to story
    session = state_service.sqlite.get_session(session_id, str(story_id))
    if not session:
        raise HTTPException(status_code=404, detail="Session not found for this story")

    if request.command == "look":
        target = request.args.get("target", "")
        # TODO: Implement look command
        return {"result": f"You look at {target or 'around'}. Nothing special noticed."}

    elif request.command == "inventory":
        # TODO: Get protagonist inventory
        return {"result": "Inventory: (empty)"}

    elif request.command == "character":
        name = request.args.get("name", "")
        # TODO: Search for character
        return {"result": f"No information on {name}."}

    elif request.command == "map":
        region = request.args.get("region", "")
        # TODO: Generate map
        return {"result": f"Map of {region or 'current area'} not available."}

    elif request.command == "recall":
        query = request.args.get("query", "")
        memories = state_service.vector.recall(str(story_id), query, k=5)
        return {
            "memories": [
                {"text": m.text, "type": m.metadata.type.value, "importance": m.metadata.importance}
                for m in memories
            ]
        }

    elif request.command == "summarize":
        summary = state_service.vector.get_summary_context(str(story_id), max_tokens=1000)
        return {"summary": summary}

    elif request.command == "retcon":
        # TODO: Implement undo
        return {"result": "Retcon not yet implemented."}

    else:
        raise HTTPException(status_code=400, detail=f"Unknown command: {request.command}")


def _get_default_system_config():
    from backend.models.wizard import SystemPromptConfig, ContentBoundariesConfig
    from backend.models.story import ProseStyle, DialogueStyle, Pacing
    return SystemPromptConfig(
        prose_style=ProseStyle.LITERARY,
        dialogue_style=DialogueStyle.REALISTIC,
        pacing=Pacing.BALANCED,
        content_boundaries=ContentBoundariesConfig(),
    )


def _get_protagonist(state_service, story_id: UUID):
    entities = state_service.sqlite.list_entities()
    for entity in entities:
        if entity.type.value == "character" and "protagonist" in entity.properties.get("archetype", "").lower():
            return entity
    return entities[0] if entities else None


# Import here to avoid circular dependency
from backend.services.image_service import get_image_service