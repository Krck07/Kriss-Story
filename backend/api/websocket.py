"""WebSocket handler for streaming LLM responses."""

import json
import logging
from typing import Dict, Optional
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from pydantic import BaseModel

from backend.services.llm_service import get_llm_service
from backend.services.state_service import get_state_service
from backend.services.context_assembler import get_context_assembler
from backend.services.image_service import get_image_service
from backend.models.story import LLMResponse, Scene
from backend.models.chat import ChatMessage
from backend.models.wizard import SystemPromptConfig
from backend.models.story import ProseStyle, DialogueStyle, Pacing
from backend.models.wizard import ContentBoundariesConfig

logger = logging.getLogger(__name__)

router = APIRouter()


class ConnectionManager:
    """Manage active WebSocket connections."""

    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, session_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[session_id] = websocket
        logger.info(f"WebSocket connected: {session_id}")

    def disconnect(self, session_id: str):
        if session_id in self.active_connections:
            del self.active_connections[session_id]
            logger.info(f"WebSocket disconnected: {session_id}")

    async def send_json(self, session_id: str, data: dict):
        if session_id in self.active_connections:
            await self.active_connections[session_id].send_json(data)

    async def send_text(self, session_id: str, text: str):
        if session_id in self.active_connections:
            await self.active_connections[session_id].send_text(text)


manager = ConnectionManager()


class StreamTurnRequest(BaseModel):
    story_id: str
    session_id: str
    player_input: str


@router.websocket("/api/stories/{story_id}/session/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    story_id: UUID,
    session_id: str = Query(...),
):
    """WebSocket endpoint for streaming turns."""
    state_service = get_state_service()
    
    # Verify session belongs to story
    session = state_service.sqlite.get_session(session_id, str(story_id))
    if not session:
        await websocket.close(code=4004, reason="Session not found for this story")
        return
    
    # Validate Origin header for CSRF protection
    origin = websocket.headers.get("origin")
    allowed_origins = ["http://localhost:5173", "http://localhost:3000", "tauri://localhost"]
    if origin and origin not in allowed_origins:
        logger.warning(f"Rejected WebSocket connection from unauthorized origin: {origin}")
        await websocket.close(code=4003, reason="Origin not allowed")
        return
    
    await manager.connect(session_id, websocket)

    try:
        while True:
            # Receive message from client
            data = await websocket.receive_json()

            if data.get("type") == "turn":
                await handle_turn_stream(websocket, story_id, session_id, data)
            elif data.get("type") == "image":
                await handle_image_stream(websocket, story_id, session_id, data)
            elif data.get("type") == "command":
                await handle_command(websocket, story_id, session_id, data)
            else:
                await websocket.send_json({"type": "error", "message": "Unknown message type"})

    except WebSocketDisconnect:
        manager.disconnect(session_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(session_id)
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass


async def handle_turn_stream(
    websocket: WebSocket,
    story_id: UUID,
    session_id: str,
    data: dict,
):
    """Handle a streaming turn request."""
    player_input = data.get("player_input", "")

    # Send acknowledgment
    await websocket.send_json({"type": "turn_start", "player_input": player_input})

    try:
        # Get services
        state_service = get_state_service()
        context_assembler = get_context_assembler()
        llm_service = get_llm_service()
        image_service = get_image_service()

        # Load current scene (simplified)
        scene = Scene(description="Current scene")

        # Get system config
        system_config = SystemPromptConfig(
            prose_style=ProseStyle.LITERARY,
            dialogue_style=DialogueStyle.REALISTIC,
            pacing=Pacing.BALANCED,
            content_boundaries=ContentBoundariesConfig(),
        )

        # Get protagonist
        protagonist = _get_protagonist(state_service, story_id)

        # Assemble messages
        messages = context_assembler.assemble_messages(
            story_id=str(story_id),
            session_id=session_id,
            genre="fantasy",
            system_config=system_config,
            current_scene=scene,
            player_input=player_input,
            protagonist=protagonist,
        )

        # Stream LLM response
        full_response = ""
        async for chunk in llm_service.chat_completion(
            messages=messages,
            stream=True,
        ):
            full_response += chunk
            await websocket.send_json({
                "type": "turn_chunk",
                "content": chunk,
            })

        # Parse complete response
        try:
            llm_response = LLMResponse.model_validate_json(full_response)
        except Exception as e:
            logger.error(f"Failed to parse LLM response: {e}")
            llm_response = LLMResponse(narration=full_response)

        # Apply world updates
        state_service.apply_world_updates(str(story_id), llm_response.world_updates)

        # Generate images
        images_generated = []
        for img_prompt in llm_response.image_prompts:
            try:
                filename = await image_service.generate_image(img_prompt)
                images_generated.append(filename)
                await websocket.send_json({
                    "type": "image_generated",
                    "filename": filename,
                    "url": f"/images/{filename}",
                })
            except Exception as e:
                logger.error(f"Image generation failed: {e}")

        # Save turn (atomically allocates turn number)
        _, turn_number = state_service.sqlite.save_turn(
            session_id, player_input,
            llm_response.model_dump(mode="json"), images_generated
        )

        # Store in memory
        state_service.store_turn_memory(
            story_id=str(story_id),
            session_id=session_id,
            turn_number=turn_number,
            player_input=player_input,
            llm_response=llm_response.model_dump(mode="json"),
            scene=scene,
        )

        # Send completion
        await websocket.send_json({
            "type": "turn_complete",
            "turn_number": turn_number,
            "llm_response": llm_response.model_dump(mode="json"),
            "images_generated": images_generated,
        })

    except Exception as e:
        logger.error(f"Turn stream error: {e}")
        await websocket.send_json({"type": "error", "message": str(e)})


async def handle_image_stream(
    websocket: WebSocket,
    story_id: UUID,
    session_id: str,
    data: dict,
):
    """Handle image generation request."""
    from backend.models.story import ImagePrompt, ImageTrigger, AspectRatio

    image_service = get_image_service()

    prompt = ImagePrompt(
        trigger=ImageTrigger(data.get("trigger", "player_request")),
        prompt=data.get("prompt", ""),
        aspect_ratio=AspectRatio(data.get("aspect_ratio", "16:9")),
    )

    await websocket.send_json({"type": "image_start", "prompt": prompt.prompt})

    try:
        progress_data = {}

        async def progress_callback(progress):
            progress_data["current"] = progress
            await websocket.send_json({
                "type": "image_progress",
                "progress": progress.model_dump(),
            })

        filename = await image_service.generate_image(prompt, progress_callback=progress_callback)

        await websocket.send_json({
            "type": "image_complete",
            "filename": filename,
            "url": f"/images/{filename}",
        })

    except Exception as e:
        logger.error(f"Image stream error: {e}")
        await websocket.send_json({"type": "error", "message": str(e)})


async def handle_command(
    websocket: WebSocket,
    story_id: UUID,
    session_id: str,
    data: dict,
):
    """Handle special commands."""
    state_service = get_state_service()
    command = data.get("command", "")
    args = data.get("args", {})

    if command == "recall":
        query = args.get("query", "")
        memories = state_service.vector.recall(str(story_id), query, k=5)
        await websocket.send_json({
            "type": "command_result",
            "command": "recall",
            "memories": [
                {"text": m.text, "type": m.metadata.type.value, "importance": m.metadata.importance}
                for m in memories
            ],
        })

    elif command == "summarize":
        summary = state_service.vector.get_summary_context(str(story_id), max_tokens=1000)
        await websocket.send_json({
            "type": "command_result",
            "command": "summarize",
            "summary": summary,
        })

    else:
        await websocket.send_json({
            "type": "error",
            "message": f"Unknown command: {command}",
        })


def _get_protagonist(state_service, story_id: UUID):
    entities = state_service.sqlite.list_entities()
    for entity in entities:
        if entity.type.value == "character":
            return entity
    return None