# Fast Food Marketing: A/B Test of Three Promotions

A fast-food chain is launching a new menu item and tested **three marketing promotions** to decide which one to roll out. Each store was randomly assigned one promotion, and weekly sales were recorded for **4 weeks**.

**Question:** Which promotion produces the highest sales?

## Bottom line

**Promotion 1 wins, Promotion 3 comes second, and Promotion 2 should be dropped.**

A simple comparison shows Promotions 1 and 3 both beating Promotion 2, but can't separate 1 from 3. Once stores are [compared within the same market](#market-adjusted-analysis), Promotion 1 beats Promotion 3 by about **$4.9K per store per week**, and the difference is clearly significant.

| Promotion | Stores | Avg weekly sales per store |
|---|---|---|
| **1** | 43 | **$58.1K** |
| 2 | 47 | $47.3K |
| 3 | 47 | $55.4K |

![Average weekly sales by promotion](images/sales_by_promotion.png)

## The data

`WA_Marketing-Campaign.csv` (548 rows, from the [Kaggle "Fast Food Marketing Campaign A/B Test"](https://www.kaggle.com/datasets/chebotinaa/fast-food-marketing-campaign-ab-test) dataset):

| Column | Meaning |
|---|---|
| `MarketID`, `MarketSize` | Market the store is in (Small / Medium / Large) |
| `LocationID` | Store ID (137 stores) |
| `AgeOfStore` | Store age in years |
| `Promotion` | Promotion tested (1, 2 or 3) |
| `week` | Week of the test (1–4) |
| `SalesInThousands` | Sales of the new item that week |

## Method

1. **One number per store.** Each store's 4 weekly sales were averaged, so every store counts once (the 4 weeks from the same store aren't independent).
2. **Is there any difference?** A one-way ANOVA across the three promotions.
3. **Which pairs differ?** Welch t-tests between each pair, with a Bonferroni correction because three comparisons are made (significance level 0.05).
4. **Controlling for market.** A regression of store sales on promotion and market, so promotions are compared within the same market (see [Market-adjusted analysis](#market-adjusted-analysis)).

## Results

**Overall:** The promotions are not all equal (ANOVA F = 5.85, **p = 0.004**).

**Pairwise:**

| Comparison | Difference | Adjusted p | Significant? |
|---|---|---|---|
| Promo 1 vs 2 | +$10.8K | 0.004 | ✅ Yes |
| Promo 3 vs 2 | +$8.0K | 0.041 | ✅ Yes |
| Promo 1 vs 3 | +$2.7K | 1.000 | ❌ No |

In other words, Promotion 2 is clearly worse. On this simple comparison, Promotions 1 and 3 look about the same, but the [market-adjusted analysis](#market-adjusted-analysis) separates them.

### Store sales vary a lot, but Promo 2 sits lower

![Distribution of store sales](images/sales_distribution.png)

### The ranking holds every week

![Weekly trend](images/weekly_trend.png)

### And in every market size

Promo 2 is last in small, medium and large markets. Promo 1 edges ahead in small and medium markets, while Promo 3 edges ahead in large markets.

![Sales by market size](images/sales_by_market_size.png)

## Market-adjusted analysis

The simple comparison above is noisy because **most of the difference between stores comes from which market they're in**, not from the promotion. Stores in market 3 average about $85K a week, while stores in market 1 average about $35K. On top of that, promotions weren't spread evenly across markets. For example, market 2 has five Promotion 3 stores and only one Promotion 1 store.

To remove this noise, I fitted a regression with promotion and market (`MarketID`, 10 markets) on the same store-level averages. This compares each promotion against the others **within the same market**.

- The leftover store-to-store spread drops from **$16.2K to $2.6K**.
- Every promotion pair is now clearly different (Bonferroni-adjusted p-values, 3 comparisons):

| Comparison | Unadjusted difference | Market-adjusted difference | Adjusted p |
|---|---|---|---|
| Promo 1 vs 2 | +$10.8K | **+$9.7K** | < 0.001 |
| Promo 1 vs 3 | +$2.7K (not significant) | **+$4.9K** | < 0.001 |
| Promo 3 vs 2 | +$8.0K | **+$4.8K** | < 0.001 |

![Raw vs market-adjusted differences](images/market_adjusted_differences.png)

The grey intervals (unadjusted) are wide, and the Promo 1 vs 3 interval crosses zero. The blue intervals (adjusted for market) are narrow, and none crosses zero.

## Power: how many stores does the test need?

**Power** is the chance a test detects a difference that really exists. A common target is 80%.

For Promo 1 vs 3, at 80% power and a significance level of 0.05 / 3 (Bonferroni):

| Approach | Store-to-store spread | Stores needed per promotion |
|---|---|---|
| Unadjusted comparison | $16.2K | **~740** |
| Compared within market | $2.6K | **~7** |

The original test had about 45 stores per promotion. That is far too few for the unadjusted comparison, where power was only about 5%. It is plenty once market is accounted for. Controlling for market matters much more here than adding stores.

## Recommendation

- **Roll out Promotion 1.** It sold the most overall and, compared within the same market, beats Promotion 3 by about $4.9K per store per week.
- **Promotion 3 is the runner-up.** It's only worth choosing if it is much cheaper to run.
- **Don't use Promotion 2.** It finished last in every comparison.

## Caveats

- **I chose the market adjustment after seeing the data**, so treat the Promo 1 vs 3 result as strong evidence rather than proof. A follow-up test that randomises promotions *within* each market, with its sample size set in advance, would confirm it.
- The adjusted model assumes a promotion's effect is roughly the same in every market. Promo 3 did slightly better than Promo 1 in large markets, so this may not hold everywhere.
- Only 4 weeks of data. Long-term effects, such as novelty wearing off, aren't measured.
- No cost data, so this compares sales, not profit.

## Reproduce

```bash
pip install -r requirements.txt
python src/ab_test.py
```

Put the downloaded zip (or `WA_Marketing-Campaign.csv`) in `data/raw/`. The script prints the results and saves the charts to `images/`.
