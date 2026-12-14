#!/bin/bash
# Install all dependencies for StoryWriter

set -e

PROJECT_ROOT="$(dirname "$0")/.."

echo "=== Installing StoryWriter Dependencies ==="

# Backend dependencies
echo "Installing backend dependencies..."
cd "$PROJECT_ROOT/backend"
python -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Desktop dependencies
echo "Installing desktop dependencies..."
cd "$PROJECT_ROOT/desktop"
pip install -r requirements.txt

# Web dependencies
echo "Installing web dependencies..."
cd "$PROJECT_ROOT/web"
npm install

echo "=== All dependencies installed ==="
echo ""
echo "To start development:"
echo "  Backend:  cd $PROJECT_ROOT && source backend/venv/bin/activate && python -m backend.main"
echo "  Desktop:  cd $PROJECT_ROOT && python -m desktop.main"
echo "  Web:      cd $PROJECT_ROOT/web && npm run dev"
echo ""
echo "Or use Docker: docker-compose up -d"