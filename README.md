# Real-Time Twitter Sentiment Analysis Pipeline

An end-to-end real-time data processing pipeline that analyzes Twitter sentiment using **Apache Kafka, Spark Structured Streaming, HBase, PostgreSQL, and Power BI**.

## Overview

This project implements a real-time sentiment analysis pipeline that processes Twitter data, classifies tweets into positive, negative, and neutral categories, stores the processed results in distributed and relational databases, and visualizes sentiment trends through an interactive Power BI dashboard.

The system uses Apache Kafka for data ingestion and Apache Spark Structured Streaming for real-time processing. Sentiment classification is performed using a custom VADER-inspired lexicon-based algorithm implemented in Scala.

Since a free live Twitter data feed is unavailable, the project replays 10,000 real tweets from the Sentiment140 dataset as a simulated live stream.

## Architecture

```text
       Sentiment140 Dataset
          (10,000 Tweets)
                 |
                 v
       Python Kafka Producer
                 |
                 v
          Apache Kafka
          (3 Partitions)
                 |
                 v
     Spark Structured Streaming
          (Scala / Spark)
                 |
          Text Processing
                 |
        Sentiment Analysis
                 |
          +------+------+
          |             |
          v             v
        HBase       PostgreSQL
       (NoSQL)       (SQL)
                        |
                        v
                   Power BI
                    Dashboard
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Dataset handling and Kafka producer |
| Apache Kafka | Real-time message ingestion |
| Apache Spark | Stream processing |
| Scala | Streaming logic and sentiment classification |
| Apache HBase | NoSQL storage for processed tweets |
| PostgreSQL | Relational storage and analytical queries |
| Power BI | Interactive sentiment dashboard |
| Docker & Docker Compose | Containerization and service management |
| VADER Lexicon | Rule-based sentiment scoring |

## Key Features

- **Real-Time Data Ingestion:** Python producer streams tweets into Kafka.
- **Stream Processing:** Spark Structured Streaming processes incoming tweets in 5-second micro-batches.
- **Text Preprocessing:** Removes URLs, mentions, unnecessary symbols, and extra spaces.
- **Sentiment Classification:** Classifies tweets as positive, negative, or neutral using a VADER-inspired lexicon-based algorithm.
- **Dual Database Storage:** Stores processed tweets in HBase and PostgreSQL.
- **Fault Tolerance:** Uses Spark checkpoints and idempotent database writes to prevent duplicate records.
- **Interactive Dashboard:** Power BI visualizes sentiment distribution, trends, average scores, and recent tweets.

## Dataset

**Dataset:** Sentiment140

- Originally contains approximately 1.6 million tweets.
- Contains positive and negative sentiment labels.
- 10,000 tweets are sampled for this project.
- 5,000 positive and 5,000 negative tweets are selected.
- Random seed 42 ensures reproducibility.

Dataset source: [Sentiment140 – Stanford University](https://cs.stanford.edu/people/alecmgo/trainingandtestdata.zip)

## Sentiment Analysis

The project implements a custom VADER-inspired, lexicon-based sentiment analysis algorithm in Scala.

Each word is assigned a sentiment score using a predefined lexicon. Additional rules account for:

- Negation (e.g., "not good")
- Intensifiers (e.g., "very good")
- Dampeners
- Contrastive conjunctions such as "but"
- Exclamation marks

The compound sentiment score is normalized between -1 and +1:

`compound = s / sqrt(s² + 15)`

Where `s` represents the sum of adjusted word scores.

Classification thresholds:

| Compound Score | Sentiment |
|---|---|
| >= 0.05 | Positive |
| <= -0.05 | Negative |
| Between -0.05 and 0.05 | Neutral |

## Database Design

The pipeline uses two databases for different purposes.

**Apache HBase**
- Stores every processed tweet.
- Uses `tweet_id` as the row key.
- Supports efficient record retrieval.
- Repeated writes overwrite existing rows.

**PostgreSQL**
- Stores processed tweets in the `processed_tweets` table.
- Uses `tweet_id` as the primary key.
- Uses SQL views for sentiment aggregation and reporting.
- Provides data directly to Power BI through DirectQuery.

## Power BI Dashboard

The dashboard provides an interactive view of processed Twitter sentiment.

Dashboard components include:

- KPI cards for total, positive, negative, and neutral tweets.
- Average sentiment score.
- Donut chart showing sentiment distribution.
- Line chart showing tweets processed per minute.
- Gauge visualizing average sentiment.
- Table displaying the latest processed tweets.

The dashboard uses PostgreSQL DirectQuery with automatic page refresh configured at 5-second intervals.

## Performance Results

The pipeline was evaluated using 10,000 tweets.

| Metric | Result |
|---|---:|
| Total Tweets Processed | 10,000 |
| Positive Tweets | 4,680 (46.8%) |
| Negative Tweets | 2,663 (26.6%) |
| Neutral Tweets | 2,657 (26.6%) |
| Average Sentiment Score | 0.139 |
| Sentiment Agreement | 71.7% |
| Processing Throughput | ~92 tweets/second |
| Mean End-to-End Latency | 2.70 seconds |
| Duplicate Records | 0 |

*Note: The 71.7% figure represents agreement with the original dataset labels on non-neutral predictions, not true three-class model accuracy.*

## Getting Started

### Prerequisites

- Windows 10/11
- Python
- Docker Desktop
- WSL2
- Java 17
- Power BI Desktop
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Riteeshakammakatla/realtimedata.git
cd realtimedata
```

### 2. Configure Environment Variables

Create a `.env` file using the provided template:

```powershell
Copy-Item .env.example .env
```

Configure the required database credentials and application settings in `.env`.

### 3. Install Python Dependencies

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r producer\requirements.txt
```

### 4. Download the Dataset

```powershell
python download_dataset.py
```

This downloads and prepares the 10,000-tweet dataset.

### 5. Start the Infrastructure

Allow PowerShell scripts to execute in the current session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Start the pipeline:

```powershell
.\scripts\start.ps1
```

The script starts Kafka, Spark, HBase, and PostgreSQL using Docker Compose.

### 6. Run the Kafka Producer

Open another PowerShell terminal and execute:

```powershell
.\venv\Scripts\Activate.ps1
python producer\producer.py --rate 20
```

This sends tweets to Kafka at approximately 20 messages per second.

### 7. Monitor Stream Processing

```powershell
docker logs -f spark
```

Spark processes incoming tweets in 5-second micro-batches.

### 8. Validate Results

```powershell
.\scripts\validate.ps1
```

This validates the processed records and checks for duplicates in both databases.

### 9. Stop the Pipeline

```powershell
.\scripts\stop.ps1
```

To stop the services and remove stored data:

```powershell
.\scripts\stop.ps1 -Wipe
```

## Limitations

- Uses a simulated stream of historical tweets rather than a live Twitter/X API feed.
- Runs on a single machine rather than a distributed production cluster.
- Uses an English lexicon-based algorithm, which has limitations with sarcasm, slang, and contextual meaning.
- Original dataset labels are automatically generated from emoticons and are not perfect ground truth.
- Dashboard updates at 5-second intervals rather than instantaneously.

## Future Enhancements

- Integrate a live Twitter/X API feed.
- Experiment with transformer-based sentiment models such as BERT.
- Introduce multilingual sentiment analysis.
- Deploy Kafka, Spark, and HBase across multiple nodes.
- Add topic extraction and entity recognition.
- Integrate monitoring using Prometheus and Grafana.

## Contributors

- **Sathwika Konatam**
- **Riteesha Kammakatla**
- **RamyaShree Chitikela**

**Project Guide:** Sriramulu Bojjagani  
Department of Computer Science and Engineering  
SRM University AP

---

**Built as a Big Data Analytics course project using Apache Kafka, Spark Structured Streaming, HBase, PostgreSQL, and Power BI.**
