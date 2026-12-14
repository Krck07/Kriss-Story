"""Image Generation Service - Multi-provider support."""

import asyncio
import hashlib
import json
import logging
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional
from uuid import uuid4

import aiofiles
import httpx
from PIL import Image
from pydantic import BaseModel

from backend.config import get_settings, get_data_dir
from backend.models.story import AspectRatio, ImagePrompt, ImageTrigger

logger = logging.getLogger(__name__)


class GenerationProgress(BaseModel):
    """Progress of image generation."""
    stage: str  # queued, processing, saving, complete, error
    progress: float  # 0-1
    message: str = ""
    image_path: Optional[str] = None


class ImageProvider(ABC):
    """Abstract base class for image generation providers."""

    def __init__(self, base_url: str, timeout: int = 300):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=timeout)

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        negative_prompt: Optional[str] = None,
        width: int = 1024,
        height: int = 1024,
        model: Optional[str] = None,
        **kwargs
    ) -> bytes:
        """Generate an image and return raw bytes."""
        pass

    @abstractmethod
    async def get_models(self) -> List[str]:
        """Get available models."""
        pass

    @abstractmethod
    async def get_progress(self, task_id: str) -> GenerationProgress:
        """Get generation progress."""
        pass

    async def close(self):
        await self.client.aclose()


class Automatic1111Provider(ImageProvider):
    """Automatic1111 Stable Diffusion WebUI provider."""

    def __init__(self, base_url: str, default_model: str = "", timeout: int = 300):
        super().__init__(base_url, timeout)
        self.default_model = default_model

    async def generate(
        self,
        prompt: str,
        negative_prompt: Optional[str] = None,
        width: int = 1024,
        height: int = 1024,
        model: Optional[str] = None,
        steps: int = 20,
        cfg_scale: float = 7.0,
        sampler: str = "DPM++ 2M Karras",
        seed: int = -1,
        **kwargs
    ) -> bytes:
        payload = {
            "prompt": prompt,
            "negative_prompt": negative_prompt or "",
            "width": width,
            "height": height,
            "steps": steps,
            "cfg_scale": cfg_scale,
            "sampler_name": sampler,
            "seed": seed,
            "batch_size": 1,
            "n_iter": 1,
        }

        if model:
            # Switch model if needed
            await self._set_model(model)

        response = await self.client.post("/sdapi/v1/txt2img", json=payload)
        response.raise_for_status()
        data = response.json()

        # Decode base64 image
        import base64
        image_data = base64.b64decode(data["images"][0])
        return image_data

    async def _set_model(self, model: str):
        """Switch the active model."""
        try:
            await self.client.post("/sdapi/v1/options", json={"sd_model_checkpoint": model})
        except Exception as e:
            logger.warning(f"Failed to switch model: {e}")

    async def get_models(self) -> List[str]:
        try:
            response = await self.client.get("/sdapi/v1/sd-models")
            response.raise_for_status()
            return [m["model_name"] for m in response.json()]
        except Exception:
            return []

    async def get_progress(self, task_id: str) -> GenerationProgress:
        # A1111 doesn't have progress for txt2img via API easily
        return GenerationProgress(stage="processing", progress=0.5)


class ComfyUIProvider(ImageProvider):
    """ComfyUI provider."""

    def __init__(self, base_url: str, workflow_file: str = "", timeout: int = 300):
        super().__init__(base_url, timeout)
        self.workflow_file = workflow_file
        self._workflow: Optional[Dict] = None

    async def _load_workflow(self) -> Dict:
        if self._workflow is None and self.workflow_file:
            async with aiofiles.open(self.workflow_file, "r") as f:
                content = await f.read()
                self._workflow = json.loads(content)
        return self._workflow or {}

    async def generate(
        self,
        prompt: str,
        negative_prompt: Optional[str] = None,
        width: int = 1024,
        height: int = 1024,
        model: Optional[str] = None,
        seed: int = -1,
        **kwargs
    ) -> bytes:
        workflow = await self._load_workflow()
        if not workflow:
            raise ValueError("No workflow loaded")

        # Update workflow with prompt parameters
        # This is workflow-specific - user needs to configure node IDs
        prompt_id = str(uuid4())

        # Queue the prompt
        response = await self.client.post("/prompt", json={
            "prompt": workflow,
            "client_id": prompt_id,
        })
        response.raise_for_status()
        data = response.json()
        prompt_id = data.get("prompt_id", prompt_id)

        # Wait for completion (polling)
        return await self._wait_for_result(prompt_id)

    async def _wait_for_result(self, prompt_id: str, max_wait: int = 300) -> bytes:
        start_time = time.time()
        while time.time() - start_time < max_wait:
            # Check history
            response = await self.client.get(f"/history/{prompt_id}")
            if response.status_code == 200:
                history = response.json()
                if prompt_id in history:
                    outputs = history[prompt_id].get("outputs", {})
                    # Find image output
                    for node_id, output in outputs.items():
                        if "images" in output and output["images"]:
                            img_info = output["images"][0]
                            filename = img_info["filename"]
                            # Download image
                            img_response = await self.client.get(
                                f"/view?filename={filename}&subfolder={img_info.get('subfolder', '')}&type={img_info.get('type', 'output')}"
                            )
                            if img_response.status_code == 200:
                                return img_response.content
            await asyncio.sleep(1)
        raise TimeoutError("Image generation timed out")

    async def get_models(self) -> List[str]:
        # ComfyUI models are in the workflow
        return []

    async def get_progress(self, task_id: str) -> GenerationProgress:
        return GenerationProgress(stage="processing", progress=0.5)


class LocalSDProvider(ImageProvider):
    """Local Stable Diffusion via diffusers pipeline."""

    def __init__(self, model_path: str, device: str = "cuda", timeout: int = 300):
        # No HTTP client for local
        self.model_path = model_path
        self.device = device
        self._pipeline = None

    def _get_pipeline(self):
        if self._pipeline is None:
            try:
                from diffusers import StableDiffusionXLPipeline
                import torch

                self._pipeline = StableDiffusionXLPipeline.from_pretrained(
                    self.model_path,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                    use_safetensors=True,
                    variant="fp16" if self.device == "cuda" else None,
                )
                self._pipeline.to(self.device)
                if self.device == "cuda":
                    self._pipeline.enable_xformers_memory_efficient_attention()
            except ImportError:
                raise RuntimeError("diffusers not installed. Install with: pip install diffusers torch")
        return self._pipeline

    async def generate(
        self,
        prompt: str,
        negative_prompt: Optional[str] = None,
        width: int = 1024,
        height: int = 1024,
        model: Optional[str] = None,
        steps: int = 20,
        guidance_scale: float = 7.0,
        seed: int = -1,
        **kwargs
    ) -> bytes:
        import torch
        from io import BytesIO

        pipeline = self._get_pipeline()

        generator = torch.Generator(device=self.device)
        if seed != -1:
            generator.manual_seed(seed)

        # Run in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        image = await loop.run_in_executor(
            None,
            lambda: pipeline(
                prompt=prompt,
                negative_prompt=negative_prompt or "",
                width=width,
                height=height,
                num_inference_steps=steps,
                guidance_scale=guidance_scale,
                generator=generator,
            ).images[0]
        )

        # Convert to bytes
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

    async def get_models(self) -> List[str]:
        return [self.model_path]

    async def get_progress(self, task_id: str) -> GenerationProgress:
        return GenerationProgress(stage="processing", progress=0.5)

    async def close(self):
        if self._pipeline:
            del self._pipeline
            self._pipeline = None
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()


class ImageService:
    """Main image generation service."""

    def __init__(self):
        self.settings = get_settings()
        self.providers: Dict[str, ImageProvider] = {}
        self.data_dir = get_data_dir()
        self.images_dir = self.data_dir / "images"
        self.images_dir.mkdir(exist_ok=True)
        self._initialize_providers()

    def _initialize_providers(self):
        """Initialize configured providers."""
        for name, config in self.settings.image.providers.items():
            if name == "automatic1111" and config.base_url:
                self.providers[name] = Automatic1111Provider(
                    config.base_url,
                    config.default_model,
                    config.timeout
                )
            elif name == "comfyui" and config.base_url:
                self.providers[name] = ComfyUIProvider(
                    config.base_url,
                    config.workflow_file,
                    config.timeout
                )
            elif name == "local_sd" and config.model_path:
                self.providers[name] = LocalSDProvider(
                    config.model_path,
                    config.device,
                    config.timeout
                )

        logger.info(f"Initialized {len(self.providers)} image providers: {list(self.providers.keys())}")

    def get_provider(self, name: Optional[str] = None) -> ImageProvider:
        """Get a provider by name, or the default."""
        name = name or self.settings.image.default_provider
        if name not in self.providers:
            raise ValueError(f"Provider '{name}' not configured. Available: {list(self.providers.keys())}")
        return self.providers[name]

    def _get_aspect_dimensions(self, aspect: AspectRatio, base: int = 1024) -> tuple:
        """Get width/height for aspect ratio."""
        # Base dimension (the shorter side for landscape/portrait, or both for square)
        ratios = {
            AspectRatio.LANDSCAPE: (16, 9),
            AspectRatio.PORTRAIT: (9, 16),  # Inverted: height is longer
            AspectRatio.SQUARE: (1, 1),
            AspectRatio.MAP: (1, 1),
            AspectRatio.ULTRAWIDE: (21, 9),
        }
        w_ratio, h_ratio = ratios.get(aspect, (16, 9))
        # Scale to nearest multiple of 64
        width = round(base * w_ratio / h_ratio / 64) * 64
        height = base
        return width, height

    def _generate_filename(self, prompt: str, aspect: AspectRatio) -> str:
        """Generate content-addressable filename."""
        hash_input = f"{prompt}:{aspect.value}:{time.time()}".encode()
        hash_short = hashlib.sha256(hash_input).hexdigest()[:16]
        return f"img_{hash_short}.png"

    async def generate_image(
        self,
        prompt: ImagePrompt,
        provider_name: Optional[str] = None,
        progress_callback: Optional[callable] = None,
    ) -> str:
        """Generate an image and save to disk. Returns filename."""
        provider = self.get_provider(provider_name)

        # Enhance prompt
        enhanced_prompt = await self._enhance_prompt(prompt.prompt)

        # Get dimensions
        width, height = self._get_aspect_dimensions(prompt.aspect_ratio)

        if progress_callback:
            await progress_callback(GenerationProgress(stage="processing", progress=0.1, message="Generating..."))

        try:
            image_bytes = await provider.generate(
                prompt=enhanced_prompt,
                negative_prompt=prompt.negative_prompt,
                width=width,
                height=height,
            )

            if progress_callback:
                await progress_callback(GenerationProgress(stage="saving", progress=0.9, message="Saving..."))

            # Save image
            filename = self._generate_filename(enhanced_prompt, prompt.aspect_ratio)
            filepath = self.images_dir / filename

            async with aiofiles.open(filepath, "wb") as f:
                await f.write(image_bytes)

            # Generate thumbnail
            await self._generate_thumbnail(filepath)

            if progress_callback:
                await progress_callback(GenerationProgress(
                    stage="complete", progress=1.0, message="Done", image_path=filename
                ))

            return filename

        except Exception as e:
            logger.error(f"Image generation failed: {e}")
            if progress_callback:
                await progress_callback(GenerationProgress(
                    stage="error", progress=0.0, message=str(e)
                ))
            raise

    async def _enhance_prompt(self, prompt: str) -> str:
        """Enhance prompt using LLM (placeholder for now)."""
        # TODO: Use LLM service to enhance prompts based on style
        style_prefix = "masterpiece, best quality, highly detailed, "
        return style_prefix + prompt

    async def _generate_thumbnail(self, filepath: Path, size: tuple = (256, 256)):
        """Generate a thumbnail for the image."""
        try:
            loop = asyncio.get_event_loop()
            thumb_path = filepath.with_stem(filepath.stem + "_thumb")

            def create_thumb():
                with Image.open(filepath) as img:
                    img.thumbnail(size, Image.Resampling.LANCZOS)
                    img.save(thumb_path)

            await loop.run_in_executor(None, create_thumb)
        except Exception as e:
            logger.warning(f"Thumbnail generation failed: {e}")

    async def list_images(self, story_id: Optional[str] = None) -> List[Dict]:
        """List generated images with metadata."""
        # TODO: Query database for metadata and filter by story_id
        images = []
        for img_file in self.images_dir.glob("*.png"):
            if "_thumb" not in img_file.name:
                stat = img_file.stat()
                images.append({
                    "filename": img_file.name,
                    "url": f"/images/{img_file.name}",
                    "size": stat.st_size,
                    "created": stat.st_mtime,
                })
        return sorted(images, key=lambda x: x["created"], reverse=True)

    def _validate_image_filename(self, filename: str) -> Path:
        """Validate filename and return resolved path within images_dir."""
        # Reject absolute paths and path traversal attempts
        if Path(filename).is_absolute():
            raise ValueError("Absolute paths not allowed")
        if ".." in filename or "/" in filename or "\\" in filename:
            raise ValueError("Path traversal not allowed")
        # Only allow generated filename format (img_<hash>.png)
        if not filename.startswith("img_") or not filename.endswith(".png"):
            raise ValueError("Invalid image filename format")
        
        filepath = (self.images_dir / filename).resolve()
        images_dir_resolved = self.images_dir.resolve()
        
        # Ensure the resolved path is within images_dir
        if not str(filepath).startswith(str(images_dir_resolved)):
            raise ValueError("Path escapes image directory")
        
        return filepath

    async def get_image(self, filename: str) -> Path:
        """Get image file path."""
        filepath = self._validate_image_filename(filename)
        if not filepath.exists():
            raise FileNotFoundError(f"Image not found: {filename}")
        return filepath

    async def delete_image(self, filename: str) -> bool:
        """Delete an image and its thumbnail."""
        filepath = self._validate_image_filename(filename)
        thumb_path = self.images_dir / f"{filepath.stem}_thumb{filepath.suffix}"

        deleted = False
        if filepath.exists():
            filepath.unlink()
            deleted = True
        if thumb_path.exists():
            thumb_path.unlink()
        return deleted

    async def close(self):
        """Close all providers."""
        for provider in self.providers.values():
            await provider.close()


# Singleton
_image_service: Optional[ImageService] = None


def get_image_service() -> ImageService:
    global _image_service
    if _image_service is None:
        _image_service = ImageService()
    return _image_service