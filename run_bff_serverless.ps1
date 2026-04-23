$ErrorActionPreference = "Stop"

<#
.SYNOPSIS
    Start the FSAG BFF + Serverless architecture locally.

.DESCRIPTION
    Launches three processes:
      1. Serverless Functions  (port 9000, 127.0.0.1 only — internal)                                                   # FSAG/llm-financial-analyzer/serverless/shared/auth_guard.py
    from app.core.security import verify_jwt
    
    # 在验证 HMAC 之后，增加 JWT 解析
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
        payload = verify_jwt(token)
        if payload:
            request.state.username = payload.get("sub") # 根据 JWT 的 sub 隔离
            request.state.email = payload.get("email")  # 如果生成 JWT 时封装了 email            # FSAG/llm-financial-analyzer/backend/app/services/prompt_service.py
            from typing import Dict, Optional
            from collections import defaultdict
            
            # 数据结构：{ username/email: { prompt_id: prompt_dict } }
            _USER_PROMPTS: Dict[str, Dict[str, dict]] = defaultdict(dict)
            
            def get_prompts(username: str) -> list:
                # 只返回该用户自己的 prompt
                return list(_USER_PROMPTS[username].values())
            
            def create_prompt(username: str, name: str, content: str) -> dict:
                pid = str(uuid.uuid4())[:8]
                item = {"id": pid, "name": name, "content": content, "created_at": datetime.now(timezone.utc).isoformat()}
                _USER_PROMPTS[username][pid] = item
                return item
      2. BFF Gateway           (port 8000, public-facing)
      3. Frontend              (port 3000, Vite dev server)

    Architecture:
      Frontend (3000) --> BFF Gateway (8000) --> Serverless Functions (9000)

    Security:
      - API keys live ONLY in the serverless .env (never in BFF or frontend)
      - BFF signs every request with HMAC-SHA256
      - Serverless binds to 127.0.0.1 — never exposed publicly    Install-Module PSReadLine -Force -SkipPublisherCheck -Scope CurrentUser
      - BFF sanitizes all responses before forwarding to frontend
#>

$projectRoot   = Split-Path -Parent $MyInvocation.MyCommand.Path
$bffDir        = Join-Path $projectRoot "llm-financial-analyzer\bff"
$serverlessDir = Join-Path $projectRoot "llm-financial-analyzer\serverless"
$frontendDir   = Join-Path $projectRoot "llm-financial-analyzer\frontend"

$frontendUrl   = "http://127.0.0.1:3000/?demo=1"

function Test-Port([int]$Port) {
    $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return $null -ne $listener
}

function Wait-Http([string]$Url, [int]$Attempts = 50) {
    for ($i = 0; $i -lt $Attempts; $i++) {
        try {
            $r = Invoke-WebRequest -UseBasicParsing $Url -TimeoutSec 3
            if ($r.StatusCode -ge 200 -and $r.StatusCode -lt 500) { return $true }
        } catch {}
        Start-Sleep -Seconds 1
    }
    return $false
}

# ---------- 1. Serverless Functions (port 9000, internal) ----------
if (-not (Test-Port 9000)) {
    Write-Host "[1/3] Starting Serverless Functions on 127.0.0.1:9000 ..." -ForegroundColor Cyan
    Start-Process powershell.exe -ArgumentList @(
        "-NoExit", "-Command",
        "Set-Location '$serverlessDir'; python -m uvicorn main:app --host 127.0.0.1 --port 9000 --reload"
    ) | Out-Null
} else {
    Write-Host "[1/3] Serverless Functions already running on port 9000" -ForegroundColor Yellow
}

# ---------- 2. BFF Gateway (port 8000) ----------
if (-not (Test-Port 8000)) {
    Write-Host "[2/3] Starting BFF Gateway on 127.0.0.1:8000 ..." -ForegroundColor Cyan
    Start-Process powershell.exe -ArgumentList @(
        "-NoExit", "-Command",
        "Set-Location '$bffDir'; python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload"
    ) | Out-Null
} else {
    Write-Host "[2/3] BFF Gateway already running on port 8000" -ForegroundColor Yellow
}

# ---------- 3. Frontend (port 3000) ----------
if (-not (Test-Port 3000)) {
    Write-Host "[3/3] Starting Frontend on port 3000 ..." -ForegroundColor Cyan
    Start-Process powershell.exe -ArgumentList @(
        "-NoExit", "-Command",
        "Set-Location '$frontendDir'; npm.cmd run dev"
    ) | Out-Null
} else {
    Write-Host "[3/3] Frontend already running on port 3000" -ForegroundColor Yellow
}

# ---------- Wait & open ----------
$serverlessReady = Wait-Http "http://127.0.0.1:9000/health"
$bffReady        = Wait-Http "http://127.0.0.1:8000/health"
$frontendReady   = Wait-Http "http://127.0.0.1:3000"

Start-Process $frontendUrl | Out-Null

Write-Host ""
Write-Host "=== FSAG BFF + Serverless Architecture ===" -ForegroundColor Green
Write-Host "  Serverless Functions (internal) : http://127.0.0.1:9000  ready=$serverlessReady"
Write-Host "  BFF Gateway          (public)   : http://127.0.0.1:8000  ready=$bffReady"
Write-Host "  Frontend                        : http://127.0.0.1:3000  ready=$frontendReady"
Write-Host ""
Write-Host "  Open: $frontendUrl" -ForegroundColor Green
