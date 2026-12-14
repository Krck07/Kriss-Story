# StoryWriter

An interactive storytelling application powered by local AI. Create immersive stories with persistent world state, automatic image generation, and a hybrid memory system that remembers what matters.

## Features

- **Local AI Only**: Runs entirely on your machine with Ollama, LM Studio, or any OpenAI-compatible endpoint
- **Interactive Storytelling**: Natural language input with structured choices
- **Persistent World State**: Track entities, relationships, and narrative history
- **Automatic Image Generation**: Scene illustrations via Stable Diffusion (Automatic1111, ComfyUI) or local pipelines
- **Hybrid Memory System**: Structured facts + semantic narrative recall
- **Story Creation Wizard**: Guided setup for genre, world, characters, and narrator style
- **Dual Interface**: Native desktop app (PyQt6) and web app (React + Vite)
- **Export**: Save stories as HTML, EPUB, or PDF

## Architecture

```
┌─────────────────┐     ┌─────────────────┐
│   Desktop App   │     │    Web App      │
│    (PyQt6)      │     │  (React + TS)   │
└────────┬────────┘     └────────┬────────┘
         │                       │
         └───────────┬───────────┘
                     ▼
            ┌─────────────────┐
            │   FastAPI API   │
            │   (Python)      │
            └────────┬────────┘
         ┌────────────┼────────────┐
         ▼            ▼            ▼
    ┌────────┐  ┌──────────┐  ┌─────────┐
    │  LLM   │  │  Image   │  │ State   │
    │ Service│  │ Service  │  │ Service │
    └────────┘  └──────────┘  └─────────┘
         │            │            │
    ┌────┴────┐  ┌─────┴─────┐ ┌───┴────┐
    │ Ollama  │  │ Automatic │ │ SQLite │
    │ LM Studio│ │ 1111     │ │+Chroma │
    │ Custom  │  │ ComfyUI  │ │  DB    │
    └─────────┘  └──────────┘ └────────┘
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Ollama (for LLM) - `curl -fsSL https://ollama.ai/install.sh | sh`
- Automatic1111 or ComfyUI (for images) - optional

### Using Docker (Recommended)

```bash
# Start all services
docker-compose up -d

# Access web UI at http://localhost:5173
# API at http://localhost:8000
```

### Manual Setup

#### Backend

```bash
# Run from project root
python -m venv backend/venv
source backend/venv/bin/activate  # or backend\venv\Scripts\activate on Windows
pip install -r backend/requirements.txt
cp config/default.yaml config/user.yaml
# Edit user.yaml with your backend URLs
python -m backend.main
```

#### Desktop App

```bash
# Run from project root using backend venv
pip install -r desktop/requirements.txt
python -m desktop.main
```

#### Web App

```bash
cd web
npm install
npm run dev
```

## Configuration

Copy `config/default.yaml` to `config/user.yaml` and customize:

```yaml
llm:
  default_backend: "ollama"
  backends:
    ollama:
      base_url: "http://localhost:11434/v1"
      default_model: "llama3.1:8b"
    lm_studio:
      base_url: "http://localhost:1234/v1"

image:
  default_provider: "automatic1111"
  providers:
    automatic1111:
      base_url: "http://localhost:7860"
      default_model: "sd_xl_base_1.0"
    comfyui:
      base_url: "http://localhost:8188"
    local_sd:
      model_path: "~/.storywriter/models/sdxl"
      device: "cuda"
```

## Usage

1. **Create a Story**: Click "New Story" to launch the wizard
2. **Configure AI**: Go to Settings to set up your LLM and image backends
3. **Play**: Type actions naturally or use slash commands:
   - `/look [target]` - Examine something
   - `/inventory` - Check inventory
   - `/character [name]` - Recall NPC info
   - `/map [region]` - View location map
   - `/recall [query]` - Search story memory
   - `/image [prompt]` - Generate an image
   - `/retcon` - Undo last turn
4. **Explore**: Use the World Browser to see entities and relationships
5. **Gallery**: View generated images in the Image Gallery

## Project Structure

```
Kriss-Story/
├── config/                 # Configuration files
├── backend/                # FastAPI backend
│   ├── api/               # REST API routes
│   ├── services/          # Core services (LLM, Image, State)
│   ├── models/            # Pydantic models
│   └── storage/           # SQLite + ChromaDB
├── desktop/               # PyQt6 desktop app
│   ├── windows/           # Main windows
│   ├── widgets/           # Reusable widgets
│   └── workers/           # Background threads
├── web/                   # React web app
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── routes/        # Page routes
│   │   ├── hooks/         # Custom hooks
│   │   ├── services/      # API client
│   │   ├── store/         # Zustand state
│   │   └── types/         # TypeScript types
└── docker-compose.yml     # Docker deployment
```

## Development

### Running Tests

```bash
# Backend
cd backend && pytest

# Desktop
cd desktop && pytest

# Web
cd web && npm test
```

### Building

```bash
# Desktop (PyInstaller)
cd desktop && pyinstaller --onefile --windowed main.py

# Web
cd web && npm run build
```

## Roadmap

- [ ] Multiplayer support
- [ ] Voice integration (TTS/STT)
- [ ] Plugin system
- [ ] Character portraits with ControlNet
- [ ] Procedural map generation
- [ ] Timeline visualization
- [ ] LLM fine-tuning (LoRA)

## License

MIT License - see LICENSE file for details.