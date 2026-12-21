"""Simple A/B(/C) test: which of three promotions sells the most?

Run from the project root:
    python src/ab_test.py
"""
from itertools import combinations
from pathlib import Path
import zipfile

import matplotlib.pyplot as plt
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
IMAGES = ROOT / "images"
IMAGES.mkdir(exist_ok=True)

COLORS = {1: "#4C72B0", 2: "#DD8452", 3: "#55A868"}


def load() -> pd.DataFrame:
    csv = RAW / "WA_Marketing-Campaign.csv"
    if not csv.exists():
        with zipfile.ZipFile(next(RAW.glob("*.zip"))) as z:
            z.extractall(RAW)
    return pd.read_csv(csv)


def main() -> None:
    df = load()
    print(f"Rows: {len(df)}, stores: {df.LocationID.nunique()}, weeks: {df.week.nunique()}")

    # One number per store: average weekly sales over the 4-week test.
    stores = (
        df.groupby(["LocationID", "Promotion", "MarketSize"], as_index=False)
        .SalesInThousands.mean()
    )
    groups = {p: g.SalesInThousands.values for p, g in stores.groupby("Promotion")}

    summary = stores.groupby("Promotion").SalesInThousands.agg(["count", "mean", "std"])
    print("\nAverage weekly sales per store ($K):\n", summary.round(2))

    # Overall test: is there any difference between the three promotions?
    f, p = stats.f_oneway(*groups.values())
    print(f"\nOne-way ANOVA: F={f:.2f}, p={p:.4f}")

    # Pairwise Welch t-tests with a Bonferroni correction (3 comparisons).
    print("\nPairwise comparisons (Welch t-test, Bonferroni-adjusted p):")
    for a, b in combinations(sorted(groups), 2):
        t, p = stats.ttest_ind(groups[a], groups[b], equal_var=False)
        diff = groups[a].mean() - groups[b].mean()
        print(f"  Promo {a} vs {b}: diff={diff:+.2f}K, p_adj={min(p * 3, 1):.4f}")

    # --- Charts ---------------------------------------------------------
    # 1. Mean sales per promotion with 95% CI
    fig, ax = plt.subplots(figsize=(6, 4))
    means = summary["mean"]
    ci = 1.96 * summary["std"] / summary["count"] ** 0.5
    ax.bar([f"Promo {i}" for i in means.index], means, yerr=ci, capsize=6,
           color=[COLORS[i] for i in means.index])
    for i, (m, c) in enumerate(zip(means, ci)):
        ax.text(i, m + c + 1, f"${m:.1f}K", ha="center")
    ax.set_ylabel("Avg weekly sales per store ($K)")
    ax.set_title("Average weekly sales by promotion (95% CI)")
    ax.set_ylim(0, means.max() + ci.max() + 8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(IMAGES / "sales_by_promotion.png", dpi=150)

    # 2. Distribution of store-level sales
    fig, ax = plt.subplots(figsize=(6, 4))
    bp = ax.boxplot(list(groups.values()), patch_artist=True)
    ax.set_xticks([1, 2, 3], [f"Promo {i}" for i in groups])
    for patch, i in zip(bp["boxes"], groups):
        patch.set_facecolor(COLORS[i])
        patch.set_alpha(0.7)
    ax.set_ylabel("Avg weekly sales per store ($K)")
    ax.set_title("Spread of store sales by promotion")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(IMAGES / "sales_distribution.png", dpi=150)

    # 3. Weekly trend
    weekly = df.groupby(["week", "Promotion"]).SalesInThousands.mean().unstack()
    fig, ax = plt.subplots(figsize=(6, 4))
    for p_ in weekly.columns:
        ax.plot(weekly.index, weekly[p_], marker="o", color=COLORS[p_], label=f"Promo {p_}")
    ax.set_xticks(weekly.index)
    ax.set_xlabel("Week")
    ax.set_ylabel("Avg sales per store ($K)")
    ax.set_title("Weekly sales stay ranked the same")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(IMAGES / "weekly_trend.png", dpi=150)

    # 4. By market size
    by_size = stores.groupby(["MarketSize", "Promotion"]).SalesInThousands.mean().unstack()
    by_size = by_size.loc[["Small", "Medium", "Large"]]
    print("\nAverage weekly sales by market size ($K):\n", by_size.round(2))
    fig, ax = plt.subplots(figsize=(6, 4))
    width = 0.27
    for k, p_ in enumerate(by_size.columns):
        ax.bar([x + (k - 1) * width for x in range(3)], by_size[p_], width,
               color=COLORS[p_], label=f"Promo {p_}")
    ax.set_xticks(range(3), by_size.index)
    ax.set_xlabel("Market size")
    ax.set_ylabel("Avg weekly sales per store ($K)")
    ax.set_title("Sales by promotion within each market size")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(IMAGES / "sales_by_market_size.png", dpi=150)

    print(f"\nCharts saved to {IMAGES}")


if __name__ == "__main__":
    main()
