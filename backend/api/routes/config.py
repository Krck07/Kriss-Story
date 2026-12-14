"""Configuration API routes."""

import logging
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.config import get_settings
from backend.services.llm_service import get_llm_service
from backend.services.image_service import get_image_service

logger = logging.getLogger(__name__)

router = APIRouter()


class BackendConfigRequest(BaseModel):
    name: str
    base_url: str
    api_key: str = ""
    timeout: int = 120
    default_model: str = ""


class ProviderConfigRequest(BaseModel):
    name: str
    base_url: str = ""
    default_model: str = ""
    workflow_file: str = ""
    model_path: str = ""
    device: str = "cuda"
    timeout: int = 300


@router.get("/llm-backends")
async def list_llm_backends():
    """List available LLM backends and their models."""
    settings = get_settings()
    llm_service = get_llm_service()

    backends = {}
    for name, config in settings.llm.backends.items():
        backends[name] = {
            "configured": bool(config.base_url),
            "base_url": config.base_url,
            "default_model": config.default_model,
            "timeout": config.timeout,
        }

    # Get available models
    models = await llm_service.list_all_models()
    for name, model_list in models.items():
        if name in backends:
            backends[name]["models"] = [m.model_dump() for m in model_list]

    return {
        "default": settings.llm.default_backend,
        "backends": backends,
    }


@router.put("/llm-backends/{name}")
async def update_llm_backend(name: str, request: BackendConfigRequest):
    """Update LLM backend configuration."""
    # TODO: Persist to user.yaml
    # For now, just validate
    llm_service = get_llm_service()
    try:
        backend = llm_service.get_backend(name)
        models = await backend.list_models()
        return {"success": True, "models": [m.model_dump() for m in models]}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/image-providers")
async def list_image_providers():
    """List available image generation providers."""
    settings = get_settings()
    image_service = get_image_service()

    providers = {}
    for name, config in settings.image.providers.items():
        providers[name] = {
            "configured": bool(config.base_url or config.model_path),
            "base_url": config.base_url,
            "default_model": config.default_model,
            "timeout": config.timeout,
        }

    return {
        "default": settings.image.default_provider,
        "providers": providers,
    }


@router.put("/image-providers/{name}")
async def update_image_provider(name: str, request: ProviderConfigRequest):
    """Update image provider configuration."""
    # TODO: Persist to user.yaml
    image_service = get_image_service()
    try:
        provider = image_service.get_provider(name)
        models = await provider.get_models()
        return {"success": True, "models": models}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/genres")
async def list_genres():
    """List available genre templates."""
    from backend.models.wizard import DEFAULT_GENRES
    return {k: v.model_dump() for k, v in DEFAULT_GENRES.items()}


@router.get("/health")
async def health_check():
    """Check health of all configured services."""
    settings = get_settings()
    llm_service = get_llm_service()
    image_service = get_image_service()

    health = {
        "status": "ok",
        "llm_backends": {},
        "image_providers": {},
    }

    # Check LLM backends
    for name in settings.llm.backends:
        try:
            backend = llm_service.get_backend(name)
            models = await backend.list_models()
            health["llm_backends"][name] = {
                "status": "ok",
                "model_count": len(models),
            }
        except Exception as e:
            health["llm_backends"][name] = {
                "status": "error",
                "error": str(e),
            }

    # Check image providers
    for name in settings.image.providers:
        try:
            provider = image_service.get_provider(name)
            models = await provider.get_models()
            health["image_providers"][name] = {
                "status": "ok",
                "model_count": len(models),
            }
        except Exception as e:
            health["image_providers"][name] = {
                "status": "error",
                "error": str(e),
            }

    # Overall status
    llm_ok = any(b["status"] == "ok" for b in health["llm_backends"].values())
    img_ok = any(p["status"] == "ok" for p in health["image_providers"].values())

    if not llm_ok:
        health["status"] = "degraded"
        health["warning"] = "No LLM backends available"
    elif not img_ok:
        health["status"] = "degraded"
        health["warning"] = "No image providers available"

    return health