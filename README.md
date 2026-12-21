# Fast Food Marketing: A/B Test of Three Promotions

A fast-food chain is launching a new menu item and tested **three marketing promotions** to decide which one to roll out. Each store was randomly assigned one promotion, and weekly sales were recorded for **4 weeks**.

**Question:** Which promotion produces the highest sales?

## Bottom line

**Promotion 1 and Promotion 3 both beat Promotion 2.** Promotion 1 had the highest average sales, but its lead over Promotion 3 is small and not statistically significant. **Promotion 2 should be dropped.**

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

## Results

**Overall:** The promotions are not all equal (ANOVA F = 5.85, **p = 0.004**).

**Pairwise:**

| Comparison | Difference | Adjusted p | Significant? |
|---|---|---|---|
| Promo 1 vs 2 | +$10.8K | 0.004 | ✅ Yes |
| Promo 3 vs 2 | +$8.0K | 0.041 | ✅ Yes |
| Promo 1 vs 3 | +$2.7K | 1.000 | ❌ No |

In other words, Promotion 2 is clearly worse, while Promotions 1 and 3 perform about the same.

### Store sales vary a lot, but Promo 2 sits lower

![Distribution of store sales](images/sales_distribution.png)

### The ranking holds every week

![Weekly trend](images/weekly_trend.png)

### And in every market size

Promo 2 is last in small, medium and large markets. Promo 1 edges ahead in small and medium markets, while Promo 3 edges ahead in large markets.

![Sales by market size](images/sales_by_market_size.png)

## Recommendation

- **Roll out Promotion 1**: it had the highest sales overall and in most market sizes.
- **Promotion 3 is a reasonable alternative** if it is cheaper to run. The data can't tell 1 and 3 apart.
- **Don't use Promotion 2.** It sold about $8–11K less per store per week.

## Caveats

- Only 4 weeks and 137 stores: a longer test could separate Promotions 1 and 3.
- Sales differ a lot by market size. Randomisation should balance this out, but the groups aren't perfectly matched.
- No cost data, so this compares sales, not profit.

## Reproduce

```bash
pip install -r requirements.txt
python src/ab_test.py
```

Put the downloaded zip (or `WA_Marketing-Campaign.csv`) in `data/raw/`. The script prints the results and saves the charts to `images/`.
