<#
.SYNOPSIS
    StoryWriter Windows Setup Script
.DESCRIPTION
    Installs all dependencies and sets up the development environment for StoryWriter
    on Windows. Supports both native development and Docker-based deployment.
.NOTES
    Run in PowerShell as Administrator for best results (required for Docker/WSL features)
#>

param(
    [switch]$InstallDocker,
    [switch]$InstallOllama,
    [switch]$InstallLMStudio,
    [switch]$InstallAuto1111,
    [switch]$InstallComfyUI,
    [switch]$SkipPython,
    [switch]$SkipNode,
    [switch]$DevOnly
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $ProjectRoot "backend"
$DesktopDir = Join-Path $ProjectRoot "desktop"
$WebDir = Join-Path $ProjectRoot "web"
$ConfigDir = Join-Path $ProjectRoot "config"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   StoryWriter Windows Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check for admin rights
$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $IsAdmin) {
    Write-Warning "Not running as Administrator. Some features (Docker, WSL) may not work."
    Write-Host ""
}

# Helper functions
function Write-Step { param($msg) Write-Host "`n[STEP] $msg" -ForegroundColor Yellow }
function Write-Success { param($msg) Write-Host "[OK] $msg" -ForegroundColor Green }
function Write-ErrorMsg { param($msg) Write-Host "[ERROR] $msg" -ForegroundColor Red }
function Write-Info { param($msg) Write-Host "[INFO] $msg" -ForegroundColor Gray }

function Test-Command { param($cmd) Get-Command $cmd -ErrorAction SilentlyContinue }

# Check prerequisites
Write-Step "Checking prerequisites..."

$HasGit = Test-Command "git"
$HasPython = Test-Command "python"
$HasNode = Test-Command "node"
$HasNpm = Test-Command "npm"
$HasDocker = Test-Command "docker"
$HasWinget = Test-Command "winget"
$HasChoco = Test-Command "choco"
$HasScoop = Test-Command "scoop"

Write-Info "Git: $($HasGit ? 'Yes' : 'No')"
Write-Info "Python: $($HasPython ? 'Yes' : 'No')"
Write-Info "Node.js: $($HasNode ? 'Yes' : 'No')"
Write-Info "Docker: $($HasDocker ? 'Yes' : 'No')"
Write-Info "Package managers: Winget=$($HasWinget ? 'Y' : 'N'), Choco=$($HasChoco ? 'Y' : 'N'), Scoop=$($HasScoop ? 'Y' : 'N')"

# Install Git if missing
if (-not $HasGit) {
    Write-Step "Installing Git..."
    if ($HasWinget) { winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements }
    elseif ($HasChoco) { choco install git -y }
    elseif ($HasScoop) { scoop install git }
    else { Write-ErrorMsg "No package manager found. Please install Git manually from https://git-scm.com/" }
    $HasGit = Test-Command "git"
}

# Install Python if missing
if (-not $SkipPython -and -not $HasPython) {
    Write-Step "Installing Python 3.11+..."
    if ($HasWinget) { winget install --id Python.Python.3.11 -e --accept-source-agreements --accept-package-agreements }
    elseif ($HasChoco) { choco install python --version=3.11.9 -y }
    elseif ($HasScoop) { scoop install python@3.11.9 }
    else { Write-ErrorMsg "Please install Python 3.11+ from https://python.org/" }
    $HasPython = Test-Command "python"
    # Refresh PATH
    $env:PATH = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
}

# Install Node.js if missing
if (-not $SkipNode -and -not $HasNode) {
    Write-Step "Installing Node.js 20 LTS..."
    if ($HasWinget) { winget install --id OpenJS.NodeJS.LTS -e --accept-source-agreements --accept-package-agreements }
    elseif ($HasChoco) { choco install nodejs-lts -y }
    elseif ($HasScoop) { scoop install nodejs-lts }
    else { Write-ErrorMsg "Please install Node.js 20 LTS from https://nodejs.org/" }
    $HasNode = Test-Command "node"
    $env:PATH = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
}

# Setup Python virtual environment and backend deps
if (-not $SkipPython) {
    Write-Step "Setting up Python backend..."
    cd $BackendDir
    if (-not (Test-Path "venv")) {
        Write-Info "Creating virtual environment..."
        python -m venv venv
    }
    Write-Info "Installing Python dependencies..."
    ./venv/Scripts/pip.exe install --upgrade pip
    ./venv/Scripts/pip.exe install -r requirements.txt
    Write-Success "Backend dependencies installed"
}

# Setup Desktop app deps
Write-Step "Setting up Desktop app..."
cd $DesktopDir
if (-not $SkipPython) {
    Write-Info "Installing Desktop dependencies..."
    $BackendDir/venv/Scripts/pip.exe install -r requirements.txt
    Write-Success "Desktop dependencies installed"
}

# Setup Web app deps
if (-not $SkipNode) {
    Write-Step "Setting up Web app..."
    cd $WebDir
    if (-not (Test-Path "node_modules")) {
        Write-Info "Installing Node dependencies (this may take a minute)..."
        npm install
    }
    Write-Success "Web dependencies installed"
}

# Create user config from default
Write-Step "Creating user configuration..."
cd $ProjectRoot
$UserConfig = Join-Path $ConfigDir "user.yaml"
$DefaultConfig = Join-Path $ConfigDir "default.yaml"
if (-not (Test-Path $UserConfig)) {
    Copy-Item $DefaultConfig $UserConfig
    Write-Success "Created user.yaml from default.yaml"
    Write-Info "Edit $UserConfig to configure your AI backends"
} else {
    Write-Info "user.yaml already exists, skipping"
}

# Create data directories
Write-Step "Creating data directories..."
$DataDir = [System.Environment]::ExpandEnvironmentVariables("%USERPROFILE%\.storywriter")
@("stories", "images", "cache", "chromadb") | ForEach-Object {
    $dir = Join-Path $DataDir $_
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
}
Write-Success "Data directories created at $DataDir"

# Optional: Install Docker
if ($InstallDocker -or $DevOnly) {
    Write-Step "Checking Docker..."
    if (-not $HasDocker) {
        Write-Info "Installing Docker Desktop..."
        if ($HasWinget) { winget install --id Docker.DockerDesktop -e --accept-source-agreements --accept-package-agreements }
        elseif ($HasChoco) { choco install docker-desktop -y }
        else { Write-Warning "Install Docker manually from https://docker.com/products/docker-desktop/" }
        Write-Warning "Docker installed. You MUST restart your computer before using it."
    } else {
        Write-Success "Docker already installed"
    }
}

# Optional: Install Ollama
if ($InstallOllama -or $DevOnly) {
    Write-Step "Checking Ollama..."
    if (-not (Test-Command "ollama")) {
        Write-Info "Installing Ollama..."
        if ($HasWinget) { winget install --id Ollama.Ollama -e --accept-source-agreements --accept-package-agreements }
        elseif ($HasChoco) { choco install ollama -y }
        elseif ($HasScoop) { scoop install ollama }
        else { 
            Write-Info "Downloading Ollama installer..."
            $ollamaUrl = "https://ollama.ai/download/OllamaSetup.exe"
            $ollamaInstaller = Join-Path $env:TEMP "OllamaSetup.exe"
            Invoke-WebRequest -Uri $ollamaUrl -OutFile $ollamaInstaller
            Start-Process -FilePath $ollamaInstaller -Wait
        }
        Write-Success "Ollama installed. Run 'ollama serve' and 'ollama pull llama3.1:8b' to get started."
    } else {
        Write-Success "Ollama already installed"
    }
}

# Optional: Install LM Studio
if ($InstallLMStudio) {
    Write-Step "Checking LM Studio..."
    if (-not (Test-Path "$env:LOCALAPPDATA\Programs\LM Studio\LM Studio.exe")) {
        Write-Info "Installing LM Studio..."
        if ($HasWinget) { winget install --id LMStudio.LMStudio -e --accept-source-agreements --accept-package-agreements }
        elseif ($HasChoco) { choco install lm-studio -y }
        else { Write-Warning "Download LM Studio from https://lmstudio.ai/" }
    } else {
        Write-Success "LM Studio already installed"
    }
}

# Optional: Install Automatic1111
if ($InstallAuto1111) {
    Write-Step "Checking Automatic1111..."
    $AutoDir = Join-Path $env:USERPROFILE "stable-diffusion-webui"
    if (-not (Test-Path $AutoDir)) {
        Write-Info "Cloning Automatic1111..."
        git clone https://github.com/AUTOMATIC1111/stable-diffusion-webui.git $AutoDir
        Write-Success "Automatic1111 cloned. Run webui.bat --api --listen --port 7860 to start."
    } else {
        Write-Success "Automatic1111 already installed"
    }
}

# Optional: Install ComfyUI
if ($InstallComfyUI) {
    Write-Step "Checking ComfyUI..."
    $ComfyDir = Join-Path $env:USERPROFILE "ComfyUI"
    if (-not (Test-Path $ComfyDir)) {
        Write-Info "Cloning ComfyUI..."
        git clone https://github.com/comfyanonymous/ComfyUI.git $ComfyDir
        cd $ComfyDir
        $BackendDir/venv/Scripts/pip.exe install -r requirements.txt
        Write-Success "ComfyUI installed. Run python main.py --listen --port 8188 to start."
    } else {
        Write-Success "ComfyUI already installed"
    }
}

# Final summary
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   Setup Complete!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Project root: $ProjectRoot" -ForegroundColor Gray
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Edit $UserConfig to add your API keys/URLs" -ForegroundColor White
Write-Host "2. Start your LLM backend (Ollama/LM Studio/custom)" -ForegroundColor White
Write-Host "3. Start your image backend (Auto1111/ComfyUI/local)" -ForegroundColor White
Write-Host ""
Write-Host "To run the application:" -ForegroundColor Yellow
Write-Host ""
Write-Host "  Backend API:" -ForegroundColor White
Write-Host "    cd $BackendDir" -ForegroundColor Gray
Write-Host "    ./venv/Scripts/activate" -ForegroundColor Gray
Write-Host "    python main.py" -ForegroundColor Gray
Write-Host "    # API at http://localhost:8000" -ForegroundColor Gray
Write-Host ""
Write-Host "  Desktop App:" -ForegroundColor White
Write-Host "    cd $DesktopDir" -ForegroundColor Gray
Write-Host "    $BackendDir/venv/Scripts/python.exe main.py" -ForegroundColor Gray
Write-Host ""
Write-Host "  Web App:" -ForegroundColor White
Write-Host "    cd $WebDir" -ForegroundColor Gray
Write-Host "    npm run dev" -ForegroundColor Gray
Write-Host "    # UI at http://localhost:5173" -ForegroundColor Gray
Write-Host ""
Write-Host "  Docker (full stack):" -ForegroundColor White
Write-Host "    docker-compose up -d" -ForegroundColor Gray
Write-Host ""
Write-Host "For LLM backends, update user.yaml with:" -ForegroundColor Yellow
Write-Host "  - Ollama: base_url: http://localhost:11434/v1" -ForegroundColor White
Write-Host "  - LM Studio: base_url: http://localhost:1234/v1" -ForegroundColor White
Write-Host "  - OpenRouter: base_url: https://openrouter.ai/api/v1, api_key: YOUR_KEY" -ForegroundColor White
Write-Host ""
Write-Host "For image generation, OpenRouter does NOT support image models." -ForegroundColor Yellow
Write-Host "Use local (Auto1111/ComfyUI) or cloud APIs (DALL-E, Stability, Replicate)." -ForegroundColor White