# Shared helpers for start/stop/validate scripts
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

# Make sure docker.exe is on PATH (fresh installs don't update already-open terminals)
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    $env:PATH = "C:\Program Files\Docker\Docker\resources\bin;$env:PATH"
}

# Run docker without PowerShell 5.1 turning stderr progress output into red errors
function Invoke-Docker([string]$cmdArgs) {
    cmd /c "docker $cmdArgs 2>&1"
}

function Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Ok($msg)   { Write-Host "    $msg" -ForegroundColor Green }
function Warn($msg) { Write-Host "    $msg" -ForegroundColor Yellow }

function Wait-Docker {
    cmd /c "docker info >nul 2>&1"
    if ($LASTEXITCODE -eq 0) { Ok "Docker daemon is running"; return }
    Warn "Docker is not running - starting Docker Desktop ..."
    Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep 5
        cmd /c "docker info >nul 2>&1"
        if ($LASTEXITCODE -eq 0) { Ok "Docker daemon is running"; return }
    }
    throw "Docker did not start within 5 minutes. Open Docker Desktop manually and retry."
}

function Wait-Healthy([string[]]$services, [int]$timeoutSec = 300) {
    $deadline = (Get-Date).AddSeconds($timeoutSec)
    while ((Get-Date) -lt $deadline) {
        $states = @{}
        foreach ($line in (cmd /c "docker compose ps --format ""{{.Service}}={{.Health}}"" 2>nul")) {
            $p = $line -split "="; if ($p.Count -eq 2) { $states[$p[0]] = $p[1] }
        }
        $summary = ($services | ForEach-Object { "$_=$($states[$_])" }) -join "  "
        Write-Host "    $summary"
        if (($services | Where-Object { $states[$_] -ne "healthy" }).Count -eq 0) { Ok "all healthy"; return }
        Start-Sleep 8
    }
    throw "Services not healthy after $timeoutSec s. Check: docker compose logs <service>"
}
