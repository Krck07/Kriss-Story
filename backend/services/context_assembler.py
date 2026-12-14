"""Context Assembler - Builds optimal LLM context from world state and narrative memory."""

import logging
from typing import Any, Dict, List, Optional

from backend.config import get_settings
from backend.models.chat import ChatMessage
from backend.models.story import (
    EntityType, LLMResponse, ProseStyle, DialogueStyle,
    Pacing, Scene, WorldEntity
)
from backend.models.wizard import SystemPromptConfig
from backend.services.llm_service import get_llm_service
from backend.services.state_service import get_state_service

logger = logging.getLogger(__name__)


# System prompt templates
SYSTEM_PROMPT_TEMPLATE = """# ROLE
You are the Narrator for an interactive {{ genre }} story.

# WORLD AUTHORITY
{{ world_summary }}

# PROTAGONIST
{{ protagonist_summary }}

# CURRENT SITUATION
{{ scene_context }}

# STYLE DIRECTIVES
## Prose Style: {{ prose_style }}
{{ prose_style_guide }}

## Dialogue Style: {{ dialogue_style }}
{{ dialogue_style_guide }}

## Pacing: {{ pacing }}
{{ pacing_guide }}

# BOUNDARIES
{{ content_boundaries }}

# CUSTOM INSTRUCTIONS
{{ custom_instructions }}

# OUTPUT FORMAT
Respond with structured JSON only:
{
  "narration": "Third-person narrative prose describing what happens...",
  "dialogue": [
    {"speaker": "Character Name", "text": "Dialogue line"}
  ],
  "choices": [
    {"id": "choice_1", "text": "Description of action", "type": "action|dialogue|investigation|movement"}
  ],
  "world_updates": [
    {"type": "entity_create|entity_update|relationship_create|fact_establish", "data": {...}}
  ],
  "image_prompts": [
    {"trigger": "location_change|major_event|character_intro|player_request", "prompt": "detailed visual description", "aspect_ratio": "16:9"}
  ]
}"""


PROSE_STYLE_GUIDES = {
    ProseStyle.LITERARY: "Rich, evocative prose with metaphor and sensory detail. Show don't tell. Use varied sentence structure. Deep POV with internal monologue.",
    ProseStyle.CINEMATIC: "Visual, action-oriented. Scene-setting like a screenplay. Focus on what can be seen and heard. Present tense acceptable. Beat-driven pacing.",
    ProseStyle.CONVERSATIONAL: "Accessible, immediate. Second-person 'you' address creates immersion. Light description, focus on action and choice. Friendly narrator voice.",
    ProseStyle.MINIMALIST: "Sparse, Hemingway-esque. Focus on action and dialogue. Minimal adjectives. Short sentences. Subtext over exposition.",
    ProseStyle.ATMOSPHERIC: "Mood-focused. Environmental storytelling. Sensory immersion over plot. Weather, lighting, sound, smell. Slow reveal.",
}

DIALOGUE_STYLE_GUIDES = {
    DialogueStyle.REALISTIC: "Natural speech patterns, interruptions, subtext, contractions, incomplete sentences. Distinct character voices through vocabulary and rhythm.",
    DialogueStyle.STYLIZED: "Theatrical, distinct character voices, memorable lines. Rhetorical flourishes. Archetypal speech patterns.",
    DialogueStyle.MINIMAL: "Brief, functional. Dialogue as information delivery. No filler. Characters speak in fragments.",
    DialogueStyle.VERBOSE: "Elaborate speeches, rhetorical flourishes, in-character monologues. Characters explain thoughts fully.",
}

PACING_GUIDES = {
    Pacing.SLOW_BURN: "Take time with scenes. Detailed transitions. Internal reflection. Build tension gradually. Fewer choices per turn.",
    Pacing.BALANCED: "Mix of action and reflection. Standard scene length. 3-4 choices per turn. Natural rhythm.",
    Pacing.FAST: "Quick cuts. Action-focused. Minimal transitions. Immediate consequences. 2-3 high-impact choices.",
}


class ContextAssembler:
    """Assembles LLM context from structured state and narrative memory."""

    def __init__(self):
        self.settings = get_settings()
        self.state_service = get_state_service()
        self.llm_service = get_llm_service()

    def build_system_prompt(
        self,
        genre: str,
        system_config: SystemPromptConfig,
        world_summary: str,
        protagonist_summary: str,
        scene_context: str
    ) -> str:
        """Build the system prompt from template."""
        # Get style guides
        prose_guide = PROSE_STYLE_GUIDES.get(system_config.prose_style, "")
        dialogue_guide = DIALOGUE_STYLE_GUIDES.get(system_config.dialogue_style, "")
        pacing_guide = PACING_GUIDES.get(system_config.pacing, "")

        # Build content boundaries
        boundaries = []
        for category, level in system_config.content_boundaries.model_dump().items():
            if level != "none":
                boundaries.append(f"- {category.capitalize()}: {level}")
        boundaries_str = "\n".join(boundaries) if boundaries else "Standard content guidelines apply."

        # Custom instructions
        custom = system_config.custom_instructions.strip()
        if not custom:
            custom = "None."

        # Format template
        prompt = SYSTEM_PROMPT_TEMPLATE.replace("{{ genre }}", genre)
        prompt = prompt.replace("{{ world_summary }}", world_summary or "World details will be established during play.")
        prompt = prompt.replace("{{ protagonist_summary }}", protagonist_summary or "Protagonist details will be established during play.")
        prompt = prompt.replace("{{ scene_context }}", scene_context or "Scene beginning.")
        prompt = prompt.replace("{{ prose_style }}", system_config.prose_style.value)
        prompt = prompt.replace("{{ prose_style_guide }}", prose_guide)
        prompt = prompt.replace("{{ dialogue_style }}", system_config.dialogue_style.value)
        prompt = prompt.replace("{{ dialogue_style_guide }}", dialogue_guide)
        prompt = prompt.replace("{{ pacing }}", system_config.pacing.value)
        prompt = prompt.replace("{{ pacing_guide }}", pacing_guide)
        prompt = prompt.replace("{{ content_boundaries }}", boundaries_str)
        prompt = prompt.replace("{{ custom_instructions }}", custom)

        return prompt

    def build_scene_context(self, scene: Scene, entities: List[WorldEntity]) -> str:
        """Build scene context description."""
        parts = []

        if scene.description:
            parts.append(f"Location: {scene.description}")

        if scene.atmosphere:
            parts.append(f"Atmosphere: {scene.atmosphere}")

        if scene.time_of_day:
            parts.append(f"Time: {scene.time_of_day}")

        if scene.weather:
            parts.append(f"Weather: {scene.weather}")

        # Characters present
        char_names = []
        for entity in entities:
            if entity.id in scene.characters_present:
                char_names.append(entity.name)
        if char_names:
            parts.append(f"Characters present: {', '.join(char_names)}")

        return "\n".join(parts) if parts else "Scene starting."

    def build_world_summary(self, entities: List[WorldEntity], max_entities: int = 15) -> str:
        """Build a concise world summary from entities."""
        if not entities:
            return "No world entities established yet."

        # Group by type
        by_type: Dict[EntityType, List[WorldEntity]] = {}
        for entity in entities:
            by_type.setdefault(entity.type, []).append(entity)

        parts = []
        type_order = [EntityType.LOCATION, EntityType.CHARACTER, EntityType.FACTION, EntityType.ITEM, EntityType.EVENT, EntityType.CONCEPT]

        for etype in type_order:
            if etype not in by_type:
                continue
            entities_of_type = by_type[etype][:max_entities]
            parts.append(f"\n## {etype.value.capitalize()}s")
            for entity in entities_of_type:
                desc = entity.properties.get("description", "")
                aliases = f" (aka {', '.join(entity.aliases)})" if entity.aliases else ""
                parts.append(f"- **{entity.name}**{aliases}: {desc}")

        return "\n".join(parts)

    def build_protagonist_summary(self, protagonist: Optional[WorldEntity]) -> str:
        """Build protagonist summary."""
        if not protagonist:
            return "Protagonist not yet established."

        parts = [f"**Name:** {protagonist.name}"]
        for key, value in protagonist.properties.items():
            if key != "description":
                parts.append(f"**{key.capitalize()}:** {value}")
        if "description" in protagonist.properties:
            parts.append(f"**Description:** {protagonist.properties['description']}")

        return "\n".join(parts)

    def estimate_tokens(self, text: str) -> int:
        """Rough token estimation."""
        return len(text) // 4

    def truncate_to_token_limit(self, text: str, max_tokens: int) -> str:
        """Truncate text to fit within token limit."""
        estimated = self.estimate_tokens(text)
        if estimated <= max_tokens:
            return text
        # Truncate proportionally
        ratio = max_tokens / estimated
        new_length = int(len(text) * ratio * 0.95)  # Safety margin
        return text[:new_length] + "\n\n[...truncated...]"

    def assemble_messages(
        self,
        story_id: str,
        session_id: str,
        genre: str,
        system_config: SystemPromptConfig,
        current_scene: Scene,
        player_input: str,
        protagonist: Optional[WorldEntity] = None,
        max_context_tokens: int = 4000
    ) -> List[ChatMessage]:
        """Assemble complete message list for LLM."""

        # Get context from state service
        context_data = self.state_service.get_context_for_llm(
            story_id, session_id, current_scene, player_input, max_context_tokens
        )

        # Build components
        world_summary = self.build_world_summary(context_data["relevant_entities"])
        protagonist_summary = self.build_protagonist_summary(protagonist)
        scene_context = self.build_scene_context(current_scene, context_data["relevant_entities"])
        narrative_memory = context_data["narrative_memory"]

        # Combine scene context with narrative memory
        full_scene_context = scene_context
        if narrative_memory:
            full_scene_context += f"\n\nRecent narrative context:\n{narrative_memory}"

        # Build system prompt
        system_prompt = self.build_system_prompt(
            genre, system_config, world_summary, protagonist_summary, full_scene_context
        )

        # Estimate and truncate if needed
        system_tokens = self.estimate_tokens(system_prompt)
        available_for_history = max_context_tokens - system_tokens - 500  # Reserve for response

        # Build messages
        messages = [
            ChatMessage(role="system", content=system_prompt),
        ]

        # Add recent turns as conversation history (if we have them)
        # For now, just add the current player input
        messages.append(ChatMessage(role="user", content=player_input))

        return messages


# Singleton
_context_assembler: Optional[ContextAssembler] = None


def get_context_assembler() -> ContextAssembler:
    global _context_assembler
    if _context_assembler is None:
        _context_assembler = ContextAssembler()
    return _context_assembler