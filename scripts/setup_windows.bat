@echo off
REM StoryWriter Windows Setup Script (Batch version)
REM Run as Administrator for best results

setlocal enabledelayedexpansion

set PROJECT_ROOT=%~dp0..
set BACKEND_DIR=%PROJECT_ROOT%\backend
set DESKTOP_DIR=%PROJECT_ROOT%\desktop
set WEB_DIR=%PROJECT_ROOT%\web
set CONFIG_DIR=%PROJECT_ROOT%\config

echo ========================================
echo    StoryWriter Windows Setup (Batch)
echo ========================================
echo.

REM Check for admin
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [WARNING] Not running as Administrator. Some features may not work.
    echo.
)

REM Check prerequisites
echo [STEP] Checking prerequisites...
where git >nul 2>&1 && set HAS_GIT=1 || set HAS_GIT=0
where python >nul 2>&1 && set HAS_PYTHON=1 || set HAS_PYTHON=0
where node >nul 2>&1 && set HAS_NODE=1 || set HAS_NODE=0
where npm >nul 2>&1 && set HAS_NPM=1 || set HAS_NPM=0
where docker >nul 2>&1 && set HAS_DOCKER=1 || set HAS_DOCKER=0
where winget >nul 2>&1 && set HAS_WINGET=1 || set HAS_WINGET=0
where choco >nul 2>&1 && set HAS_CHOCO=1 || set HAS_CHOCO=0
where scoop >nul 2>&1 && set HAS_SCOOP=1 || set HAS_SCOOP=0

echo Git: %HAS_GIT%
echo Python: %HAS_PYTHON%
echo Node.js: %HAS_NODE%
echo Docker: %HAS_DOCKER%

REM Install Git if missing
if %HAS_GIT%==0 (
    echo [STEP] Installing Git...
    if %HAS_WINGET%==1 winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements
    if %HAS_CHOCO%==1 choco install git -y
    if %HAS_SCOOP%==1 scoop install git
)

REM Install Python if missing
if %HAS_PYTHON%==0 (
    echo [STEP] Installing Python 3.11...
    if %HAS_WINGET%==1 winget install --id Python.Python.3.11 -e --accept-source-agreements --accept-package-agreements
    if %HAS_CHOCO%==1 choco install python --version=3.11.9 -y
    if %HAS_SCOOP%==1 scoop install python@3.11.9
    echo [INFO] Please restart this script after Python installation
    pause
    exit /b
)

REM Setup Python virtual environment
echo [STEP] Setting up Python backend...
cd /d %BACKEND_DIR%
if not exist venv (
    echo [INFO] Creating virtual environment...
    python -m venv venv
)
echo [INFO] Installing Python dependencies...
call venv\Scripts\pip.exe install --upgrade pip
call venv\Scripts\pip.exe install -r requirements.txt
echo [OK] Backend dependencies installed

REM Setup Desktop app
echo [STEP] Setting up Desktop app...
cd /d %DESKTOP_DIR%
call %BACKEND_DIR%\venv\Scripts\pip.exe install -r requirements.txt
echo [OK] Desktop dependencies installed

REM Setup Web app
if %HAS_NODE%==1 (
    echo [STEP] Setting up Web app...
    cd /d %WEB_DIR%
    if not exist node_modules (
        echo [INFO] Installing Node dependencies...
        npm install
    )
    echo [OK] Web dependencies installed
) else (
    echo [WARNING] Node.js not found. Skipping web app setup.
)

REM Create user config
echo [STEP] Creating user configuration...
if not exist %CONFIG_DIR%\user.yaml (
    copy %CONFIG_DIR%\default.yaml %CONFIG_DIR%\user.yaml
    echo [OK] Created user.yaml from default.yaml
    echo [INFO] Edit %CONFIG_DIR%\user.yaml to configure your AI backends
) else (
    echo [INFO] user.yaml already exists
)

REM Create data directories
echo [STEP] Creating data directories...
set DATA_DIR=%USERPROFILE%\.storywriter
mkdir %DATA_DIR%\stories 2>nul
mkdir %DATA_DIR%\images 2>nul
mkdir %DATA_DIR%\cache 2>nul
mkdir %DATA_DIR%\chromadb 2>nul
echo [OK] Data directories created at %DATA_DIR%

echo.
echo ========================================
echo    Setup Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Edit %CONFIG_DIR%\user.yaml to add your API keys/URLs
echo 2. Start your LLM backend (Ollama/LM Studio/custom)
echo 3. Start your image backend (Auto1111/ComfyUI/local)
echo.
echo To run the application:
echo.
echo Backend API:
echo   cd %BACKEND_DIR%
echo   call venv\Scripts\activate.bat
echo   python main.py
echo   REM API at http://localhost:8000
echo.
echo Desktop App:
echo   cd %DESKTOP_DIR%
echo   %BACKEND_DIR%\venv\Scripts\python.exe main.py
echo.
echo Web App:
echo   cd %WEB_DIR%
echo   npm run dev
echo   REM UI at http://localhost:5173
echo.
echo Docker (full stack):
echo   docker-compose up -d
echo.
echo For LLM backends, update user.yaml with:
echo   - Ollama: base_url: http://localhost:11434/v1
echo   - LM Studio: base_url: http://localhost:1234/v1
echo   - OpenRouter: base_url: https://openrouter.ai/api/v1, api_key: YOUR_KEY
echo.
echo NOTE: OpenRouter does NOT support image generation models.
echo Use local (Auto1111/ComfyUI) or cloud APIs (DALL-E, Stability, Replicate).
echo.
pause