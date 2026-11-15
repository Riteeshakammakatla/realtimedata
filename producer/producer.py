"""
Replays data/tweets.csv into Kafka as a simulated live stream.

    python producer/producer.py                 # all 10,000 rows at ~10 msg/s
    python producer/producer.py --rate 100      # faster demo (~2 min)
    python producer/producer.py --limit 20      # quick test
"""
import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime, timezone

from confluent_kafka import Producer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_env(path=os.path.join(ROOT, ".env")):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip())


def main():
    load_env()
    p = argparse.ArgumentParser(description="Replay tweets into Kafka")
    p.add_argument("--file", default=os.path.join(ROOT, "data", "tweets.csv"))
    p.add_argument("--bootstrap", default=os.environ.get("KAFKA_BOOTSTRAP_HOST", "localhost:9092"))
    p.add_argument("--topic", default=os.environ.get("KAFKA_TOPIC", "tweets"))
    p.add_argument("--rate", type=float, default=10.0, help="messages per second (0 = as fast as possible)")
    p.add_argument("--limit", type=int, default=0, help="send only the first N rows (0 = all)")
    args = p.parse_args()

    producer = Producer({"bootstrap.servers": args.bootstrap, "acks": "all", "linger.ms": 5})
    stats = {"ok": 0, "err": 0}

    def on_delivery(err, msg):
        if err is not None:
            stats["err"] += 1
            print(f"DELIVERY ERROR key={msg.key()}: {err}", file=sys.stderr)
        else:
            stats["ok"] += 1

    delay = 1.0 / args.rate if args.rate > 0 else 0
    sent = 0
    start = time.time()
    print(f"Producing to {args.bootstrap} topic '{args.topic}' at {args.rate or 'max'} msg/s ...")
    try:
        with open(args.file, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if args.limit and sent >= args.limit:
                    break
                msg = {
                    "tweet_id": row["tweet_id"],
                    "original_label": int(row["original_label"]),
                    "original_date": row["original_date"],
                    "user": row["user"],
                    "text": row["text"],
                    "produced_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                }
                while True:
                    try:
                        producer.produce(args.topic, key=row["tweet_id"],
                                         value=json.dumps(msg, ensure_ascii=False).encode("utf-8"),
                                         on_delivery=on_delivery)
                        break
                    except BufferError:
                        producer.poll(0.5)
                sent += 1
                producer.poll(0)
                if sent % 500 == 0:
                    print(f"  sent {sent} (delivered {stats['ok']}, errors {stats['err']})")
                if delay:
                    time.sleep(delay)
    except KeyboardInterrupt:
        print("\nInterrupted - flushing ...")
    finally:
        producer.flush(30)
        secs = time.time() - start
        print(f"Done. sent={sent} delivered={stats['ok']} errors={stats['err']} in {secs:.1f}s")


if __name__ == "__main__":
    main()
