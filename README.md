# Fast Food Marketing: A/B Test of Three Promotions

A fast-food chain is launching a new menu item and tested **three marketing promotions** to decide which one to roll out. Each of 137 stores, spread across 10 markets, was randomly assigned one promotion, and weekly sales of the new item were recorded for **4 weeks**.

**Question:** Which promotion sells the most?

## Bottom line

**Roll out Promotion 1.** When stores in the same market are compared, Promotion 1 sells the most, Promotion 3 comes second, and Promotion 2 sells the least. All three gaps are clear and statistically significant.

| Promotion | Avg weekly sales per store* | vs Promotion 1 |
|---|---|---|
| **1** | **$58.5K** | |
| 3 | $53.6K | −$4.9K |
| 2 | $48.8K | −$9.7K |

<sub>*Compared within the same market: the average sales each promotion would get if it ran in the same mix of markets as the whole chain.</sub>

The key to this result is that **where a store is matters far more than which promotion it runs**. The rest of this README explains why that shapes the analysis.

## 1. Location drives sales

Each dot below is one store. Its height is that store's average weekly sales over the 4 weeks, and its colour is the promotion it ran.

![Stores by market](images/stores_by_market.png)

Two things stand out:

- **Markets differ enormously.** Stores in market 3 average about $85K a week, while stores in market 1 average about $35K. That's a far bigger gap than any difference between promotions.
- **Within each market, the pattern repeats.** Blue (Promo 1) tends to be at the top, orange (Promo 2) at the bottom, and green (Promo 3) in between.

On top of that, **promotions weren't spread evenly across markets**. For example, market 2 has five Promotion 3 stores and only one Promotion 1 store. Market 10 has ten Promotion 2 stores but only three Promotion 3 stores.

So a simple "average every Promotion 1 store and compare it with every Promotion 3 store" mixes two things: the effect of the promotion, and the luck of which markets it happened to land in.

## 2. So compare promotions within the same market

The analysis has three steps:

1. **One number per store.** Each store's 4 weekly sales are averaged, so every store counts once. A busy store is busy every week, so its weeks aren't independent observations.
2. **Compare within markets.** A regression of store sales on promotion and market (`MarketID`) compares each promotion against the others among stores in the same market. This takes out the market-to-market differences.
3. **Test each pair.** Each pair of promotions is compared with a Bonferroni correction, because three comparisons are made. The significance level is 0.05.

Comparing within markets removes most of the noise. The store-to-store spread drops from **$16.2K** across the whole chain to **$2.6K** within a market.

## 3. Results

![Sales by promotion](images/sales_by_promotion.png)

Promotion clearly matters (F = 151, p < 0.001). Every pair of promotions is different:

| Comparison | Difference (within market) | 95% CI | Adjusted p |
|---|---|---|---|
| Promo 1 vs 2 | **+$9.7K** | $8.6K to $10.8K | < 0.001 |
| Promo 1 vs 3 | **+$4.9K** | $3.8K to $6.0K | < 0.001 |
| Promo 3 vs 2 | **+$4.8K** | $3.7K to $5.9K | < 0.001 |

### Why comparing within markets matters

The chart below shows the same three comparisons made two ways:

- **Grey: ignoring market.** Average all stores running each promotion and compare.
- **Blue: within the same market.** The comparison used in this analysis.

![Comparing within markets](images/market_adjusted_differences.png)

When market is ignored, the intervals are wide and the Promo 1 vs 3 interval crosses zero, so that comparison can't tell the two apart. The estimates also shift because of the uneven market mix:

- **Promo 3 looks better than it is** (+$8.0K over Promo 2 instead of +$4.8K), because it happened to land in more strong markets.
- **Its gap to Promo 1 is understated** (+$2.7K instead of +$4.9K) for the same reason.

## 4. Does it hold up?

**Every week.** Using the same within-market comparison for each week on its own gives the same ranking all four weeks, with no sign of the gap closing.

![Weekly trend](images/weekly_trend.png)

**Every market size.** Using the same comparison within small, medium and large markets separately, Promotion 1 leads and Promotion 2 trails in all three.

![By market size](images/sales_by_market_size.png)

## 5. Why ignoring market couldn't separate Promotions 1 and 3

**Power** is the chance that a test detects a difference that really exists. A common target is 80%.

For Promo 1 vs 3, with about 45 stores per promotion and the Bonferroni significance level of 0.05 / 3:

| Approach | Store-to-store spread | Power with this test | Stores needed per promotion for 80% power |
|---|---|---|---|
| Ignoring market | $16.2K | ~5% | ~740 |
| Within the same market | $2.6K | ~100% | ~7 |

Ignoring market, the Promo 1 vs 3 difference is buried in market-to-market noise: you'd need about 16 times as many stores to see it. Comparing within markets, the existing test is easily big enough. **For future tests, assign promotions within each market rather than adding more stores.**

## Recommendation

- **Roll out Promotion 1.** It sells about $4.9K more per store per week than Promotion 3 and $9.7K more than Promotion 2, consistently across weeks and market sizes.
- **Promotion 3 is the fallback**, worth choosing only if it costs much less to run.
- **Drop Promotion 2.** It finished last in every comparison.

## Caveats

- **The comparison assumes a promotion's lift is similar in every market.** The by-week and by-market-size checks support this, but some markets have only a handful of stores per promotion.
- **Only 4 weeks of data.** Long-term effects, such as the novelty wearing off, aren't measured.
- **No cost data**, so this compares sales, not profit.
- **Next time, randomise within each market** (for example, an equal number of stores per promotion in every market). This builds the within-market comparison into the design instead of correcting for it afterwards.

## The data

[`data/raw/WA_Marketing-Campaign.csv`](data/raw/WA_Marketing-Campaign.csv): 548 rows (137 stores × 4 weeks), from the Kaggle ["Fast Food Marketing Campaign A/B Test"](https://www.kaggle.com/datasets/chebotinaa/fast-food-marketing-campaign-ab-test) dataset.

| Column | Meaning |
|---|---|
| `MarketID`, `MarketSize` | Market the store is in (10 markets; Small / Medium / Large) |
| `LocationID` | Store ID |
| `AgeOfStore` | Store age in years |
| `Promotion` | Promotion tested (1, 2 or 3) |
| `week` | Week of the test (1–4) |
| `SalesInThousands` | Sales of the new item that week ($K) |

## Reproduce

```bash
pip install -r requirements.txt
python src/ab_test.py
```

The script prints every number in this README and regenerates the charts in `images/`.
