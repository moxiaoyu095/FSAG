$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path $projectRoot "llm-financial-analyzer\backend"
$frontendDir = Join-Path $projectRoot "llm-financial-analyzer\frontend"
$frontendUrl = "http://127.0.0.1:3000/?demo=1"
$backendHealth = "http://127.0.0.1:8000/health"

function Test-Port([int]$Port) {
    $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return $null -ne $listener
}

function Wait-Http([string]$Url, [int]$Attempts = 40) {
    for ($index = 0; $index -lt $Attempts; $index++) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing $Url -TimeoutSec 3
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
                return $true
            }
        }
        catch {
        }
        Start-Sleep -Seconds 1
    }
    return $false
}

if (-not (Test-Path -LiteralPath $backendDir)) {
    throw "Backend directory not found: $backendDir"
}

if (-not (Test-Path -LiteralPath $frontendDir)) {
    throw "Frontend directory not found: $frontendDir"
}

if (-not (Test-Port 8000)) {
    Start-Process powershell.exe -ArgumentList @(
        "-NoExit",
        "-Command",
        "Set-Location '$backendDir'; python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload"
    ) | Out-Null
}

if (-not (Test-Port 3000)) {
    Start-Process powershell.exe -ArgumentList @(
        "-NoExit",
        "-Command",
        "Set-Location '$frontendDir'; npm.cmd run dev"
    ) | Out-Null
}

$backendReady = Wait-Http $backendHealth
$frontendReady = Wait-Http "http://127.0.0.1:3000"

Start-Process $frontendUrl | Out-Null

Write-Host ""
Write-Host "Backend ready: $backendReady"
Write-Host "Frontend ready: $frontendReady"
Write-Host "Open this URL for presentation mode:"
Write-Host $frontendUrl
