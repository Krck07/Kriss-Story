"""StoryWriter Backend - FastAPI Application Entry Point."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.config import get_settings, get_data_dir
from backend.api.routes import stories, sessions, images, world, config as config_routes
from backend.api.websocket import router as ws_router


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("Starting StoryWriter backend...")
    settings = get_settings()
    data_dir = get_data_dir()
    logger.info(f"Data directory: {data_dir}")
    logger.info(f"LLM backend: {settings.llm.default_backend}")
    logger.info(f"Image provider: {settings.image.default_provider}")

    # Initialize services
    from backend.services.llm_service import LLMService
    from backend.services.image_service import ImageService
    from backend.services.state_service import StateService

    app.state.llm_service = LLMService()
    app.state.image_service = ImageService()
    app.state.state_service = StateService()

    logger.info("Services initialized")

    yield

    # Shutdown
    logger.info("Shutting down StoryWriter backend...")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="StoryWriter API",
        description="Interactive storytelling with local AI",
        version="0.1.0",
        lifespan=lifespan,
    )

    # CORS for web frontend
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://localhost:3000", "tauri://localhost"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # API routes
    app.include_router(stories.router, prefix="/api/stories", tags=["stories"])
    app.include_router(sessions.router, prefix="/api/stories", tags=["sessions"])
    app.include_router(images.router, prefix="/api/stories", tags=["images"])
    app.include_router(world.router, prefix="/api/stories", tags=["world"])
    app.include_router(config_routes.router, prefix="/api/config", tags=["config"])
    app.include_router(ws_router, tags=["websocket"])

    # Static files for generated images
    data_dir = get_data_dir()
    images_dir = data_dir / "images"
    images_dir.mkdir(exist_ok=True)
    app.mount("/images", StaticFiles(directory=str(images_dir)), name="images")

    @app.get("/health")
    async def health_check():
        return {"status": "ok", "version": "0.1.0"}

    @app.get("/")
    async def root():
        return {
            "name": "StoryWriter API",
            "version": "0.1.0",
            "docs": "/docs",
            "health": "/health"
        }

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    import os
    # Bind to localhost by default for security; override with HOST env var
    host = os.getenv("HOST", "127.0.0.1")
    uvicorn.run(
        "backend.main:app",
        host=host,
        port=8000,
        reload=True,
        log_level="info"
    )