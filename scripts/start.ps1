# Starts the whole pipeline in the correct order with health waits.
#   .\scripts\start.ps1
# Then, in a second terminal, run the producer (see HOW_TO_RUN.md).
$ErrorActionPreference = "Stop"
. "$PSScriptRoot\common.ps1"

Step "1/6 Checking Docker"
Wait-Docker

Step "2/6 Checking prerequisites (.env, dataset, Spark jar)"
if (-not (Test-Path "$Root\.env")) { Copy-Item "$Root\.env.example" "$Root\.env"; Warn ".env created from .env.example" }
if (-not (Test-Path "$Root\data\tweets.csv")) { throw "data\tweets.csv missing - run: python download_dataset.py" }
if (-not (Test-Path "$Root\spark-streaming\target\scala-2.12\sentiment-pipeline.jar")) {
    Warn "Spark jar missing - building it (first time takes a few minutes) ..."
    & "$PSScriptRoot\build-jar.ps1"
}
Ok "ok"

Step "3/6 Starting PostgreSQL, Kafka and HBase"
Invoke-Docker "compose up -d postgres kafka hbase" | Out-Host
# Single-node HBase aborts its master if the PC sleeps (ZooKeeper session expires) while the
# container keeps running. Detect that and restart HBase so the pipeline self-heals.
$hbHealth = (cmd /c "docker inspect hbase --format ""{{.State.Health.Status}}"" 2>nul")
if ($hbHealth -eq "unhealthy") {
    Warn "HBase is unhealthy (usually after the PC slept) - restarting it ..."
    Invoke-Docker "compose restart hbase" | Out-Host
}
Wait-Healthy @("postgres", "kafka", "hbase")

Step "4/6 Creating Kafka topic 'tweets' (3 partitions) and HBase table 'sentiment:tweets'"
Invoke-Docker "compose up kafka-init" | Select-String "Topic:" | Out-Host
Invoke-Docker "compose exec -T hbase /hbase/bin/hbase shell -n /init/init.hbase" |
    Select-String "Created|exists|ENABLED" | Out-Host

Step "5/6 Starting Spark Structured Streaming job"
Invoke-Docker "compose up -d spark" | Out-Host
$ready = $false
for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep 3
    $log = cmd /c "docker logs spark 2>&1"
    if ($log -match "\[ready\]") { $ready = $true; break }
    if ($log -match "Exception in thread") { break }
}
if ($ready) { Ok "Spark job is running and waiting for data" }
else { Warn "Spark did not report ready - check: docker logs spark" }

Step "6/6 Done"
Write-Host @"
    Kafka           localhost:9092   (topic: tweets)
    PostgreSQL      localhost:5432   (db/user/password in .env)
    HBase Master UI http://localhost:16010
    Spark UI        http://localhost:4040

    NEXT: in another terminal run the producer:
        .\venv\Scripts\Activate.ps1
        python producer\producer.py --rate 20
    Watch Spark:      docker logs -f spark
    Validate counts:  .\scripts\validate.ps1
"@
