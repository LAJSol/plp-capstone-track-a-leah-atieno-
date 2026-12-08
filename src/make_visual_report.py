"""Build reports/visual_report.pdf (and a PNG preview) from reports/dashboard_data.csv.

A one-page visual summary: four KPI scorecards, the revenue trend and two breakdowns
(branch growth and revenue by customer segment). It is the static twin of the live
dashboard described in docs/dashboard_build_guide.md.

Run from the repository root, after notebook 03 has written the CSV:
    python src/make_visual_report.py
"""
import pandas as pd
import matplotlib.pyplot as plt

HIGHLIGHT, ACCENT, GREY = "#8E0000", "#0BA184", "#C7C9D1"
SOURCE = "Source: Duka Electronics (synthetic data), Jan 2025 to Jun 2026. Revenue is after discounts; 25 flagged bulk lines excluded."

data = pd.read_csv("reports/dashboard_data.csv", parse_dates=["order_date"])

# ---- the numbers ----
revenue = data["revenue"].sum()
orders = data["order_id"].nunique()
aov = revenue / orders
first_half = data[data["order_date"].dt.month <= 6]
h1 = first_half.groupby(first_half["order_date"].dt.year)["revenue"].sum()
growth = (h1[2026] / h1[2025] - 1) * 100

monthly = data.set_index("order_date").resample("MS")["revenue"].sum() / 1e6
peak_month = monthly.idxmax()
nov_dec = monthly["2025-11":"2025-12"].sum() / monthly["2025"].sum()

branch_h1 = first_half.pivot_table(index="branch", columns=first_half["order_date"].dt.year,
                                   values="revenue", aggfunc="sum")
branch_growth = ((branch_h1[2026] / branch_h1[2025] - 1) * 100).sort_values()

segment_rev = data[data["customer_segment"] != "Unknown customer"].groupby("customer_segment")["revenue"].sum()
segment_share = (segment_rev / segment_rev.sum() * 100).reindex(["At risk", "Needs attention", "Loyal", "Champions"])

# ---- the page ----
fig = plt.figure(figsize=(11.69, 8.27))
fig.suptitle("Duka Electronics: revenue is growing, but the growth rests on newer customers and a few big spenders",
             x=0.04, ha="left", fontsize=14, fontweight="bold", y=0.975)

tiles = [("Revenue", f"KES {revenue / 1e6:,.1f}M", "Jan 2025 to Jun 2026"),
         ("Orders", f"{orders:,}", "distinct orders"),
         ("Average order value", f"KES {aov:,.0f}", "revenue / orders"),
         ("Growth, Jan-Jun", f"{growth:+.0f}%", "2026 vs 2025")]
for k, (label, value, note) in enumerate(tiles):
    ax = fig.add_axes([0.04 + k * 0.235, 0.80, 0.215, 0.115])
    ax.set_xticks([]); ax.set_yticks([])
    for side in ax.spines.values():
        side.set_color(GREY)
    ax.text(0.06, 0.74, label, fontsize=10, color="#555555", transform=ax.transAxes)
    ax.text(0.06, 0.32, value, fontsize=20, fontweight="bold", color=HIGHLIGHT, transform=ax.transAxes)
    ax.text(0.06, 0.08, note, fontsize=8, color="#777777", transform=ax.transAxes)

ax = fig.add_axes([0.07, 0.40, 0.52, 0.32])
ax.plot(range(len(monthly)), monthly.values, color=HIGHLIGHT, linewidth=2.5, marker="o")
ax.set_xticks(range(0, len(monthly), 2))
ax.set_xticklabels(monthly.index.strftime("%b %y")[::2])
ax.set_ylabel("KES millions")
ax.set_ylim(0, monthly.max() * 1.15)
ax.grid(axis="y", alpha=0.3)
ax.set_title(f"Revenue peaks in {peak_month:%B}: November and December are {nov_dec:.0%} of 2025 sales",
             loc="left", fontsize=10.5, fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)

ax = fig.add_axes([0.70, 0.40, 0.26, 0.32])
colors = [HIGHLIGHT if v >= branch_growth.iloc[-2] else GREY for v in branch_growth.values]
bars = ax.barh(branch_growth.index, branch_growth.values, color=colors)
for bar, v in zip(bars, branch_growth.values):
    ax.text(v + 1, bar.get_y() + bar.get_height() / 2, f"{v:+.0f}%", va="center", fontsize=9)
ax.set_xlim(0, branch_growth.max() * 1.25)
ax.set_xticks([])
ax.set_title(f"{branch_growth.index[-1]} and {branch_growth.index[-2]} grow fastest,\n{branch_growth.index[0]} has almost stalled",
             loc="left", fontsize=10.5, fontweight="bold")
ax.spines[["top", "right", "bottom"]].set_visible(False)

ax = fig.add_axes([0.07, 0.09, 0.52, 0.22])
colors = [GREY, GREY, GREY, HIGHLIGHT]
bars = ax.bar(segment_share.index, segment_share.values, color=colors)
for bar, v in zip(bars, segment_share.values):
    ax.text(bar.get_x() + bar.get_width() / 2, v + 1, f"{v:.0f}%", ha="center", fontsize=9)
ax.set_ylim(0, 60)
ax.set_ylabel("% of revenue")
ax.set_title(f"Champions bring in {segment_share['Champions']:.0f}% of revenue; with Loyal customers, "
             f"{segment_share['Champions'] + segment_share['Loyal']:.0f}%", loc="left", fontsize=10.5, fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)

fig.text(0.70, 0.30, "How to read this page", fontsize=10, fontweight="bold")
fig.text(0.70, 0.12, "Static summary of the live dashboard.\nThe live version adds a date-range\n"
         "control and a channel filter\n(see docs/dashboard_build_guide.md).\n\n"
         "RFM segments: customers scored on\nRecency, Frequency and Monetary value.",
         fontsize=8.5, color="#444444", va="bottom")
fig.text(0.04, 0.025, SOURCE, fontsize=7.5, color="grey")

fig.savefig("reports/visual_report.pdf")
fig.savefig("reports/visual_report_preview.png", dpi=110)
print("Wrote reports/visual_report.pdf and reports/visual_report_preview.png")
