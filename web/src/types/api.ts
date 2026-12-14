// Shared TypeScript types for API communication

export interface UUID {
  value: string
}

export type EntityType = 'location' | 'character' | 'item' | 'faction' | 'event' | 'concept'
export type RelationType = 
  | 'located_in' 
  | 'owns' 
  | 'knows' 
  | 'enemy_of' 
  | 'ally_of' 
  | 'part_of' 
  | 'member_of' 
  | 'leader_of' 
  | 'created_by' 
  | 'caused_by' 
  | 'related_to'

export type MemoryType = 'narration' | 'dialogue' | 'action' | 'choice' | 'system' | 'image_prompt'
export type ProseStyle = 'literary' | 'cinematic' | 'conversational' | 'minimalist' | 'atmospheric'
export type DialogueStyle = 'realistic' | 'stylized' | 'minimal' | 'verbose'
export type Pacing = 'slow_burn' | 'balanced' | 'fast'
export type ContentBoundary = 'none' | 'mild' | 'moderate' | 'explicit'
export type ChoiceType = 'action' | 'dialogue' | 'investigation' | 'movement' | 'internal'
export type ImageTrigger = 'location_change' | 'major_event' | 'character_intro' | 'player_request' | 'scene_description'
export type AspectRatio = '16:9' | '2:3' | '1:1' | '21:9'

export interface WorldEntity {
  id: string
  type: EntityType
  name: string
  aliases: string[]
  properties: Record<string, any>
  relationships: Relationship[]
  created_at: string
  updated_at: string
  source: string
}

export interface Relationship {
  source_id: string
  target_id: string
  type: RelationType
  properties: Record<string, any>
  confidence: number
  established_at: string
}

export interface NarrativeMemory {
  id: string
  text: string
  embedding?: number[]
  metadata: MemoryMetadata
}

export interface MemoryMetadata {
  session_id: string
  scene_id?: string
  characters_present: string[]
  location_id?: string
  timestamp: string
  type: MemoryType
  importance: number
  tags: string[]
}

export interface Choice {
  id: string
  text: string
  type: ChoiceType
  required_entities?: string[]
}

export interface DialogueLine {
  speaker: string
  text: string
  speaker_id?: string
}

export interface WorldUpdate {
  type: 'entity_create' | 'entity_update' | 'entity_delete' | 
        'relationship_create' | 'relationship_update' | 'relationship_delete' |
        'fact_establish' | 'fact_retract'
  data: Record<string, any>
}

export interface ImagePrompt {
  trigger: ImageTrigger
  prompt: string
  aspect_ratio: AspectRatio
  style_preset?: string
  negative_prompt?: string
}

export interface LLMResponse {
  narration: string
  dialogue: DialogueLine[]
  choices: Choice[]
  world_updates: WorldUpdate[]
  image_prompts: ImagePrompt[]
}

export interface Scene {
  id: string
  location_id?: string
  characters_present: string[]
  description: string
  atmosphere: string
  time_of_day?: string
  weather?: string
}

export interface Turn {
  turn_number: number
  player_input: string
  llm_response: LLMResponse
  images_generated: string[]
  timestamp: string
}

export interface StoryMetadata {
  title: string
  genre: string
  author: string
  created_at: string
  updated_at: string
  version: string
}

export interface StoryProject {
  id: string
  metadata: StoryMetadata
  wizard_state: Record<string, any>
  world_state: Record<string, any>
  narrative_memory: Record<string, any>
  session_log: Turn[]
  current_scene?: Scene
}

// API Request/Response types
export interface CreateStoryRequest {
  metadata: StoryMetadata
  wizard_state: Record<string, any>
}

export interface StorySummary {
  id: string
  title: string
  genre: string
  author: string
  created_at: string
  updated_at: string
  turn_count: number
}

export interface StartSessionResponse {
  session_id: string
  scene: Scene
  opening_narration: string
  choices: Choice[]
}

export interface TurnResponse {
  turn_number: number
  llm_response: LLMResponse
  scene: Scene
  images_generated: string[]
}

export interface GenerateImageRequest {
  prompt: string
  trigger: ImageTrigger
  aspect_ratio: AspectRatio
  style_preset?: string
  negative_prompt?: string
}

export interface GenerateImageResponse {
  filename: string
  url: string
}

export interface ImageInfo {
  filename: string
  url: string
  size: number
  created: number
}

export interface GenerationProgress {
  stage: 'queued' | 'processing' | 'saving' | 'complete' | 'error'
  progress: number
  message: string
  image_path?: string
}

export interface BackendConfig {
  name: string
  base_url: string
  api_key: string
  timeout: number
  default_model: string
}

export interface ProviderConfig {
  name: string
  base_url: string
  default_model: string
  workflow_file: string
  model_path: string
  device: string
  timeout: number
}

export interface HealthStatus {
  status: 'ok' | 'degraded'
  llm_backends: Record<string, { status: string; model_count?: number; error?: string }>
  image_providers: Record<string, { status: string; model_count?: number; error?: string }>
  warning?: string
}