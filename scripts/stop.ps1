# Stops the pipeline.
#   .\scripts\stop.ps1         stop containers, KEEP all data (resume later with start.ps1)
#   .\scripts\stop.ps1 -Wipe   remove containers + PostgreSQL volume + Spark checkpoints (fresh demo)
param([switch]$Wipe)
$ErrorActionPreference = "Stop"
. "$PSScriptRoot\common.ps1"

Step "Stopping Spark job (lets the current micro-batch finish)"
Invoke-Docker "compose stop -t 30 spark" | Out-Host

if ($Wipe) {
    Step "Removing all containers and volumes (data wiped)"
    Invoke-Docker "compose down -v" | Out-Host
    Get-ChildItem "$Root\checkpoints" -Exclude ".gitkeep" -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
    Ok "Kafka, HBase, PostgreSQL data and Spark checkpoints removed"
} else {
    Step "Stopping Kafka, HBase, PostgreSQL (data kept)"
    Invoke-Docker "compose stop" | Out-Host
    Ok "Stopped. Run .\scripts\start.ps1 to resume."
}
