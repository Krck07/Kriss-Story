#!/bin/bash
# Install all dependencies for StoryWriter

set -e

echo "=== Installing StoryWriter Dependencies ==="

# Backend dependencies
echo "Installing backend dependencies..."
cd "$(dirname "$0")/../backend"
python -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Desktop dependencies
echo "Installing desktop dependencies..."
cd "$(dirname "$0")/../desktop"
pip install -r requirements.txt

# Web dependencies
echo "Installing web dependencies..."
cd "$(dirname "$0")/../web"
npm install

echo "=== All dependencies installed ==="
echo ""
echo "To start development:"
echo "  Backend:  cd backend && source venv/bin/activate && python main.py"
echo "  Desktop:  cd desktop && python main.py"
echo "  Web:      cd web && npm run dev"
echo ""
echo "Or use Docker: docker-compose up -d"