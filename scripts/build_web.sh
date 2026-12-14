#!/bin/bash
# Build web application for production

set -e

PROJECT_ROOT="$(dirname "$0")/.."
WEB_DIR="$PROJECT_ROOT/web"
DIST_DIR="$PROJECT_ROOT/dist/web"

echo "=== Building Web Application ==="

cd "$WEB_DIR"

# Install dependencies if needed
if [ ! -d "node_modules" ]; then
    echo "Installing dependencies..."
    npm install
fi

# Run build
echo "Running Vite build..."
npm run build

# Copy to dist
echo "Copying to dist..."
rm -rf "$DIST_DIR"
mkdir -p "$DIST_DIR"
cp -r dist/* "$DIST_DIR/"

echo "=== Web build complete ==="
echo "Output: $DIST_DIR"