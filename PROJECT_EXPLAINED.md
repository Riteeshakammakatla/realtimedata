# The Whole Project Explained in Simple Terms

**Project:** Real-Time Twitter Sentiment Analysis Pipeline using Apache Kafka, Spark Structured Streaming, HBase and Power BI
**Team:** Sathwika Konatam, Riteesha Kammakatla, RamyaShree Chitikela
**Guide:** Sriramulu Bojjagani · Department of CSE · SRM University AP

This file explains what the project does, how each part works, why we chose each technology, what results we got, how to run it, how to demo it, and how to answer common viva questions.

---

## Table of contents
1. [The project in one paragraph](#1-the-project-in-one-paragraph)
2. [The big picture: how data flows](#2-the-big-picture-how-data-flows)
3. [Every technology explained simply](#3-every-technology-explained-simply)
4. [The dataset](#4-the-dataset)
5. [Step-by-step: what happens to ONE tweet](#5-step-by-step-what-happens-to-one-tweet)
6. [How the sentiment is calculated (with examples)](#6-how-the-sentiment-is-calculated-with-examples)
7. [The two databases and why we use both](#7-the-two-databases-and-why-we-use-both)
8. [Fault tolerance: why there are never duplicates](#8-fault-tolerance-why-there-are-never-duplicates)
9. [The Power BI dashboard](#9-the-power-bi-dashboard)
10. [Results we measured](#10-results-we-measured)
11. [What every file and folder is for](#11-what-every-file-and-folder-is-for)
12. [HOW TO RUN IT (step by step)](#12-how-to-run-it-step-by-step)
13. [How to give the demo](#13-how-to-give-the-demo)
14. [Troubleshooting](#14-troubleshooting)
15. [Limitations (be honest about these)](#15-limitations-be-honest-about-these)
16. [Viva questions and answers](#16-viva-questions-and-answers)
17. [Glossary](#17-glossary)

---

## 1. The project in one paragraph

People post opinions on Twitter all the time, far too many to read by hand. Our project builds a **pipeline**, a chain of programs that data flows through automatically. It takes tweets as they "arrive", decides whether each one is **positive, negative or neutral**, saves the result in **two databases**, and shows live charts on a **Power BI dashboard** that updates every 5 seconds. We use real **big data tools** (Kafka, Spark, HBase) that big companies use, but we run them all on one laptop using **Docker**.

There is no free live Twitter feed any more, so we **replay 10,000 real old tweets** (from 2009) one by one as if they were arriving live. This is called a *simulated live stream*.

---

## 2. The big picture: how data flows

```
  data/tweets.csv  (10,000 real tweets)
        │
        │  1. Python producer reads the file and sends tweets one by one
        ▼
  ┌──────────────┐
  │ APACHE KAFKA │   2. A "waiting room": stores the messages safely in topic "tweets"
  └──────────────┘
        │
        │  3. Spark collects whatever arrived, every 5 seconds
        ▼
  ┌──────────────────────────────┐
  │ SPARK STRUCTURED STREAMING   │   4. For each tweet: clean the text → calculate score
  │ (our Scala program)          │      → give label (positive / negative / neutral)
  └──────────────────────────────┘
        │                    │
        │ 5a. save           │ 5b. save
        ▼                    ▼
  ┌──────────┐        ┌────────────┐
  │  HBASE   │        │ POSTGRESQL │
  │ (NoSQL)  │        │   (SQL)    │
  └──────────┘        └────────────┘
                            │
                            │ 6. Power BI asks PostgreSQL for numbers every 5 seconds
                            ▼
                    ┌───────────────┐
                    │   POWER BI    │   7. Live dashboard: counts, donut, trend, gauge, table
                    └───────────────┘
```

**Everything except the producer and Power BI runs inside Docker containers** on one private network called `sentiment-net`.

**A simple analogy: a restaurant kitchen**
| Restaurant | Our project |
|---|---|
| Customers place orders | Producer sends tweets |
| Order rail where tickets wait | Kafka |
| Chef who cooks each order | Spark (cleans and scores the tweet) |
| Storage room plus the accounts book | HBase plus PostgreSQL |
| Manager's screen showing today's sales | Power BI dashboard |

---

## 3. Every technology explained simply

| Technology | What it is (simple) | What it does in OUR project | Why we chose it |
|---|---|---|---|
| **Python** | Popular programming language | Downloads the dataset; the **producer** sends tweets to Kafka | Easy to write; good Kafka library (`confluent-kafka`) |
| **Apache Kafka** | A message queue / "waiting room" for data | Receives every tweet message and keeps it until Spark reads it | Industry standard for streaming; never loses messages; lets producer and Spark work independently |
| **KRaft mode** | Kafka's built-in coordinator | Kafka manages itself without the extra ZooKeeper program | Simpler, modern Kafka setup |
| **Topic / partitions** | A topic is a named stream; partitions split it into lanes | Topic `tweets`, **3 partitions** | Partitions allow parallel reading (scaling) |
| **Apache Spark Structured Streaming** | An engine for processing huge data, here as a live stream | Reads Kafka every **5 seconds** (a "micro-batch"), cleans, scores and labels tweets, writes to both databases | Industry standard; fault tolerant (checkpoints); scales to clusters |
| **Scala** | Programming language Spark itself is written in | Our Spark job and sentiment classifier are written in Scala | Native language of Spark; the project guide required it |
| **sbt** | Build tool for Scala (like Maven/pip) | Compiles our Scala code into one big `.jar` file (122 MB "fat jar") | Standard Scala build tool |
| **Apache HBase** | NoSQL "column-family" database (like Google's Bigtable) | Stores **every processed tweet**, using tweet_id as the key | Big data NoSQL store, made for billions of rows and fast look-ups by key |
| **ZooKeeper** | Coordinator service | Runs inside the HBase container to help HBase manage itself | HBase requires it |
| **PostgreSQL** | Normal relational (SQL) database | Stores processed tweets in a table, plus **views** that calculate summaries | Power BI can read it directly; SQL makes summaries easy |
| **Power BI Desktop** | Microsoft's dashboard / BI tool | Shows live charts from PostgreSQL | Required by the project; professional dashboards |
| **DirectQuery** | Power BI mode that asks the database live | Every chart queries PostgreSQL directly, with no stale copy | Needed for "live" updating |
| **Docker / Docker Compose** | Runs programs in isolated "containers"; Compose starts many at once | Runs Kafka, Spark, HBase and PostgreSQL with one command | Kafka/Spark/HBase are made for Linux; Docker lets them run on Windows easily |
| **WSL2** | Linux inside Windows | Docker Desktop needs it | Required by Docker on Windows |
| **PowerShell scripts** | Windows automation scripts | `start.ps1`, `stop.ps1`, `validate.ps1` run everything in the right order | One-command start/stop |
| **VADER lexicon** | A list of ~7,500 English words with a sentiment score each | Our classifier looks up each word's score here | Built for social-media text; free (MIT licence) |

**Which of these are "Big Data" technologies?** Kafka, Spark, HBase (plus ZooKeeper and Hadoop libraries used underneath). PostgreSQL and Power BI are the analytics/reporting side.

---

## 4. The dataset

- **Name:** Sentiment140 (made by Stanford University students in 2009)
- **Size:** 1.6 million tweets
- **Labels:** created automatically from emoticons, **0 = negative** (e.g. tweet had ":(") and **4 = positive** (had ":)"). There is **no neutral** label.
- **Download link we used:** https://cs.stanford.edu/people/alecmgo/trainingandtestdata.zip
  (also on Kaggle: https://www.kaggle.com/datasets/kazanova/sentiment140)

**What our script `download_dataset.py` does:**
1. Tries Hugging Face first, then the Stanford ZIP above (this is the one that worked), then any CSV you put in `data/` manually.
2. The original file is awkward: no header row and "latin-1" text encoding. The script fixes that.
3. Picks **5,000 negative + 5,000 positive = 10,000 tweets**, using **random seed 42** (so it picks the *same* tweets every time = reproducible).
4. Shuffles them and saves `data/tweets.csv` with columns: `tweet_id, original_label, original_date, user, text`.

**Why only 10,000?** It keeps everything fast on a laptop while still demonstrating the full pipeline.

**Why do we have 3 labels when the dataset has 2?** We calculate our own label from the score. If the score is close to 0 it becomes **neutral**. The original 0/4 label is kept in a separate column only for comparison.

---

## 5. Step-by-step: what happens to ONE tweet

Let's follow the tweet: `@bob I LOVE this phone!! http://t.co/xyz #awesome`

**Step 1: Producer (Python, on Windows)**
It reads the row from `tweets.csv` and sends this JSON message to Kafka at `localhost:9092`:
```json
{ "tweet_id": "1693237412", "original_label": 4, "original_date": "Sun May 03 21:57:01 PDT 2009",
  "user": "someuser", "text": "@bob I LOVE this phone!! http://t.co/xyz #awesome",
  "produced_at": "2026-11-15T11:56:01.123Z" }
```
The **message key is the tweet_id**, so the same tweet always goes into the same partition.

**Step 2: Kafka**
Stores the message in topic `tweets` (in one of the 3 partitions) until Spark reads it.

**Step 3: Spark reads it (every 5 seconds)**
Spark wakes up every 5 seconds and takes all new messages (max 2,000 per round). This group is called a **micro-batch**.

**Step 4: Parse**
The JSON text is turned into columns. Broken messages (missing id or text) are counted and dropped.

**Step 5: Clean the text**
`@bob I LOVE this phone!! http://t.co/xyz #awesome` → `i love this phone!! awesome`
- lower-case, remove the link and the @mention, remove `#` but keep the word, squeeze repeated letters (`soooo` → `soo`), remove extra spaces.

**Step 6: Score and label** (explained in section 6) → score ≈ +0.70 → **positive**

**Step 7: Add a timestamp**
`ingested_at` = the time Spark processed it. (The 2009 date is kept too, but the trend chart uses `ingested_at`.)

**Step 8: Save**
- To **HBase**: row key `1693237412`, columns text, clean_text, score, label, …
- To **PostgreSQL**: one row in table `processed_tweets`.

**Step 9: Dashboard**
Within ~5 seconds, Power BI's next refresh includes this tweet in the counts and charts.

On average, a tweet goes from "sent" to "saved" in **2.70 seconds**.

---

## 6. How the sentiment is calculated (with examples)

This is a **rule-based, lexicon (word-list) method**, NOT machine learning. Nothing is trained. We wrote it ourselves in Scala (`spark-streaming/src/main/scala/SentimentAnalyzer.scala`), following the well-known **VADER** method.

### 6.1 Word scores
The VADER lexicon file (`lexicon.txt`, 7,520 words) gives each word a score, for example:

| Word | Score |
|---|---|
| love | +3.2 |
| good | +1.9 |
| hate | −2.7 |

Words not in the list (like "phone") score 0.

### 6.2 Adjustment rules
| Rule | Example | What happens |
|---|---|---|
| **Negation** (not, never, don't, can't… within 3 words before) | "not good" | score × **−0.74** (flips and weakens) |
| **Intensifier** (very, really, so, extremely…) | "very good" | adds **0.293** in the same direction |
| **Dampener** (slightly, kinda, barely…) | "slightly good" | subtracts **0.293** |
| **"but"** | "good but boring" | words before "but" × **0.5**, after × **1.5** |
| **Exclamation marks** | "great!!" | adds **0.292 per "!"** (max 4) |

### 6.3 Turn the total into a score between −1 and +1
Add up all adjusted word scores = **s**. Then:

```
compound score  c = s / √(s² + 15)
```
This squeezes any total into the range −1 … +1.

### 6.4 Label
| Score c | Label |
|---|---|
| c ≥ 0.05 | **positive** |
| c ≤ −0.05 | **negative** |
| between −0.05 and 0.05 | **neutral** |

### 6.5 Worked examples
**"I love this phone!"**
- love = 3.2, one "!" adds 0.292, so s = 3.492
- c = 3.492 / √(3.492² + 15) = 3.492 / √27.19 = 3.492 / 5.215 ≈ **0.67**, so **positive**

**"not good"**
- good = 1.9, negated: 1.9 × −0.74 = −1.406, so s = −1.406
- c = −1.406 / √(1.977 + 15) = −1.406 / 4.12 ≈ **−0.34**, so **negative**

**"the bus leaves at 5"**
- no lexicon words, so s = 0 and c = 0, so **neutral**

There are **6 unit tests** (`SentimentAnalyzerSpec.scala`) that check these rules automatically every time the code is built.

---

## 7. The two databases and why we use both

| | **HBase** (NoSQL) | **PostgreSQL** (SQL) |
|---|---|---|
| Type | Column-family NoSQL (big data) | Relational database |
| Table | `sentiment:tweets`, column family `d` | `processed_tweets` |
| Key | **row key = tweet_id** | **tweet_id = PRIMARY KEY** |
| Role | **Operational store**: keeps every record, fast look-up by id, scales to billions | **Analytical store**: summaries and reports, feeds Power BI |
| Stops duplicates by | Writing the same row key **overwrites** the old row | `INSERT … ON CONFLICT (tweet_id) DO UPDATE` (an "upsert") |

**Why two?** In real companies, big raw data lives in a NoSQL store (like HBase), while dashboards read from a SQL store. **Power BI cannot connect to HBase**, but it connects easily to PostgreSQL. This idea is called **polyglot persistence** (using different databases for different jobs).

**How PostgreSQL writing works (the "staging + upsert" trick):**
1. Empty a helper table `processed_tweets_staging`.
2. Spark dumps the whole micro-batch into the staging table.
3. One SQL statement copies staging into the main table: new tweets are **inserted**; tweets already there are **updated**, never duplicated.

**PostgreSQL views** (saved queries that always show fresh results):
| View | What it shows |
|---|---|
| `sentiment_agg_minute` | tweets per minute per label + average score (used for the trend chart) |
| `sentiment_summary` | count, average and % per label |
| `latest_tweets` | the 50 most recent tweets |
| `label_comparison` | original 0/4 label vs our label |

---

## 8. Fault tolerance: why there are never duplicates

"Fault tolerance" means the system can crash/restart without losing data or counting things twice. Two mechanisms work together:

**1. Spark checkpoints (remember where we stopped)**
After every micro-batch, Spark writes down "I have processed Kafka messages up to position X" in the `checkpoints/` folder. If Spark restarts, it continues from X, so nothing is skipped.

**2. Idempotent writes (writing twice = same result as writing once)**
If a crash happens in the middle, Spark may process the same batch again. That's fine because:
- HBase: same row key, so the row is simply overwritten
- PostgreSQL: `ON CONFLICT` upsert, so the row is updated, not duplicated

**What we tested and proved:**
| Test | Result |
|---|---|
| Sent 20 tweets twice (10,020 messages for 10,000 tweets) | Exactly **10,000** rows in both databases |
| Restarted Spark after processing | **0 duplicates**, resumed correctly |
| The laptop went to sleep for 20 min and HBase's master crashed | `start.ps1` detected it, restarted HBase, all **10,000 rows** still there |

**Health checks:** Docker regularly checks that Kafka, HBase and PostgreSQL are alive ("healthy"). Spark only starts after all of them are healthy.

---

## 9. The Power BI dashboard

File: `dashboard/SentimentDashboard.pbix`

- **Connection:** PostgreSQL at `localhost:5432`, database `sentiment`, user `sentiment`, password in `.env` (`Sentiment2026`)
- **Mode:** **DirectQuery**, so every chart asks the database live instead of using an old copy
- **Auto page refresh:** every **5 seconds** (Format page → Page refresh → On → 5 seconds)

| Visual | Shows |
|---|---|
| 6 KPI cards | Total, Positive, Negative, Neutral, Average score, Last processed time |
| Donut chart | Sentiment split |
| Line chart | Tweets per minute by label (from `sentiment_agg_minute`) |
| Gauge | Average score on a −1 … +1 scale |
| Table | Latest processed tweets |

**DAX measures** we created (Power BI formulas), all in `dashboard/measures.dax`:
```
Total Tweets = COUNTROWS ( processed_tweets )
Positive = CALCULATE ( [Total Tweets], processed_tweets[sentiment_label] = "positive" )
Avg Sentiment Score = AVERAGE ( processed_tweets[sentiment_score] )
```

---

## 10. Results we measured

**Sentiment distribution (10,000 tweets)**
| Label | Tweets | Share |
|---|---|---|
| Positive | 4,680 | 46.8 % |
| Negative | 2,663 | 26.6 % |
| Neutral | 2,657 | 26.6 % |
| **Average score** | **0.139** | (slightly positive) |

**Why so many neutral?** Many short tweets contain no words from the lexicon, so they score exactly 0.

**Agreement with the original labels: 71.7 %**
On the 7,343 tweets where we predicted positive or negative, our label matched the dataset's 0/4 label 5,268 times.
- Originally-positive tweets: 85.9 % agreement
- Originally-negative tweets: 57.9 % agreement (sadness/frustration is often expressed through context, not obviously negative words)

**Say "agreement", not "accuracy"!** The dataset has only 2 classes and its labels were generated from emoticons, so this is not a true 3-class accuracy.

**Performance**
| Metric | Value |
|---|---|
| Producer rate (configured) | 100 messages/second |
| Actual processing throughput | ≈ 92 tweets/second |
| Mean end-to-end latency (send to save) | **2.70 s** (median 2.59 s, max 9.73 s) |
| Mean micro-batch size | 459 rows per 5 seconds |
| Burst test (10,000 messages sent at once) | processed in 6 micro-batches |
| Duplicates after replay and restart | **0** |
| Records in HBase / PostgreSQL | 10,000 / 10,000 |

**Why is latency about 2.7 s?** Spark runs every 5 s, so a tweet waits on average half of that (~2.5 s) plus a little processing time.

---

## 11. What every file and folder is for

```
C:\code\realtimetwitteranalysis\
│
├── download_dataset.py        Downloads Sentiment140, samples 10,000 tweets → data/tweets.csv
├── docker-compose.yml         Defines all containers: kafka, kafka-init, postgres, hbase, spark
├── .env                       Passwords and settings (NOT uploaded to GitHub)
├── .env.example               Template of .env without the real password
│
├── data/tweets.csv            The 10,000-tweet sample
│
├── producer/
│   ├── producer.py            Sends tweets to Kafka (--rate, --limit options)
│   └── requirements.txt       Python packages needed
│
├── spark-streaming/           The Scala Spark project
│   ├── build.sbt              Library versions (Spark 3.5.2, Scala 2.12, Kafka connector, JDBC, HBase)
│   ├── src/main/scala/SentimentProcessor.scala   The streaming job (read, parse, score, write)
│   ├── src/main/scala/SentimentAnalyzer.scala    Text cleaning + sentiment scoring rules
│   ├── src/main/resources/lexicon.txt            VADER word list
│   ├── src/test/scala/SentimentAnalyzerSpec.scala  6 unit tests
│   └── target/scala-2.12/sentiment-pipeline.jar  The built program Spark runs
│
├── hbase/init.hbase           Creates HBase namespace + table
├── postgres/init.sql          Creates PostgreSQL tables + views
├── tests/validate.sql         Checks: counts, labels, duplicates, trend
│
├── scripts/
│   ├── start.ps1              Starts everything in the right order
│   ├── stop.ps1               Stops everything (-Wipe = delete all data)
│   ├── validate.ps1           Prints all checks for both databases
│   ├── build-jar.ps1          Rebuilds the Spark jar (after code changes)
│   └── common.ps1             Helper functions used by the scripts
│
├── dashboard/
│   ├── SentimentDashboard.pbix    The finished Power BI dashboard
│   ├── build_report.py            Generates the dashboard design/theme
│   ├── sentiment.pbids            Double-click: opens Power BI already connected
│   ├── measures.dax               DAX formulas
│   ├── sentiment_theme.json       Colour theme
│   └── README.md                  Manual Power BI steps
│
├── report/
│   ├── Course_Project_Report.docx  The project report (Word)
│   ├── Course_Project_Report.pdf   PDF preview of the report
│   └── build_docx.py, gen_figures.py, finalize_docx.ps1, figures/   (how the report was made)
│
├── presentation/
│   └── Project_Presentation.pptx   The 12-slide presentation
│
├── checkpoints/               Spark's "where did I stop" memory (auto-created)
├── tools/                     Portable Java 17 + sbt (for building the jar)
├── venv/                      Python virtual environment
├── docs/                      The original build-guide PDF
│
├── README.md                  Short technical overview
├── HOW_TO_RUN.md              Short run guide
├── AGENTS.md                  Checklist with proof of each phase
└── PROJECT_EXPLAINED.md       ← this file
```

---

## 12. HOW TO RUN IT (step by step)

> All commands are typed in **PowerShell**. You don't need to type the `#` comments.

### 12.1 One-time setup (ALREADY DONE on this laptop)
You only need this on a **new** computer.

| # | What | How |
|---|---|---|
| 1 | WSL2 | Open PowerShell **as Administrator**: `wsl --install --no-distribution`, then restart the PC |
| 2 | Docker Desktop | `winget install -e --id Docker.DockerDesktop`, open it once and accept the terms |
| 3 | Python packages | `py -m venv venv` then `.\venv\Scripts\pip install -r producer\requirements.txt` |
| 4 | Dataset | `.\venv\Scripts\python download_dataset.py`, which creates `data\tweets.csv` |
| 5 | Spark jar | `.\scripts\build-jar.ps1` (needs Java 17 + sbt; on this PC they're in `tools\`) |
| 6 | Power BI Desktop | From the Microsoft Store |
| 7 | Settings file | Copy `.env.example` to `.env` (start.ps1 does it automatically) |

### 12.2 Every time you want to run it

**Step 1: Open PowerShell in the project folder**
```powershell
cd C:\code\realtimetwitteranalysis
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```
(The second line allows scripts to run in this window only.)

**Step 2: (Optional) Start from empty, recommended before a demo**
```powershell
.\scripts\stop.ps1 -Wipe
```

**Step 3: Start everything**
```powershell
.\scripts\start.ps1
```
What it does: starts Docker if needed, starts PostgreSQL, Kafka and HBase, **waits until they are healthy**, creates the Kafka topic and HBase table, then starts Spark.
Wait for: **`Spark job is running and waiting for data`** (takes 1–2 minutes).

**Step 4: Open the dashboard**
Double-click `dashboard\SentimentDashboard.pbix`. If it asks for a password: **Database** tab, user `sentiment`, password `Sentiment2026`.
Make sure **Page refresh is On (5 seconds)**: click an empty spot on the canvas → paintbrush (Format page) → Page refresh.

**Step 5: (Optional) Watch Spark working, in a 2nd PowerShell window**
```powershell
docker logs -f spark
```
Every 5 seconds you'll see lines like:
`[batch 6] rows=100 | negative=27(avg -0.45), neutral=26(avg 0.0), positive=47(avg 0.55)`
(Press Ctrl+C to stop watching; Spark keeps running.)

**Step 6: Send the tweets, in a 3rd PowerShell window**
```powershell
cd C:\code\realtimetwitteranalysis
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
python producer\producer.py --rate 20
```
| Option | Meaning |
|---|---|
| `--rate 20` | 20 tweets per second (all 10,000 take ~8 minutes, good for a live demo) |
| `--rate 100` | ~2 minutes |
| `--rate 0` | as fast as possible |
| `--limit 50` | send only 50 tweets (quick test) |

Now watch the Power BI numbers go up every 5 seconds.

**Step 7: Check the results**
```powershell
.\scripts\validate.ps1
```
Expected after all 10,000: total **10000**, positive/negative/neutral all present, duplicates **0**, HBase count **10000**.

**Step 8: Stop**
```powershell
.\scripts\stop.ps1          # stop but KEEP the data
.\scripts\stop.ps1 -Wipe    # stop and DELETE all data
```

### 12.3 Useful extra commands
```powershell
docker compose ps                                   # are all services running/healthy?
docker compose exec postgres psql -U sentiment -d sentiment -c "SELECT * FROM sentiment_summary;"
docker compose exec postgres psql -U sentiment -d sentiment -c "SELECT * FROM latest_tweets LIMIT 5;"
docker compose exec hbase bash -c "echo \"scan 'sentiment:tweets', {LIMIT => 2}\" | /hbase/bin/hbase shell -n"
docker compose restart spark                        # restart only Spark
```

### 12.4 Web pages you can open while it runs
| What | Address |
|---|---|
| HBase Master UI | http://localhost:16010 |
| Spark UI (jobs, batches) | http://localhost:4040 |

### 12.5 If you change code
| You changed… | Do this |
|---|---|
| Scala code (`spark-streaming/…`) | `.\scripts\build-jar.ps1` then `docker compose restart spark` |
| Producer (`producer.py`) | Nothing, just run it again |
| Report text (`report/build_docx.py`) | `.\venv\Scripts\python report\build_docx.py` then `powershell -ExecutionPolicy Bypass -File report\finalize_docx.ps1` |
| Slides (`presentation/build_ppt_simple.py`) | `.\venv\Scripts\python presentation\build_ppt_simple.py` (close the .pptx in PowerPoint first) |

---

## 13. How to give the demo

**Before the demo (5 minutes earlier)**
1. Plug in the laptop and **turn off sleep** (sleep can crash HBase).
2. Start Docker Desktop.
3. Run `.\scripts\stop.ps1 -Wipe`, then `.\scripts\start.ps1`.
4. Open `SentimentDashboard.pbix` (it will show empty/zero values).
5. Have three PowerShell windows ready (start, logs, producer).

**During the demo (~10 minutes)**
| # | Show | Say |
|---|---|---|
| 1 | The architecture slide / `README.md` | "Tweets go into Kafka, Spark scores them, results go to HBase and PostgreSQL, and Power BI reads PostgreSQL." |
| 2 | `docker compose ps` | "All big data services run in Docker containers and are healthy." |
| 3 | The empty Power BI dashboard | "Nothing has been processed yet." |
| 4 | Run `python producer\producer.py --rate 20` | "We replay 10,000 real tweets as a simulated live stream." |
| 5 | `docker logs -f spark` | "Every 5 seconds Spark processes a micro-batch and prints the label counts." |
| 6 | Power BI | "The numbers and charts update every 5 seconds." |
| 7 | http://localhost:16010 + `.\scripts\validate.ps1` | "Both HBase and PostgreSQL have the same count and zero duplicates." |
| 8 | Run `python producer\producer.py --limit 100` again, then validate | "We sent 100 tweets again, and the count does not change. That's idempotency." |
| 9 | `docker compose restart spark`, then validate | "Restart-safe thanks to checkpoints; still no duplicates." |
| 10 | Limitations slide | Simulated stream, single machine, lexicon baseline. |

---

## 14. Troubleshooting

| Problem | Solution |
|---|---|
| `docker` is not recognised | Close and reopen PowerShell. (Scripts handle this automatically.) |
| "running scripts is disabled" | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| Docker Desktop not running | Open Docker Desktop and wait until it says "Engine running" |
| HBase shows "unhealthy" (often after the PC slept) | Run `.\scripts\start.ps1` again; it restarts HBase automatically and data is kept |
| Producer: connection refused / timeout | Run `.\scripts\start.ps1` first; check `docker compose ps` shows kafka healthy |
| Spark not processing | `docker logs spark` to see the error; `docker compose restart spark` |
| Power BI asks for password | Database tab, user `sentiment`, password `Sentiment2026` |
| Power BI cards blank / `--` | Press **Esc** to un-select a clicked row; or **Home → Refresh** |
| Power BI not updating | Check Page refresh is On; check the producer is running |
| Port 5432 already in use | Another PostgreSQL is installed; change `POSTGRES_PORT` in `.env` |
| Want a totally fresh start | `.\scripts\stop.ps1 -Wipe` then `.\scripts\start.ps1` |
| Cannot overwrite .pptx / .docx | Close the file in PowerPoint/Word first |

---

## 15. Limitations (be honest about these)

1. **Simulated stream:** we replay 2009 tweets; it is not live Twitter data (the live X API is paid).
2. **Single machine:** Kafka, Spark, HBase and PostgreSQL each run as one node; not highly available.
3. **Lexicon method:** English only, cannot understand sarcasm ("great, my phone broke again"), misses slang/misspellings, and neutral is just "score near 0".
4. **Original labels are imperfect:** they came from emoticons, so 71.7 % is agreement, not accuracy.
5. **Power BI refreshes every 5 seconds**, not instantly, and it reads only PostgreSQL (not HBase).

---

## 16. Viva questions and answers

**Q1. What is the main objective of your project?**
To build an end-to-end, near-real-time pipeline that ingests tweets as a stream, classifies their sentiment, stores results in a NoSQL and an SQL database, and shows them on a live dashboard.

**Q2. Why Kafka? Why not send tweets directly to Spark?**
Kafka is a buffer that stores messages durably. It decouples producer and consumer: if Spark is slow or restarts, no messages are lost, because Kafka keeps them and Spark continues from its saved position. It also supports partitions for parallel processing.

**Q3. What is a partition? Why 3?**
A topic is split into partitions (lanes) so several consumers can read in parallel. We used 3 to show partitioning; tweets with the same key (tweet_id) always go to the same partition.

**Q4. What is KRaft?**
Kafka's built-in metadata/coordination mode that replaces ZooKeeper, which makes the setup simpler.

**Q5. What is a micro-batch?**
Spark Structured Streaming collects the data that arrived in a short interval (our trigger: 5 seconds) and processes it as a small batch. Repeating this gives near-real-time processing.

**Q6. Why Spark Structured Streaming?**
It treats a stream like an ever-growing table, supports SQL-like operations, has built-in Kafka support, gives fault tolerance through checkpoints, and can scale to a cluster without code changes.

**Q7. Why Scala?**
Spark is written in Scala, so it's Spark's native language; the project specification required it. We also wrote the sentiment classifier in Scala because no official VADER library exists for Scala.

**Q8. Is your sentiment model machine learning?**
No. It's a **rule-based, lexicon-based** classifier (VADER-style). Each word has a score from a word list; we apply rules for negation, intensifiers, "but" and "!", then normalise with c = s/√(s²+15). Nothing is trained.

**Q9. How do you get a neutral class if the dataset has only positive/negative?**
From the score: anything between −0.05 and 0.05 is neutral. The original label is kept separately for comparison only.

**Q10. What does 71.7 % mean? Is it accuracy?**
It's **agreement**: on tweets where we predicted positive or negative, our label matched the original label 71.7 % of the time. It isn't accuracy, because the original labels are 2-class and were auto-generated from emoticons.

**Q11. Why two databases?**
HBase is the NoSQL operational store, good for huge volumes and look-up by key. PostgreSQL is the analytical store: SQL views make aggregates easy and Power BI can query it directly (Power BI cannot read HBase).

**Q12. What is HBase's row key and why tweet_id?**
The row key is the unique identifier of a row. Using tweet_id means writing the same tweet again overwrites the same row, so there are no duplicates (idempotent).

**Q13. What is an upsert / ON CONFLICT?**
"Insert, or update if it already exists." `INSERT … ON CONFLICT (tweet_id) DO UPDATE` guarantees one row per tweet even if a batch is written twice.

**Q14. How is fault tolerance achieved?**
Spark checkpoints store the Kafka offsets after each batch, so after a restart Spark continues from the last position. If a batch is reprocessed, idempotent writes (HBase row-key puts + PostgreSQL upsert) prevent duplicates. Result: effectively exactly-once output. We proved it: 10,020 messages gave 10,000 rows, and a restart gave 0 duplicates.

**Q15. What is a checkpoint?**
A folder where Spark saves its progress (which Kafka offsets it has processed) so it can resume correctly after a restart.

**Q16. What is DirectQuery?**
A Power BI mode where every visual sends a query to the database at view time instead of using an imported copy, so data is always current. Combined with automatic page refresh (every 5 s) the dashboard updates live.

**Q17. Why Docker?**
Kafka, Spark and HBase are designed for Linux. Docker runs them in containers on Windows with one command, on one shared network, with health checks and a reproducible setup.

**Q18. Why are there two Kafka listeners?**
The producer runs on Windows and must use `localhost:9092`; Spark runs inside Docker and must use `kafka:29092`. One address can't work for both, so we configured two.

**Q19. What is the latency and why?**
Mean 2.70 s from producing to storing. With a 5-second trigger, a tweet waits on average about half the interval before its batch starts, plus processing time.

**Q20. What was the throughput?**
About 92 tweets/second at a producer rate of 100 msg/s (≈ 459 rows per 5-second batch). A 10,000-message burst was processed in 6 micro-batches (max 2,000 messages per batch).

**Q21. Why `ingested_at` instead of the original tweet date?**
The tweets are from 2009; a trend chart on those dates would be meaningless for a "live" demo. `ingested_at` is the time Spark processed the tweet. The original date is still stored.

**Q22. What happens if a message is malformed?**
Spark parses JSON with a fixed schema; records missing tweet_id or text are counted, logged and dropped.

**Q23. How would you scale this up?**
Add Kafka brokers and partitions, run Spark on a cluster (more executors), add HBase region servers, all without changing application code. Deploy on Kubernetes or the cloud.

**Q24. What would you improve?**
Live X API, a trained/transformer model (e.g. BERT), multilingual support, multi-node deployment, topic/entity extraction, monitoring (Prometheus/Grafana), security (TLS, authentication).

**Q25. Biggest problems you faced?**
- Running Spark on Windows (solved by running it in Docker)
- Kafka addresses for host vs containers (two listeners)
- HBase hostnames (only use HBase from inside Docker)
- No Scala VADER library (wrote our own)
- Duplicates on restart (checkpoints + upserts)
- HBase crashing after laptop sleep (auto-restart in start.ps1)

---

## 17. Glossary

| Term | Simple meaning |
|---|---|
| **Pipeline** | A chain of steps that data passes through automatically |
| **Stream / streaming** | Data that keeps arriving continuously, processed as it comes |
| **Producer** | Program that sends messages into Kafka |
| **Consumer** | Program that reads messages from Kafka (here: Spark) |
| **Topic** | A named channel in Kafka (ours: `tweets`) |
| **Partition** | One lane of a topic; allows parallel processing |
| **Offset** | The position number of a message in a partition |
| **Micro-batch** | Small group of messages Spark processes together (every 5 s) |
| **Trigger** | How often Spark starts a micro-batch (5 seconds) |
| **foreachBatch** | Spark feature that hands each micro-batch to our own code so we can write it anywhere |
| **Checkpoint** | Saved progress so Spark can resume after a restart |
| **Idempotent** | Doing it twice gives the same result as doing it once |
| **Upsert** | Insert, or update if it already exists |
| **Row key** | The unique ID of a row in HBase |
| **Column family** | A group of columns in HBase (ours: `d`) |
| **NoSQL** | Non-relational database (no fixed tables/joins), built for scale |
| **View** | A saved SQL query that behaves like a table |
| **Lexicon** | A word list with a score for each word |
| **Compound score** | One number from −1 (very negative) to +1 (very positive) |
| **Fat jar** | One .jar file that contains our code plus its libraries |
| **Container** | A lightweight isolated "box" running one program (Docker) |
| **Health check** | Docker's regular test that a service is working |
| **DirectQuery** | Power BI asks the database live for each chart |
| **DAX** | Power BI's formula language |
| **Latency** | Delay between sending a tweet and it being stored |
| **Throughput** | How many tweets are processed per second |
