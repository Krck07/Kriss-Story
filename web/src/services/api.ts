import axios, { AxiosInstance } from 'axios'

const API_BASE = '/api'

class ApiService {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE,
      headers: {
        'Content-Type': 'application/json',
      },
    })
  }

  // Stories
  async createStory(data: any) {
    const res = await this.client.post('/stories', data)
    return res.data
  }

  async listStories() {
    const res = await this.client.get('/stories')
    return res.data
  }

  async getStory(id: string) {
    const res = await this.client.get(`/stories/${id}`)
    return res.data
  }

  async getStoryFull(id: string) {
    const res = await this.client.get(`/stories/${id}/full`)
    return res.data
  }

  async updateStory(id: string, data: any) {
    const res = await this.client.put(`/stories/${id}`, data)
    return res.data
  }

  async deleteStory(id: string) {
    const res = await this.client.delete(`/stories/${id}`)
    return res.data
  }

  async exportStory(id: string, format: string) {
    const res = await this.client.post(`/stories/${id}/export`, null, { params: { format } })
    return res.data
  }

  // Sessions
  async startSession(storyId: string) {
    const res = await this.client.post(`/stories/${storyId}/session/start`, { story_id: storyId })
    return res.data
  }

  async playTurn(storyId: string, sessionId: string, playerInput: string) {
    const res = await this.client.post(`/stories/${storyId}/session/turn`, {
      story_id: storyId,
      session_id: sessionId,
      player_input: playerInput,
    })
    return res.data
  }

  async getHistory(storyId: string, sessionId: string, limit = 50) {
    const res = await this.client.get(`/stories/${storyId}/session/history`, { params: { session_id: sessionId, limit } })
    return res.data
  }

  async executeCommand(storyId: string, sessionId: string, command: string, args: any = {}) {
    const res = await this.client.post(`/stories/${storyId}/session/command`, { command, args })
    return res.data
  }

  // Images
  async generateImage(storyId: string, data: any) {
    const res = await this.client.post(`/stories/${storyId}/images/generate`, data)
    return res.data
  }

  async listImages(storyId: string, limit = 50) {
    const res = await this.client.get(`/stories/${storyId}/images`, { params: { limit } })
    return res.data
  }

  async deleteImage(storyId: string, filename: string) {
    const res = await this.client.delete(`/stories/${storyId}/images/${filename}`)
    return res.data
  }

  // World
  async listEntities(storyId: string, params?: { type?: string; limit?: number; search?: string }) {
    const res = await this.client.get(`/stories/${storyId}/world/entities`, { params })
    return res.data
  }

  async getEntity(storyId: string, entityId: string) {
    const res = await this.client.get(`/stories/${storyId}/world/entities/${entityId}`)
    return res.data
  }

  async listRelationships(storyId: string, entityId?: string) {
    const res = await this.client.get(`/stories/${storyId}/world/relationships`, { params: { entity_id: entityId } })
    return res.data
  }

  async getLocationDetail(storyId: string, locationId: string) {
    const res = await this.client.get(`/stories/${storyId}/world/location/${locationId}`)
    return res.data
  }

  async getTimeline(storyId: string, params?: { location_id?: string; limit?: number }) {
    const res = await this.client.get(`/stories/${storyId}/world/timeline`, { params })
    return res.data
  }

  async queryWorld(storyId: string, query: string) {
    const res = await this.client.post(`/stories/${storyId}/world/query`, { query })
    return res.data
  }

  // Config
  async getLlmBackends() {
    const res = await this.client.get('/config/llm-backends')
    return res.data
  }

  async getImageProviders() {
    const res = await this.client.get('/config/image-providers')
    return res.data
  }

  async updateLlmBackend(name: string, config: any) {
    const res = await this.client.put(`/config/llm-backends/${name}`, config)
    return res.data
  }

  async updateImageProvider(name: string, config: any) {
    const res = await this.client.put(`/config/image-providers/${name}`, config)
    return res.data
  }

  async getGenres() {
    const res = await this.client.get('/config/genres')
    return res.data
  }

  async getHealth() {
    const res = await this.client.get('/config/health')
    return res.data
  }
}

export const api = new ApiService()