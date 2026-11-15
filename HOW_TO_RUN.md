# HOW TO RUN AND DEMONSTRATE: simple step-by-step

Everything is already installed and built on this PC. Follow these steps in order.
Use **PowerShell** in the folder `C:\code\realtimetwitteranalysis`.

---

## Part A. One-time setup (already done on this PC; only needed on a new machine)

| What | Command / action |
|---|---|
| WSL2 | Admin PowerShell: `wsl --install --no-distribution`, then restart |
| Docker Desktop | `winget install -e --id Docker.DockerDesktop`, then open it once and accept the terms |
| Python venv + packages | `py -m venv venv` then `.\venv\Scripts\pip install -r producer\requirements.txt` |
| Dataset | `.\venv\Scripts\python download_dataset.py` (creates `data\tweets.csv`, 10,000 rows) |
| Spark jar | `.\scripts\build-jar.ps1` (needs JDK 17 + sbt; portable copies are in `tools\`) |
| Power BI Desktop | Microsoft Store, or `winget install -e --id Microsoft.PowerBI` |

---

## Part B. Run the pipeline (every time)

### Step 1: Open PowerShell and allow scripts for this window
```powershell
cd C:\code\realtimetwitteranalysis
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### Step 2: Start everything (Docker, Kafka, PostgreSQL, HBase, Spark)
```powershell
.\scripts\start.ps1
```
It starts Docker Desktop if needed and waits until every service is **healthy**. Then it creates the Kafka topic and the HBase table, and starts the Spark job.
Wait for: `Spark job is running and waiting for data` (first start: about 1-2 minutes).

### Step 3: Watch Spark (optional, in a 2nd PowerShell window)
```powershell
docker logs -f spark
```

### Step 4: Send the tweets (3rd PowerShell window)
```powershell
cd C:\code\realtimetwitteranalysis
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python producer\producer.py --rate 20
```
- `--rate 20` = 20 tweets/second (all 10,000 take about 8 minutes, which suits a live demo)
- `--rate 100` = about 2 minutes. `--rate 0` = as fast as possible. `--limit 50` = only 50 tweets
- Spark prints one line every 5 seconds, for example:
  `[batch 6] rows=100 | negative=27(avg -0.45), neutral=26(avg 0.0), positive=47(avg 0.55)`

### Step 5: Check the results
```powershell
.\scripts\validate.ps1
```
Expected after a full replay: total **10000**; positive, negative and neutral all present; duplicates **0**; HBase count **10000**.

### Step 6: Stop
```powershell
.\scripts\stop.ps1          # stop, keep the data
.\scripts\stop.ps1 -Wipe    # stop and delete ALL data (use before a fresh demo)
```

---

## Part C. Power BI dashboard (already built)

The finished, styled dashboard is **`dashboard\SentimentDashboard.pbix`**:
- Header band and 6 KPI cards (Total, Positive, Negative, Neutral, Avg score, Last processed)
- Sentiment donut and tweets-per-minute trend line
- Average-score gauge and a table of the latest tweets
- Custom "Sentiment Pro" theme

1. Make sure the pipeline is running (Step 2).
2. Double-click `dashboard\SentimentDashboard.pbix`. If it asks for credentials: **Database** tab, user `sentiment`, password from `.env`.
3. Auto refresh (once): click an empty spot of the canvas > **Format page** (paintbrush) > **Page refresh** > **On**, **5 seconds**. Then press **Ctrl+S**.
4. Run the producer (Step 4) and watch the numbers update every 5 seconds.

- To rebuild the layout and theme from code: close Power BI, then run `python dashboard\build_report.py`. Your original version is kept as `SentimentDashboard.backup.pbix`.
- To build a dashboard by hand from scratch, see `dashboard\README.md`.

---

## Part D. Demo script (about 10 minutes)

| # | Show | Say |
|---|---|---|
| 1 | `README.md` architecture diagram | "Tweets go into Kafka, Spark scores them, and the results go to HBase + PostgreSQL. Power BI reads PostgreSQL." |
| 2 | `.\scripts\stop.ps1 -Wipe` then `.\scripts\start.ps1` | "One command starts everything in Docker, in order, with health checks." |
| 3 | `docker compose ps` | "Kafka, PostgreSQL and HBase are all healthy, and Spark is running." |
| 4 | Open Power BI (empty dashboard) | "Nothing has been processed yet." |
| 5 | Run `python producer\producer.py --rate 20` | "This replays 10,000 real 2009 tweets as a simulated live stream." |
| 6 | `docker logs -f spark` | "Every 5 seconds Spark processes a micro-batch and prints the label counts." |
| 7 | Power BI | "The cards, donut and trend line update every 5 seconds." |
| 8 | http://localhost:16010 (HBase UI) + `.\scripts\validate.ps1` | "HBase and PostgreSQL both have 10,000 rows and 0 duplicates." |
| 9 | Re-run the producer with `--limit 100`, then validate again | "Replays are idempotent: the count stays 10,000 (upsert + row-key puts)." |
| 10 | README "Limitations" | Simulated stream, single-node, lexicon baseline, refresh interval. |

### Handy demo queries
```powershell
docker compose exec postgres psql -U sentiment -d sentiment -c "SELECT * FROM sentiment_summary;"
docker compose exec postgres psql -U sentiment -d sentiment -c "SELECT * FROM latest_tweets LIMIT 5;"
docker compose exec hbase bash -c "echo \"scan 'sentiment:tweets', {LIMIT => 2}\" | /hbase/bin/hbase shell -n"
```

---

## Addresses and logins

| Service | Address | Login |
|---|---|---|
| Kafka | `localhost:9092` (topic `tweets`) | - |
| PostgreSQL | `localhost:5432`, db `sentiment` | user `sentiment`, password in `.env` |
| HBase Master UI | http://localhost:16010 | - |
| Spark UI | http://localhost:4040 (while the job runs) | - |

## Troubleshooting

| Problem | Fix |
|---|---|
| `docker` isn't recognised | Close and reopen PowerShell (PATH was updated by the installer). The scripts already handle this |
| `Activate.ps1` is blocked | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| Producer: connection refused | Run `.\scripts\start.ps1` first. Check `docker compose ps` shows kafka healthy |
| Spark not processing | `docker logs spark`. Restart it with `docker compose restart spark` |
| Port 5432 already in use | Another PostgreSQL is running. Change `POSTGRES_PORT` in `.env` (and in Power BI) |
| Want a completely fresh run | `.\scripts\stop.ps1 -Wipe` then `.\scripts\start.ps1` |
| Changed the Scala code | `.\scripts\build-jar.ps1` then `docker compose restart spark` |
| HBase "unhealthy" after the PC slept | Just run `.\scripts\start.ps1` again. It detects this and restarts HBase (data is kept) |
| Power BI driver error | Install Npgsql (GAC option), restart Power BI. See `dashboard\README.md` |
