# Builds spark-streaming/target/scala-2.12/sentiment-pipeline.jar (fat jar) and runs the unit tests.
# Uses the portable JDK 17 + sbt in tools/ if present, otherwise a JDK 17 / sbt already on PATH.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$jdk  = Get-ChildItem "$root\tools" -Directory -Filter "jdk-17*" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($jdk) { $env:JAVA_HOME = $jdk.FullName; $env:PATH = "$($jdk.FullName)\bin;$env:PATH" }
$sbt = "$root\tools\sbt\bin\sbt.bat"
if (-not (Test-Path $sbt)) { $sbt = "sbt" }

Push-Location "$root\spark-streaming"
try {
    $ErrorActionPreference = "Continue"   # sbt logs to stderr; don't treat that as failure
    & $sbt -batch test assembly 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne 0) { throw "sbt build failed" }
} finally { Pop-Location }
Get-Item "$root\spark-streaming\target\scala-2.12\sentiment-pipeline.jar" | Select-Object Name, Length, LastWriteTime
