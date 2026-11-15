"""
Download Sentiment140, normalise it to one schema and save a reproducible
10,000-row sample (5,000 negative + 5,000 positive) to data/tweets.csv (UTF-8).

Source order:
  1. Hugging Face  stanfordnlp/sentiment140  (Parquet export, named columns, no tweet id)
  2. Stanford ZIP  cs.stanford.edu/people/alecmgo/trainingandtestdata.zip (headerless, latin-1)
  3. Manual       any Sentiment140 CSV already placed in data/ (e.g. from Kaggle)

Output columns: tweet_id, original_label, original_date, user, text
"""
import glob
import io
import os
import sys
import zipfile

import pandas as pd
import requests

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT, "data")
OUT = os.path.join(DATA_DIR, "tweets.csv")
PER_CLASS = 5000
SEED = 42
STANFORD_COLS = ["target", "id", "date", "flag", "user", "text"]
HF_PARQUET_API = "https://huggingface.co/api/datasets/stanfordnlp/sentiment140/parquet/sentiment140/train"
STANFORD_ZIP = "https://cs.stanford.edu/people/alecmgo/trainingandtestdata.zip"


def from_huggingface() -> pd.DataFrame:
    print("[1] Trying Hugging Face parquet export ...")
    urls = requests.get(HF_PARQUET_API, timeout=30).json()
    if not isinstance(urls, list) or not urls:
        raise RuntimeError(f"unexpected HF response: {str(urls)[:200]}")
    frames = []
    for u in urls:
        print("    downloading", u)
        r = requests.get(u, timeout=300)
        r.raise_for_status()
        frames.append(pd.read_parquet(io.BytesIO(r.content)))
    df = pd.concat(frames, ignore_index=True)
    print("    actual columns:", list(df.columns))
    df = df.rename(columns={"sentiment": "original_label", "date": "original_date"})
    df["tweet_id"] = None  # HF copy has no id -> generated later
    return df


def from_stanford_zip() -> pd.DataFrame:
    print("[2] Trying Stanford ZIP ...")
    r = requests.get(STANFORD_ZIP, timeout=600)
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        name = [n for n in z.namelist() if n.startswith("training")][0]
        with z.open(name) as f:
            return read_stanford_csv(f)


def read_stanford_csv(f) -> pd.DataFrame:
    df = pd.read_csv(f, header=None, names=STANFORD_COLS, encoding="latin-1")
    print("    actual columns:", list(df.columns))
    return df.rename(columns={"target": "original_label", "id": "tweet_id", "date": "original_date"})


def from_manual() -> pd.DataFrame:
    print("[3] Looking for a manually downloaded CSV in data/ ...")
    for path in glob.glob(os.path.join(DATA_DIR, "*.csv")):
        if os.path.basename(path) != "tweets.csv":
            print("    using", path)
            return read_stanford_csv(path)
    raise RuntimeError("no manual CSV found")


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    df = None
    for loader in (from_huggingface, from_stanford_zip, from_manual):
        try:
            df = loader()
            break
        except Exception as e:  # noqa: BLE001
            print(f"    failed: {e}")
    if df is None:
        sys.exit(
            "All sources failed. Download 'Sentiment140 dataset with 1.6 million tweets' from Kaggle,\n"
            "unzip it and put training.1600000.processed.noemoticon.csv in data/, then re-run."
        )

    df = df[df["original_label"].isin([0, 4])].copy()
    df["original_label"] = df["original_label"].astype(int)
    # stable id: original id if present, else the row position in the source file
    if df["tweet_id"].isna().all():
        df["tweet_id"] = [f"r{i:07d}" for i in df.index]
    df["tweet_id"] = df["tweet_id"].astype(str)
    df = df.drop_duplicates(subset="tweet_id")

    parts = [df[df["original_label"] == lbl].sample(n=PER_CLASS, random_state=SEED) for lbl in (0, 4)]
    sample = (
        pd.concat(parts)
        .sample(frac=1, random_state=SEED)
        .reset_index(drop=True)
    )[["tweet_id", "original_label", "original_date", "user", "text"]]

    sample.to_csv(OUT, index=False, encoding="utf-8")
    print(f"\nSaved {OUT}")
    print("Rows:", len(sample))
    print("Class counts:\n" + sample["original_label"].value_counts().sort_index().to_string())
    print("Columns:", list(sample.columns))


if __name__ == "__main__":
    main()
