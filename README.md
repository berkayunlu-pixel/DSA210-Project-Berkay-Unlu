# Behavioral Analysis of Personal Yemeksepeti Orders (2025–2026)

## 1. Project Overview
This project analyzes **110 valid food delivery orders** extracted from my personal Gmail Yemeksepeti order confirmations between **January 2025 and November 2026**. Beyond simple spending summaries, the core focus is **behavioral sequence analysis**—testing whether ordering from a restaurant increases the likelihood of repeating the same restaurant on the very next order, how cuisine choices shift late at night, and how weekday habits differ from weekend habits.

## 2. Key Findings (Preview)
* **Strong Habit Loop (Streak Effect):** In **16.51%** of consecutive orders (18 out of 109 transitions), the next order came from the **exact same restaurant**—about **2.6x higher** than the independent random baseline (**6.31%**, Monte Carlo permutation test, *p* < 0.0001). Notably, *Domino's Pizza*, *Yeni Döner*, and *Burger King* each showed 3-order streaks.
* **Late-Night Category Shift:** Nearly **29%** of orders occur between `00:00` and `04:59`. While *Burger & Chicken* represents **25.0%** of evening orders (`17:00–23:59`), it drops to **0%** late at night, where orders concentrate in *Pizza* (**43.8%**), *Döner/Kebap* (**37.5%**), and *Desserts/Coffee* (**18.8%**) (χ² = 17.84, *p* = 0.0013).
* **Weekday Routine vs. Weekend Exploration:** Every single consecutive same-restaurant repeat occurred on a **weekday** (**22.2%** repeat rate) versus **0.0%** on weekends. Weekend median spend (**431.00 TL**) is slightly higher than weekdays (**390.00 TL**), though not statistically significant (Mann-Whitney U = 1235.0, *p* = 0.2114).

## 3. Hypotheses
1. **H₁ (Sequential Dependency / Markov Streak):** Choosing a restaurant at order *t* increases the probability of choosing the same restaurant at order *t+1* compared to random chance.
2. **H₂ (Time-of-Day Effect):** Food category preferences are not independent of the time of day (late night `00:00–04:59` vs. daytime/evening).
3. **H₃ (Weekday vs. Weekend):** Weekend orders differ from weekday orders in basket size (total spend) and repeat-restaurant loyalty.

## 4. Data Source, Cleaning & Privacy
* **Source:** Personal Gmail archive exported via Google Takeout (`.mbox`) and parsed using Python (`mailbox`, `BeautifulSoup`, `re`).
* **Privacy:** All personally identifiable information (delivery address, phone number, full name, and order IDs) was stripped during parsing before generating the CSV.
* **Data Cleaning:**
  * 4 rows with missing (`NaN`) restaurant/item records (system notifications) were excluded, leaving **110 valid restaurant orders** across **37 unique restaurants**.
  * 6 rows over 1,000 TL were misparsed as `1.04–1.72 TL` due to Turkish thousand-separator dots (e.g., `1.150,00 TL`) and were excluded from spend calculations (**104 valid spend records**; mean = **424.08 TL**, median = **397.50 TL**).

## 5. Repository Structure
* `yemeksepeti_siparisler_temiz.csv` — Cleaned, anonymized order dataset
* `parse_yemeksepeti.py` — Script used to parse the Gmail `.mbox` archive
* `generate_charts.py` — Script to generate EDA and hypothesis test visualizations
* `01_eda_and_hypothesis_testing.ipynb` — Full EDA, summary statistics, and statistical tests
* `images/` — Exported `.png` figures embedded below

## Hypothesis Testing Summary

| Hypothesis | Statistical Test | Result | Verdict |
| :--- | :--- | :--- | :--- |
| **H₁: Habit Loop / Streak Effect**<br>Ordering from a restaurant increases the chance the very next order is from the same restaurant. | Monte Carlo Permutation Test (10,000 iterations) | Observed: **16.51%** (`18/109`) vs. Baseline: **6.31%** (`p < 0.0001`) | **Supported (Reject H₀)** |
| **H₂: Late-Night Category Shift**<br>Food category choices depend on whether an order is placed late at night (`00:00–04:59`). | Chi-Square (χ²) Test of Independence | χ² = **17.84**, `dof = 4`, `p = 0.0013` | **Supported (Reject H₀)** |
| **H₃a: Weekday vs. Weekend Spend**<br>Basket size (`total_amount_tl`) differs between weekdays and weekends. | Mann-Whitney U Test | *U* = **1235.0**, `p = 0.2114`<br>(Median: **390.00 TL** weekday vs. **431.00 TL** weekend) | **Not Supported (Fail to reject H₀)** |
| **H₃b: Weekday vs. Weekend Loyalty**<br>Consecutive repeat-restaurant rate differs between weekdays and weekends. | Fisher's Exact Test | **18/81 (22.2%)** weekday vs. **0/28 (0.0%)** weekend (`p = 0.0058`) | **Supported (Reject H₀)** |


## 6. Visualizations
### Top 8 Most-Ordered Restaurants
![Top Restaurants](images/top_restaurants.png)

### Late-Night Food Category Shift
![Late-Night Category Shift](images/hourly_category_shift.png)

### Habit Loop: Consecutive Same-Restaurant Repeat Test
![Streak Permutation Test](images/streak_permutation_test.png)

### Weekday Routine vs. Weekend Exploration
![Weekday vs Weekend](images/weekday_vs_weekend.png)
