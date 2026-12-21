"""A/B/C test: which of three promotions sells the most?

The story in one line: where a store is matters far more than which
promotion it runs, so promotions are compared *within the same market*.

Run from the project root:
    python src/ab_test.py
"""
from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from patsy import build_design_matrices
from statsmodels.stats.power import TTestIndPower

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw" / "WA_Marketing-Campaign.csv"
IMAGES = ROOT / "images"
IMAGES.mkdir(exist_ok=True)

PROMOS = [1, 2, 3]
COLORS = {1: "#4C72B0", 2: "#DD8452", 3: "#55A868"}
GREY = "#999999"
N_COMPARISONS = 3  # Bonferroni: 3 pairwise comparisons
FORMULA = "SalesInThousands ~ C(Promotion) + C(MarketID)"


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(IMAGES / name, dpi=150)
    plt.close(fig)


def adjusted_means(model, data):
    """Average sales each promotion would get if run in every store's market.

    Returns {promo: (mean, 95% CI half-width)}.
    """
    out = {}
    for p in PROMOS:
        (design,) = build_design_matrices([model.model.data.design_info],
                                          data.assign(Promotion=p), return_type="dataframe")
        res = model.t_test(design[model.params.index].mean().values)
        out[p] = (np.ravel(res.effect)[0], 1.96 * np.ravel(res.sd)[0])
    return out


def pairwise(model):
    """Market-adjusted pairwise differences: {(a, b): (diff, ci, bonferroni p)}."""
    out = {}
    names = {p: f"C(Promotion)[T.{p}]" for p in PROMOS[1:]}
    for a, b in combinations(PROMOS, 2):
        contrast = np.zeros(len(model.params))
        if a in names:
            contrast[model.params.index.get_loc(names[a])] += 1
        if b in names:
            contrast[model.params.index.get_loc(names[b])] -= 1
        res = model.t_test(contrast)
        p_adj = min(np.ravel(res.pvalue)[0] * N_COMPARISONS, 1)
        out[(a, b)] = (np.ravel(res.effect)[0], 1.96 * np.ravel(res.sd)[0], p_adj)
    return out


def main() -> None:
    df = pd.read_csv(DATA)
    print(f"Rows: {len(df)}, stores: {df.LocationID.nunique()}, "
          f"markets: {df.MarketID.nunique()}, weeks: {df.week.nunique()}")

    # One number per store: its average weekly sales over the 4-week test.
    stores = (
        df.groupby(["LocationID", "Promotion", "MarketID", "MarketSize"], as_index=False)
        .SalesInThousands.mean()
    )

    # ------------------------------------------------------------------
    # 1. Location drives sales, and promotions weren't spread evenly.
    # ------------------------------------------------------------------
    market_avg = stores.groupby("MarketID").SalesInThousands.mean().sort_values()
    mix = pd.crosstab(stores.MarketID, stores.Promotion)
    print("\nAverage weekly sales per store by market ($K):\n", market_avg.round(1).to_dict())
    print("\nStores per market and promotion:\n", mix)

    order = list(market_avg.index)
    rng = np.random.default_rng(0)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for i, m in enumerate(order):
        ax.hlines(market_avg[m], i - 0.38, i + 0.38, color="black", lw=1.2, zorder=1)
    for p in PROMOS:
        s = stores[stores.Promotion == p]
        x = s.MarketID.map({m: i for i, m in enumerate(order)}) + (p - 2) * 0.22
        x = x + rng.uniform(-0.06, 0.06, len(s))
        ax.scatter(x, s.SalesInThousands, s=22, color=COLORS[p], label=f"Promo {p}", zorder=2)
    ax.set_xticks(range(len(order)), [f"M{m}" for m in order])
    ax.set_xlabel("Market (sorted by average sales; line = market average)")
    ax.set_ylabel("Avg weekly sales per store ($K)")
    ax.set_title("Which market a store is in matters more than its promotion")
    ax.legend(frameon=False, ncol=3, loc="upper left")
    style(ax)
    save(fig, "stores_by_market.png")

    # ------------------------------------------------------------------
    # 2. Compare promotions within the same market (market fixed effects).
    # ------------------------------------------------------------------
    model = smf.ols(FORMULA, stores).fit()
    anova = sm.stats.anova_lm(model, typ=2)
    resid_sd = np.sqrt(model.mse_resid)
    raw_sd = stores.SalesInThousands.std()
    print(f"\nStore-to-store spread: {raw_sd:.2f}K overall, "
          f"{resid_sd:.2f}K within the same market")
    print(f"Market explains {model.rsquared:.0%} of the variation together with promotion")
    print("\nANOVA (promotion, controlling for market):\n", anova.round(4))

    adj = adjusted_means(model, stores)
    raw = stores.groupby("Promotion").SalesInThousands.agg(["count", "mean", "std"])
    print("\nAvg weekly sales per store ($K): simple vs market-adjusted")
    for p in PROMOS:
        print(f"  Promo {p}: n={raw.loc[p, 'count']}, simple={raw.loc[p, 'mean']:.2f}, "
              f"adjusted={adj[p][0]:.2f} ± {adj[p][1]:.2f}")

    pairs = pairwise(model)
    print("\nPairwise differences, within market (Bonferroni-adjusted p):")
    for (a, b), (d, ci, p) in pairs.items():
        simple = raw.loc[a, "mean"] - raw.loc[b, "mean"]
        print(f"  Promo {a} vs {b}: adjusted={d:+.2f}K ± {ci:.2f}, p_adj={p:.2g} "
              f"(simple={simple:+.2f}K)")

    # Chart: market-adjusted average sales per promotion.
    fig, ax = plt.subplots(figsize=(6, 4))
    means = [adj[p][0] for p in PROMOS]
    cis = [adj[p][1] for p in PROMOS]
    ax.bar([f"Promo {p}" for p in PROMOS], means, yerr=cis, capsize=6,
           color=[COLORS[p] for p in PROMOS])
    for i, (m, c) in enumerate(zip(means, cis)):
        ax.text(i, m + c + 1, f"${m:.1f}K", ha="center")
    ax.set_ylabel("Avg weekly sales per store ($K)")
    ax.set_title("Sales by promotion, compared within the same market\n(95% CI)")
    ax.set_ylim(0, max(means) + max(cis) + 8)
    style(ax)
    save(fig, "sales_by_promotion.png")

    # Chart: why the market comparison matters (simple vs adjusted differences).
    groups = {p: stores.loc[stores.Promotion == p, "SalesInThousands"] for p in PROMOS}
    fig, ax = plt.subplots(figsize=(6, 4))
    y = np.arange(len(pairs))
    labels = [f"Promo {a} vs {b}" for a, b in pairs]
    simple_d = [groups[a].mean() - groups[b].mean() for a, b in pairs]
    simple_ci = [1.96 * np.sqrt(groups[a].var() / len(groups[a]) + groups[b].var() / len(groups[b]))
                 for a, b in pairs]
    ax.errorbar(simple_d, y + 0.15, xerr=simple_ci, fmt="o", color=GREY, capsize=5,
                label="Ignoring market")
    ax.errorbar([v[0] for v in pairs.values()], y - 0.15, xerr=[v[1] for v in pairs.values()],
                fmt="o", color=COLORS[1], capsize=5, label="Within the same market")
    ax.axvline(0, color="black", lw=0.8)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel("Difference in avg weekly sales per store ($K, 95% CI)")
    ax.set_title("Comparing within markets removes the noise")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2)
    style(ax)
    save(fig, "market_adjusted_differences.png")

    # ------------------------------------------------------------------
    # 3. Does the result hold up? Same within-market comparison, by week
    #    and by market size.
    # ------------------------------------------------------------------
    weekly = {}
    for w, g in df.groupby("week"):
        m = smf.ols(FORMULA, g).fit()
        weekly[w] = {p: v[0] for p, v in adjusted_means(m, g).items()}
    weekly = pd.DataFrame(weekly).T
    print("\nMarket-adjusted sales by week ($K):\n", weekly.round(2))

    fig, ax = plt.subplots(figsize=(6, 4))
    for p in PROMOS:
        ax.plot(weekly.index, weekly[p], marker="o", color=COLORS[p], label=f"Promo {p}")
    ax.set_xticks(weekly.index)
    ax.set_xlabel("Week")
    ax.set_ylabel("Avg sales per store ($K)")
    ax.set_title("Same ranking every week (within-market comparison)")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=3)
    style(ax)
    save(fig, "weekly_trend.png")

    by_size = {}
    for size, g in stores.groupby("MarketSize"):
        m = smf.ols(FORMULA, g).fit()
        by_size[size] = {p: v[0] for p, v in adjusted_means(m, g).items()}
    by_size = pd.DataFrame(by_size).T.loc[["Small", "Medium", "Large"]]
    print("\nMarket-adjusted sales by market size ($K):\n", by_size.round(2))

    fig, ax = plt.subplots(figsize=(6, 4))
    width = 0.27
    for k, p in enumerate(PROMOS):
        ax.bar([x + (k - 1) * width for x in range(3)], by_size[p], width,
               color=COLORS[p], label=f"Promo {p}")
    ax.set_xticks(range(3), by_size.index)
    ax.set_xlabel("Market size")
    ax.set_ylabel("Avg weekly sales per store ($K)")
    ax.set_title("Within-market comparison, by market size")
    ax.legend(frameon=False)
    style(ax)
    save(fig, "sales_by_market_size.png")

    # ------------------------------------------------------------------
    # 4. Power: why ignoring market couldn't separate Promo 1 and 3.
    # ------------------------------------------------------------------
    power = TTestIndPower()
    alpha = 0.05 / N_COMPARISONS
    n_per_group = int(raw["count"].mean())
    d_simple = (raw.loc[1, "mean"] - raw.loc[3, "mean"]) / raw_sd
    d_within = pairs[(1, 3)][0] / resid_sd
    print(f"\nPower for Promo 1 vs 3 with ~{n_per_group} stores per promotion (alpha = 0.05/3):")
    print(f"  Ignoring market: {power.power(d_simple, nobs1=n_per_group, alpha=alpha):.0%}, "
          f"stores needed for 80%: {power.solve_power(d_simple, alpha=alpha, power=0.8):.0f}")
    print(f"  Within market:   {power.power(d_within, nobs1=n_per_group, alpha=alpha):.0%}, "
          f"stores needed for 80%: {power.solve_power(d_within, alpha=alpha, power=0.8):.0f}")

    print(f"\nCharts saved to {IMAGES}")


if __name__ == "__main__":
    main()
