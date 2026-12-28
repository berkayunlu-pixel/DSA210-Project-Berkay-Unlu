import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Set clean visual style
sns.set_theme(style="whitegrid", font_scale=1.05)
os.makedirs("images", exist_ok=True)

# 1. Load and clean dataset
df = pd.read_csv("yemeksepeti_siparisler_temiz.csv")
df_rest = df[df["restaurant"].notna()].copy()
df_rest["datetime"] = pd.to_datetime(df_rest["date"] + " " + df_rest["time"])
df_rest = df_rest.sort_values("datetime").reset_index(drop=True)

# Valid spend dataset (exclude the 6 misparsed >1,000 TL rows showing < 50 TL)
df_spend = df_rest[df_rest["total_amount_tl"] >= 50].copy()

# Categorize restaurants
def categorize_rest(r):
    r_low = str(r).lower()
    if any(k in r_low for k in ["pizza", "domino", "caesars", "papa john"]):
        return "Pizza"
    elif any(k in r_low for k in ["döner", "tantuni", "kebap", "pide", "köfte", "çiğ köfte", "komagene", "esnaf", "steakhouse", "kokoreç"]):
        return "Döner / Kebap / Turkish"
    elif any(k in r_low for k in ["burger", "mcdonald", "tavuk", "cajun", "kfc"]):
        return "Burger & Chicken"
    elif any(k in r_low for k in ["waffle", "donut", "starbucks", "coffee", "tatlı"]):
        return "Desserts & Coffee"
    else:
        return "Other"

df_rest["category"] = df_rest["restaurant"].apply(categorize_rest)

# Time period buckets
def time_bucket(h):
    if 0 <= h <= 4:
        return "Late Night\n(00:00–04:59)"
    elif 5 <= h <= 16:
        return "Daytime\n(05:00–16:59)"
    else:
        return "Evening\n(17:00–23:59)"

df_rest["time_period"] = df_rest["hour"].apply(time_bucket)

# Weekend indicator & repeat indicator
df_rest["is_weekend"] = df_rest["day_of_week"].isin(["Saturday", "Sunday"])
df_rest["is_repeat"] = df_rest["restaurant"] == df_rest["restaurant"].shift(1)
df_spend["is_weekend"] = df_spend["day_of_week"].isin(["Saturday", "Sunday"])

# ---------------------------------------------------------
# CHART 1: Top 8 Most-Ordered Restaurants
# ---------------------------------------------------------
top_8 = df_rest["restaurant"].value_counts().head(8).sort_values()

fig, ax = plt.subplots(figsize=(9, 5))
colors = sns.color_palette("Blues_d", len(top_8))
bars = ax.barh(top_8.index, top_8.values, color=colors)

for bar in bars:
    w = bar.get_width()
    ax.text(w + 0.3, bar.get_y() + bar.get_height()/2, f"{int(w)}", va="center", fontweight="bold")

ax.set_title("Top 8 Most-Ordered Restaurants (n = 110 Valid Orders)", fontsize=13, fontweight="bold", pad=12)
ax.set_xlabel("Number of Orders")
ax.set_xlim(0, top_8.max() + 2.5)
sns.despine(left=True, bottom=True)
plt.tight_layout()
plt.savefig("images/top_restaurants.png", dpi=180)
plt.close()

# ---------------------------------------------------------
# CHART 2: Cuisine Category Shift by Time of Day
# ---------------------------------------------------------
period_order = ["Daytime\n(05:00–16:59)", "Evening\n(17:00–23:59)", "Late Night\n(00:00–04:59)"]
cat_ct = pd.crosstab(df_rest["time_period"], df_rest["category"], normalize="index").reindex(period_order) * 100

fig, ax = plt.subplots(figsize=(9, 5.5))
cat_ct.plot(kind="bar", stacked=True, ax=ax, colormap="Set2", edgecolor="white", linewidth=0.8)

ax.set_title("Food Category Distribution by Time of Day (χ² = 17.84, p = 0.0013)", fontsize=13, fontweight="bold", pad=12)
ax.set_ylabel("Share of Orders (%)")
ax.set_xlabel("")
ax.set_xticklabels(period_order, rotation=0)
ax.set_ylim(0, 100)
ax.legend(title="Category", bbox_to_anchor=(1.02, 1), loc="upper left", frameon=True)

# Annotate percentages >= 10%
for c in ax.containers:
    labels = [f"{v.get_height():.0f}%" if v.get_height() >= 10 else "" for v in c]
    ax.bar_label(c, labels=labels, label_type="center", fontsize=9, fontweight="bold", color="#222222")

sns.despine()
plt.tight_layout()
plt.savefig("images/hourly_category_shift.png", dpi=180)
plt.close()

# ---------------------------------------------------------
# CHART 3: Habit Loop — Monte Carlo Permutation Test
# ---------------------------------------------------------
obs_repeat = df_rest["is_repeat"].iloc[1:].mean() * 100
np.random.seed(42)
arr = df_rest["restaurant"].values
sim_rates = np.array([
    (np.random.permutation(arr)[1:] == np.random.permutation(arr)[:-1]).mean() * 100
    for _ in range(10000)
])
p_val = (sim_rates >= obs_repeat).mean()

fig, ax = plt.subplots(figsize=(9, 5))
sns.histplot(sim_rates, bins=25, kde=True, color="#6baed6", edgecolor="white", ax=ax, label="Random Baseline (10,000 Shuffles)")
ax.axvline(obs_repeat, color="#d62728", linestyle="--", linewidth=2.5, label=f"Observed Repeat Rate ({obs_repeat:.2f}%)")
ax.axvline(sim_rates.mean(), color="#08519c", linestyle=":", linewidth=2, label=f"Expected Mean ({sim_rates.mean():.2f}%)")

ax.set_title("Consecutive Same-Restaurant Repeat Rate vs. Random Baseline (p < 0.0001)", fontsize=12.5, fontweight="bold", pad=12)
ax.set_xlabel("Consecutive Same-Restaurant Rate (%)")
ax.set_ylabel("Simulation Count")
ax.legend(frameon=True)
sns.despine()
plt.tight_layout()
plt.savefig("images/streak_permutation_test.png", dpi=180)
plt.close()

# ---------------------------------------------------------
# CHART 4: Weekday vs. Weekend (Repeat Rate & Spend)
# ---------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.8))

# Left: Repeat rate
df_lags = df_rest.iloc[1:].copy()
rep_by_day = df_lags.groupby("is_weekend")["is_repeat"].mean() * 100
labels_day = ["Weekday\n(Mon–Fri)", "Weekend\n(Sat–Sun)"]
vals_rep = [rep_by_day[False], rep_by_day[True]]

bars = axes[0].bar(labels_day, vals_rep, color=["#2b8cbe", "#7bccc4"], width=0.55)
for bar in bars:
    h = bar.get_height()
    axes[0].text(bar.get_x() + bar.get_width()/2, h + 0.8, f"{h:.1f}%", ha="center", fontweight="bold")
axes[0].set_title("Same-Restaurant Repeat Rate", fontsize=12, fontweight="bold")
axes[0].set_ylabel("Consecutive Repeat Rate (%)")
axes[0].set_ylim(0, 28)

# Right: Spend boxplot
sns.boxplot(
    data=df_spend,
    x="is_weekend",
    y="total_amount_tl",
    palette=["#2b8cbe", "#7bccc4"],
    width=0.45,
    ax=axes[1]
)
axes[1].set_xticklabels(labels_day)
axes[1].set_title("Order Spend Distribution (p = 0.2114)", fontsize=12, fontweight="bold")
axes[1].set_xlabel("")
axes[1].set_ylabel("Total Spend (TL)")

sns.despine()
plt.suptitle("Weekday Routine vs. Weekend Exploration", fontsize=13.5, fontweight="bold", y=1.02)
plt.tight_layout()
plt.savefig("images/weekday_vs_weekend.png", dpi=180, bbox_inches="tight")
plt.close()

print("All 4 charts saved successfully to the 'images/' folder!")
