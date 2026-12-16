"""Render Task 06 figures from persisted split and evaluation CSVs."""
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/figures/modeling"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream: return list(csv.DictReader(stream))


def save(name, title, xlabel, ylabel):
    plt.title(title); plt.xlabel(xlabel); plt.ylabel(ylabel); plt.tight_layout(); plt.savefig(OUT / name, dpi=150); plt.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    split = rows(ROOT / "reports/modeling_split_statistics.csv")
    fig, ax = plt.subplots(figsize=(7, 4)); ax.bar([r["partition"] for r in split], [int(r["events"]) for r in split], color=["#4472c4", "#ed7d31", "#70ad47"])
    ax.set(title="Temporal split event counts", xlabel="UTC partition", ylabel="Events (count)"); fig.tight_layout(); fig.savefig(OUT/"01_split_event_distribution.png", dpi=150); plt.close(fig)

    users = rows(ROOT / "data/processed/synthetic_v2/users.csv")
    events = rows(ROOT / "data/processed/modeling/train.csv")
    user_ix = {u["user_id"]: i for i, u in enumerate(users)}; item_ids = sorted({e["item_id"] for e in events})
    item_ix = {x: i for i, x in enumerate(item_ids)}; matrix = np.zeros((len(users), len(item_ids)), dtype=np.uint8)
    for e in events:
        if e["event_type"] in {"like", "save", "visit"}: matrix[user_ix[e["user_id"]], item_ix[e["item_id"]]] = 1
    fig, ax = plt.subplots(figsize=(10, 6)); ax.imshow(matrix, aspect="auto", interpolation="nearest", cmap="Blues")
    ax.set(title=f"Train positive user-item matrix (sparsity {1-matrix.mean():.1%})", xlabel="Train items sorted by item_id", ylabel="Users sorted by user_id"); fig.tight_layout(); fig.savefig(OUT/"02_train_matrix_sparsity.png", dpi=150); plt.close(fig)

    metrics = rows(ROOT / "reports/model_comparison.csv")
    for metric, title, filename in (("recall", "Recall@K model comparison", "03_model_recall.png"), ("ndcg", "NDCG@K model comparison", "04_model_ndcg.png"), ("precision", "Precision@K model comparison", "05_model_precision.png")):
        selected = [r for r in metrics if r["split"] == "test" and r["k"] == "10"]
        labels = [r["model"] for r in selected]; values = [float(r[metric]) for r in selected]
        fig, ax = plt.subplots(figsize=(11, 5)); ax.bar(labels, values, color="#4472c4"); ax.tick_params(axis="x", rotation=35)
        ax.set(title=f"{title} (final test report)", xlabel="Model configuration", ylabel=f"{metric.upper()}@10 (mean per user)"); fig.tight_layout(); fig.savefig(OUT/filename, dpi=150); plt.close(fig)

    selected = [r for r in metrics if r["split"] == "test" and r["k"] == "10"]
    for field, title, filename, label in (("catalog_coverage", "Catalog coverage by model", "06_catalog_coverage.png", "Recommended catalog fraction"),
                                           ("intra_list_diversity", "Intra-list diversity by model", "07_intra_list_diversity.png", "Mean pairwise content distance")):
        fig, ax = plt.subplots(figsize=(11, 5)); ax.bar([r["model"] for r in selected], [float(r[field]) for r in selected], color="#70ad47"); ax.tick_params(axis="x", rotation=35)
        ax.set(title=f"{title} (K=10)", xlabel="Model configuration", ylabel=label); fig.tight_layout(); fig.savefig(OUT/filename, dpi=150); plt.close(fig)

    for dimension, filename in (("category", "08_performance_by_category.png"), ("region", "09_performance_by_region.png")):
        grouped = [r for r in rows(ROOT / f"reports/model_metrics_by_{dimension}.csv") if r["split"] == "test" and r["k"] == "10" and r["model"] == "content"]
        fig, ax = plt.subplots(figsize=(10, 5)); ax.bar([r["group"] for r in grouped], [float(r["recall"]) for r in grouped], color="#ed7d31"); ax.tick_params(axis="x", rotation=30)
        ax.set(title=f"Test Recall@10 by {dimension} (content model)", xlabel=dimension.title(), ylabel="Mean Recall@10"); fig.tight_layout(); fig.savefig(OUT/filename, dpi=150); plt.close(fig)

    cold = rows(ROOT / "reports/cold_start_metrics.csv")
    labels = [r["cohort"] for r in cold]; sizes = [int(r["users"]) for r in cold]
    fig, ax = plt.subplots(figsize=(9, 5)); ax.bar(labels, sizes, color="#8064a2"); ax.tick_params(axis="x", rotation=25)
    ax.set(title="Observed temporal cold-start cohorts", xlabel="Cohort", ylabel="Users (count)"); fig.tight_layout(); fig.savefig(OUT/"10_cold_start_comparison.png", dpi=150); plt.close(fig)
    print(f"Rendered 10 modeling figures to {OUT}")


if __name__ == "__main__": main()
