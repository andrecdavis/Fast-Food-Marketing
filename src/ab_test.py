"""Simple A/B(/C) test: which of three promotions sells the most?

Run from the project root:
    python src/ab_test.py
"""
from itertools import combinations
from pathlib import Path
import zipfile

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.power import TTestIndPower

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
        df.groupby(["LocationID", "Promotion", "MarketID", "MarketSize"], as_index=False)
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

    # --- Market-adjusted analysis ---------------------------------------
    # Most of the store-to-store spread comes from which market a store is
    # in, and promotions weren't spread evenly across markets. Comparing
    # stores within the same market (market fixed effects) removes that.
    model = smf.ols("SalesInThousands ~ C(Promotion) + C(MarketID)", stores).fit()
    names = {p: f"C(Promotion)[T.{p}]" for p in (2, 3)}
    print(f"\nMarket-adjusted model: residual SD = {np.sqrt(model.mse_resid):.2f}K "
          f"(vs {stores.SalesInThousands.std():.2f}K unadjusted)")
    print("Pairwise comparisons, adjusted for market (Bonferroni-adjusted p):")
    raw_diff, adj_diff, adj_ci = {}, {}, {}
    for a, b in combinations(sorted(groups), 2):
        contrast = np.zeros(len(model.params))
        if a in names:
            contrast[model.params.index.get_loc(names[a])] += 1
        if b in names:
            contrast[model.params.index.get_loc(names[b])] -= 1
        res = model.t_test(contrast)
        est, se = np.ravel(res.effect)[0], np.ravel(res.sd)[0]
        p_adj = min(np.ravel(res.pvalue)[0] * 3, 1)
        label = f"Promo {a} vs {b}"
        raw_diff[label] = groups[a].mean() - groups[b].mean()
        adj_diff[label] = est
        adj_ci[label] = 1.96 * se
        print(f"  {label}: diff={est:+.2f}K, p_adj={p_adj:.2g}")

    # 5. Raw vs market-adjusted differences
    fig, ax = plt.subplots(figsize=(6, 4))
    labels = list(adj_diff)
    y = np.arange(len(labels))
    raw_ci = [1.96 * np.sqrt(groups[int(l[6])].var(ddof=1) / len(groups[int(l[6])])
                             + groups[int(l[-1])].var(ddof=1) / len(groups[int(l[-1])]))
              for l in labels]
    ax.errorbar(list(raw_diff.values()), y + 0.15, xerr=raw_ci, fmt="o", color="#999999",
                capsize=5, label="Unadjusted (95% CI)")
    ax.errorbar(list(adj_diff.values()), y - 0.15, xerr=list(adj_ci.values()),
                fmt="o", color="#4C72B0", capsize=5, label="Adjusted for market (95% CI)")
    ax.axvline(0, color="black", lw=0.8)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel("Difference in avg weekly sales per store ($K)")
    ax.set_title("Comparing stores within the same market")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(IMAGES / "market_adjusted_differences.png", dpi=150)

    # --- Power: stores per promotion needed to separate Promo 1 and 3 ---
    power = TTestIndPower()
    d_raw = raw_diff["Promo 1 vs 3"] / stores.SalesInThousands.std()
    d_adj = adj_diff["Promo 1 vs 3"] / np.sqrt(model.mse_resid)
    print("\nStores per promotion for 80% power, Promo 1 vs 3 (alpha = 0.05/3):")
    print(f"  Unadjusted:          {power.solve_power(d_raw, alpha=0.05 / 3, power=0.8):.0f}")
    print(f"  Adjusted for market: {power.solve_power(d_adj, alpha=0.05 / 3, power=0.8):.0f}")

    print(f"\nCharts saved to {IMAGES}")


if __name__ == "__main__":
    main()
