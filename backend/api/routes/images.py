"""Image generation API routes."""

import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from backend.models.story import AspectRatio, ImagePrompt, ImageTrigger
from backend.services.image_service import get_image_service, GenerationProgress

logger = logging.getLogger(__name__)

router = APIRouter()


# Request/Response models
class GenerateImageRequest(BaseModel):
    prompt: str
    trigger: ImageTrigger = ImageTrigger.PLAYER_REQUEST
    aspect_ratio: AspectRatio = AspectRatio.LANDSCAPE
    style_preset: Optional[str] = None
    negative_prompt: Optional[str] = None


class GenerateImageResponse(BaseModel):
    filename: str
    url: str


class ImageInfo(BaseModel):
    filename: str
    url: str
    size: int
    created: float


@router.post("/{story_id}/images/generate", response_model=GenerateImageResponse)
async def generate_image(story_id: UUID, request: GenerateImageRequest):
    """Generate an image."""
    image_service = get_image_service()

    prompt = ImagePrompt(
        trigger=request.trigger,
        prompt=request.prompt,
        aspect_ratio=request.aspect_ratio,
        style_preset=request.style_preset,
        negative_prompt=request.negative_prompt,
    )

    try:
        filename = await image_service.generate_image(prompt)
        return GenerateImageResponse(
            filename=filename,
            url=f"/images/{filename}"
        )
    except Exception as e:
        logger.error(f"Image generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{story_id}/images", response_model=List[ImageInfo])
async def list_images(story_id: UUID, limit: int = Query(50, le=200)):
    """List generated images for a story."""
    image_service = get_image_service()
    images = await image_service.list_images(str(story_id))
    return images[:limit]


@router.get("/{story_id}/images/{filename}")
async def get_image(story_id: UUID, filename: str):
    """Get an image file."""
    image_service = get_image_service()
    try:
        filepath = await image_service.get_image(filename)
        return FileResponse(filepath)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")


@router.delete("/{story_id}/images/{filename}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_image(story_id: UUID, filename: str):
    """Delete an image."""
    image_service = get_image_service()
    deleted = await image_service.delete_image(filename)
    if not deleted:
        raise HTTPException(status_code=404, detail="Image not found")


@router.get("/{story_id}/images/stream")
async def stream_image_generation(
    story_id: UUID,
    prompt: str,
    aspect_ratio: AspectRatio = AspectRatio.LANDSCAPE,
):
    """Stream image generation progress via SSE."""
    image_service = get_image_service()

    async def event_generator():
        progress_data = {}

        async def progress_callback(progress: GenerationProgress):
            progress_data["current"] = progress
            import json
            yield f"data: {json.dumps(progress.model_dump())}\n\n"

        img_prompt = ImagePrompt(
            trigger=ImageTrigger.PLAYER_REQUEST,
            prompt=prompt,
            aspect_ratio=aspect_ratio,
        )

        try:
            filename = await image_service.generate_image(img_prompt, progress_callback=progress_callback)
            yield f"data: {json.dumps({'stage': 'complete', 'filename': filename})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'stage': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")