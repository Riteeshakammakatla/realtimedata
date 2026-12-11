"""Generates the report figures (PNG, 200 dpi) from the real pipeline results."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#555555", "axes.titleweight": "bold"})
POS, NEG, NEU, NAVY, ACC = "#2E9E5B", "#D64545", "#8A94A6", "#1B2A41", "#2F6FB0"
LABEL_COL = {"positive": POS, "negative": NEG, "neutral": NEU}


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------- data measured from the running pipeline (PostgreSQL / Spark logs) -------------
labels = {"positive": 4680, "negative": 2663, "neutral": 2657}
hist = [139, 514, 908, 721, 2986, 350, 823, 1533, 1255, 771]           # 10 buckets over [-1, 1]
cmp_ = {0: {"negative": 2152, "neutral": 1284, "positive": 1564},
        4: {"negative": 511, "neutral": 1373, "positive": 3116}}
batches = {11: 466, 12: 460, 13: 459, 14: 457, 15: 446, 16: 460, 17: 463, 18: 465, 19: 456, 20: 461,
           21: 451, 22: 302}
minute = {"11:56": {"negative": 621, "neutral": 625, "positive": 1120},
          "11:57": {"negative": 1474, "neutral": 1450, "positive": 2575},
          "11:58": {"negative": 568, "neutral": 582, "positive": 985}}


def box(ax, x, y, w, h, title, sub, color, txt="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=color, ec="none"))
    ax.text(x + w / 2, y + h * 0.62, title, ha="center", va="center", color=txt, fontsize=10.5,
            fontweight="bold")
    ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", color=txt, fontsize=8)


def arrow(ax, a, b, label=None, off=(0, 0)):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=14, lw=1.6, color="#444444"))
    if label:
        ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], label, fontsize=7.5,
                ha="center", va="center", color="#333333",
                bbox=dict(fc="white", ec="none", pad=0.5))


# Figure 1: system architecture
fig, ax = plt.subplots(figsize=(10, 5.6))
ax.set_xlim(0, 10); ax.set_ylim(0, 5.6); ax.axis("off")
ax.add_patch(FancyBboxPatch((2.05, 0.95), 7.8, 4.45, boxstyle="round,pad=0.02,rounding_size=0.1",
                            fc="#EEF2F7", ec="#9AA8BA", ls="--"))
ax.text(9.75, 5.25, "Docker network  'sentiment-net'", ha="right", fontsize=8.5, color="#4A5A70",
        style="italic")
box(ax, 0.1, 4.0, 1.75, 0.95, "Sentiment140", "tweets.csv (10,000)", "#6B7A8F")
box(ax, 0.1, 2.35, 1.75, 0.95, "Python Producer", "confluent-kafka", "#4E6A8C")
box(ax, 2.4, 2.35, 2.0, 0.95, "Apache Kafka", "KRaft · topic 'tweets' · 3 part.", NAVY)
box(ax, 5.0, 2.35, 2.3, 0.95, "Spark Structured", "Streaming (Scala) · 5 s batches", "#B5651D")
box(ax, 7.75, 3.75, 1.95, 0.95, "Apache HBase", "sentiment:tweets (NoSQL)", "#7B5EA7")
box(ax, 7.75, 1.2, 1.95, 0.95, "PostgreSQL 16", "processed_tweets + views", ACC)
box(ax, 4.55, 0.05, 2.6, 0.8, "Power BI Desktop", "DirectQuery · auto refresh 5 s", "#C9A227", txt=NAVY)
arrow(ax, (0.98, 4.0), (0.98, 3.3), "replay")
arrow(ax, (1.85, 2.82), (2.4, 2.82), "JSON", off=(0, 0.22))
arrow(ax, (4.4, 2.82), (5.0, 2.82), "pull", off=(0, 0.22))
arrow(ax, (7.3, 3.05), (7.75, 4.1), "puts (row key\n= tweet_id)", off=(-0.35, 0.25))
arrow(ax, (7.3, 2.6), (7.75, 1.8), "JDBC upsert", off=(-0.55, -0.15))
arrow(ax, (7.75, 1.45), (7.15, 0.6), "DirectQuery SQL", off=(0.75, -0.1))
ax.text(6.15, 3.5, "parse → clean → score → label", ha="center", fontsize=8, color="#7A3E0A")
save(fig, "fig1_architecture.png")

# Figure 2: per-micro-batch processing steps
steps = [("Read", "Kafka source\nstartingOffsets"), ("Parse", "from_json +\nschema"),
         ("Clean", "URLs, @user, #,\nrepeats, case"), ("Score", "lexicon UDF\ncompound"),
         ("Label", "±0.05\nthresholds"), ("Timestamp", "ingested_at\n(UTC)"),
         ("Sink", "foreachBatch\nHBase + PG")]
fig, ax = plt.subplots(figsize=(10, 2.2))
ax.set_xlim(0, 10.5); ax.set_ylim(0, 2.2); ax.axis("off")
w = 1.25
for i, (t, s) in enumerate(steps):
    x = 0.1 + i * 1.48
    col = NAVY if i in (0, 6) else "#B5651D"
    box(ax, x, 0.55, w, 1.15, t, s, col)
    if i < len(steps) - 1:
        arrow(ax, (x + w, 1.12), (x + 1.48, 1.12))
ax.text(5.25, 0.15, "Checkpoint (offsets + state) written after every micro-batch → exactly-once progress tracking",
        ha="center", fontsize=8.5, style="italic", color="#444444")
save(fig, "fig2_processing.png")

# Figure 3: label distribution
fig, ax = plt.subplots(figsize=(6.4, 3.6))
order = ["positive", "negative", "neutral"]
vals = [labels[k] for k in order]
bars = ax.bar(order, vals, color=[LABEL_COL[k] for k in order], width=0.55)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 60, f"{v:,}\n({v / 100:.1f}%)", ha="center", fontsize=9)
ax.set_ylabel("Number of tweets"); ax.set_ylim(0, 5600)
ax.set_xlabel("Sentiment label assigned by the lexicon classifier")
save(fig, "fig3_labels.png")

# Figure 4: score histogram
fig, ax = plt.subplots(figsize=(7.2, 3.6))
edges = [-1 + 0.2 * i for i in range(11)]
cols = [NEG if e < -0.05 else (POS if e >= 0.0 and i != 4 else NEU) for i, e in enumerate(edges[:-1])]
cols[4] = NEU; cols[5] = POS
ax.bar([e + 0.1 for e in edges[:-1]], hist, width=0.18, color=cols)
for e, v in zip(edges[:-1], hist):
    ax.text(e + 0.1, v + 40, str(v), ha="center", fontsize=8)
ax.set_xticks(edges); ax.set_xticklabels([f"{e:.1f}" for e in edges])
ax.set_xlabel("Compound sentiment score (bucket width 0.2)"); ax.set_ylabel("Number of tweets")
ax.text(-0.1, 2700, "bucket [-0.2, 0.0) contains\nall 2,657 neutral (score≈0)", fontsize=8, ha="right",
        color="#444444")
save(fig, "fig4_scores.png")

# Figure 5: original vs lexicon
fig, ax = plt.subplots(figsize=(7.2, 3.6))
groups = ["Original label 0\n(negative)", "Original label 4\n(positive)"]
x = range(2); bw = 0.25
for j, lab in enumerate(order[::-1][::-1]):
    pass
for j, lab in enumerate(["negative", "neutral", "positive"]):
    v = [cmp_[0][lab], cmp_[4][lab]]
    bs = ax.bar([i + (j - 1) * bw for i in x], v, width=bw, color=LABEL_COL[lab], label=lab)
    for b, vv in zip(bs, v):
        ax.text(b.get_x() + bw / 2, vv + 40, f"{vv:,}", ha="center", fontsize=8)
ax.set_xticks(list(x)); ax.set_xticklabels(groups); ax.set_ylabel("Number of tweets")
ax.legend(title="Lexicon label", frameon=False, ncol=3, loc="upper left")
ax.set_ylim(0, 3700)
save(fig, "fig5_comparison.png")

# Figure 6: micro-batch sizes
fig, ax = plt.subplots(figsize=(7.2, 3.3))
ks = list(batches); vs = [batches[k] for k in ks]
ax.bar([str(k) for k in ks], vs, color=ACC, width=0.6)
ax.axhline(sum(vs[:-1]) / len(vs[:-1]), color=NEG, ls="--", lw=1.2)
ax.text(len(ks) - 0.6, 475, f"mean {sum(vs[:-1]) / len(vs[:-1]):.0f} rows / 5 s", color=NEG, fontsize=8.5,
        ha="right")
ax.set_xlabel("Micro-batch id (producer at 100 msg/s, trigger 5 s)"); ax.set_ylabel("Rows per batch")
ax.set_ylim(0, 540)
save(fig, "fig6_batches.png")

# Figure 7: per-minute trend
fig, ax = plt.subplots(figsize=(7.2, 3.4))
mins = list(minute)
bottom = [0] * len(mins)
for lab in ["positive", "negative", "neutral"]:
    v = [minute[m][lab] for m in mins]
    ax.bar(mins, v, bottom=bottom, color=LABEL_COL[lab], label=lab, width=0.5)
    bottom = [a + b for a, b in zip(bottom, v)]
for i, t in enumerate(bottom):
    ax.text(i, t + 60, f"{t:,}", ha="center", fontsize=9)
ax.set_xlabel("Ingestion minute (UTC) – sentiment_agg_minute view"); ax.set_ylabel("Tweets processed")
ax.legend(frameon=False, ncol=3, loc="upper right"); ax.set_ylim(0, 6300)
save(fig, "fig7_minute.png")

print("figures written to", OUT)
