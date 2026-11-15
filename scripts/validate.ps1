# Prints the verification checks from tests/validate.sql plus the HBase row count.
. "$PSScriptRoot\common.ps1"
$envVars = @{}
Get-Content "$Root\.env" | Where-Object { $_ -match "^\s*[^#].*=" } | ForEach-Object {
    $k, $v = $_ -split "=", 2; $envVars[$k.Trim()] = $v.Trim()
}

Step "Kafka topic"
Invoke-Docker "compose exec -T kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:29092 --describe --topic $($envVars.KAFKA_TOPIC)" | Select-Object -First 1 | Out-Host

Step "PostgreSQL checks (tests/validate.sql)"
Invoke-Docker "compose exec -T postgres psql -U $($envVars.POSTGRES_USER) -d $($envVars.POSTGRES_DB) -f /tests/validate.sql" | Out-Host

Step "HBase: count 'sentiment:tweets' and sample rows"
$hb = "count 'sentiment:tweets', INTERVAL => 100000`nscan 'sentiment:tweets', {LIMIT => 2, COLUMNS => ['d:label','d:score','d:text']}"
$hb | cmd /c "docker compose exec -T hbase /hbase/bin/hbase shell -n 2>&1" | Where-Object { $_ -notmatch "SLF4J|WARN|^Took" } | Out-Host
