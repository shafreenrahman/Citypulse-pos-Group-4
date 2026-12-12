import pandas as pd
import numpy as np
import argparse
import os


# 1. COMMAND LINE ARGUMENT

parser = argparse.ArgumentParser()

parser.add_argument(
    "--city",
    type=str,
    default="ALL"
)

args = parser.parse_args()


# 2. LOAD SILVER DATA

df = pd.read_csv("data/silver_data.csv")

os.makedirs("reports", exist_ok=True)


# CITY FILTER

if args.city.upper() != "ALL":

    city = args.city.strip().title()

    if city not in df["Store_City"].unique():
        print("City not found!")
        raise SystemExit

    df = df[df["Store_City"] == city].copy()


if len(df) == 0:
    print("No records found!")
    raise SystemExit


# FILTER SETTLED RECEIPTS

settled = df[df["Receipt_Status"] == "Settled"].copy()

if len(settled) == 0:
    print("No settled receipts found!")
    raise SystemExit


# 3. HELPER FUNCTIONS

def display_table(title, table):

    print("\n")
    print("=" * 70)
    print(title)
    print("=" * 70)

    print(table.to_string(index=False))


def save_report(table, filename):

    table.to_csv("reports/" + filename, index=False)

    print("Saved: reports/" + filename)


# 4. EXECUTIVE POS TOPLINE KPIs

total_receipts = settled["Receipt_ID"].nunique()

total_units = settled["Units_Sold"].sum()

gross_sales = settled["Gross_Sales"].sum()

net_sales = settled["Net_Sales"].sum()

total_discount = settled["Promo_Amount"].sum()

average_basket_value = net_sales / total_receipts


topline = pd.DataFrame({

    "KPI": [
        "Total Settled Receipts",
        "Total Units Sold",
        "Gross Sales",
        "Total Promo Discount",
        "Net Sales",
        "Average Basket Value"
    ],

    "Value": [
        total_receipts,
        total_units,
        round(gross_sales, 2),
        round(total_discount, 2),
        round(net_sales, 2),
        round(average_basket_value, 2)
    ]

})

display_table("1. EXECUTIVE POS TOPLINE KPIs", topline)

save_report(topline, "gold_kpi_summary.csv")


# 5. CITY AND REGION SALES LEADERBOARD

city_sales = settled.groupby(
    ["Store_Region", "Store_City"]
).agg(

    Net_Sales=("Net_Sales", "sum"),

    Receipt_Count=("Receipt_ID", "nunique")

).reset_index()


city_sales["ABV"] = (
    city_sales["Net_Sales"] / city_sales["Receipt_Count"]
)

city_sales["Sales_Share_Percent"] = (
    city_sales["Net_Sales"] / net_sales * 100
)

city_sales = city_sales.sort_values(
    by="Net_Sales",
    ascending=False
)

city_sales = city_sales.round(2)

display_table("2. CITY AND REGION SALES LEADERBOARD", city_sales)

save_report(city_sales, "gold_city_leaderboard.csv")


# 6. DEPARTMENT AND TOP 5 SKU PERFORMANCE

department_sales = settled.groupby(
    "Department"
).agg(

    Net_Sales=("Net_Sales", "sum"),

    Units_Sold=("Units_Sold", "sum"),

    Average_Promo_Discount=("Promo_Discount", "mean")

).reset_index()


department_sales["Average_Promo_Discount"] = (
    department_sales["Average_Promo_Discount"] * 100
)

department_sales = department_sales.sort_values(
    by="Net_Sales",
    ascending=False
).round(2)

display_table("3A. DEPARTMENT PERFORMANCE", department_sales)

save_report(department_sales, "gold_department_performance.csv")


# TOP 5 PRODUCTS

top_skus = settled.groupby(
    "Item_SKU"
).agg(

    Net_Sales=("Net_Sales", "sum"),

    Units_Sold=("Units_Sold", "sum")

).reset_index()


top_skus = top_skus.sort_values(
    by="Net_Sales",
    ascending=False
)

top_skus = top_skus.head(5).round(2)

display_table("3B. TOP 5 PRODUCTS BY NET SALES", top_skus)

save_report(top_skus, "gold_top5_skus.csv")


# 7. MONTHLY SALES TREND AND MOM GROWTH

monthly_sales = settled.groupby(
    "Txn_Month"
).agg(

    Net_Sales=("Net_Sales", "sum"),

    Receipt_Count=("Receipt_ID", "nunique")

)


months = [
    "2025-01", "2025-02", "2025-03",
    "2025-04", "2025-05", "2025-06",
    "2025-07", "2025-08", "2025-09",
    "2025-10", "2025-11", "2025-12"
]


monthly_sales = monthly_sales.reindex(
    months,
    fill_value=0
)

monthly_sales.index.name = "Txn_Month"

monthly_sales["MoM_Growth_Percent"] = (
    monthly_sales["Net_Sales"].pct_change() * 100
)

monthly_sales = monthly_sales.reset_index().round(2)

display_table("4. MONTHLY POS SALES AND MOM GROWTH", monthly_sales)

save_report(monthly_sales, "gold_monthly_sales.csv")


# 8. DAY-OF-WEEK PERFORMANCE

day_order = [
    "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday", "Sunday"
]


day_sales = settled.groupby(
    "Txn_DayOfWeek"
).agg(

    Net_Sales=("Net_Sales", "sum"),

    Receipt_Count=("Receipt_ID", "nunique")

)


day_sales["ABV"] = (
    day_sales["Net_Sales"] / day_sales["Receipt_Count"]
)

day_sales = day_sales.reindex(day_order).fillna(0)

day_sales = day_sales.reset_index().round(2)

display_table("5A. DAY-OF-WEEK PERFORMANCE", day_sales)

save_report(day_sales, "gold_day_performance.csv")


# SHIFT PERFORMANCE

shift_order = [
    "Morning",
    "Afternoon",
    "Evening",
    "Weekend-Peak"
]


shift_sales = settled.groupby(
    "Shift_Name"
).agg(

    Net_Sales=("Net_Sales", "sum"),

    Receipt_Count=("Receipt_ID", "nunique")

)


shift_sales["ABV"] = (
    shift_sales["Net_Sales"] / shift_sales["Receipt_Count"]
)

shift_sales = shift_sales.reindex(shift_order).fillna(0)

shift_sales = shift_sales.reset_index().round(2)

display_table("5B. SHIFT PERFORMANCE", shift_sales)

save_report(shift_sales, "gold_shift_performance.csv")


# 9. REGISTER UTILIZATION

register_order = [
    "POS-01", "POS-02", "POS-03",
    "POS-04", "POS-05", "POS-06",
    "POS-07", "POS-08", "MOBILE-POS"
]


register_sales = settled.groupby(
    "Register_ID"
).agg(

    Total_Settled_Receipts=("Receipt_ID", "nunique"),

    Net_Sales=("Net_Sales", "sum"),

    Median_Checkout_Seconds=("Checkout_Seconds", "median")

)


register_sales = register_sales.reindex(register_order).fillna(0)

register_sales = register_sales.reset_index().round(2)

display_table(
    "6. REGISTER UTILIZATION AND TERMINAL THROUGHPUT",
    register_sales
)

save_report(register_sales, "gold_register_utilization.csv")


# 10. RECEIPT STATUS AUDIT

status_order = [
    "Settled", "Refunded", "Voided", "Hold"
]


status_counts = df["Receipt_Status"].value_counts()

status_counts = status_counts.reindex(
    status_order,
    fill_value=0
)


status_summary = pd.DataFrame({

    "Receipt_Status": status_counts.index,

    "Receipt_Count": status_counts.values

})


status_summary["Percentage"] = (
    status_summary["Receipt_Count"] / len(df) * 100
)

status_summary = status_summary.round(2)

display_table("7A. RECEIPT STATUS BREAKDOWN", status_summary)

save_report(status_summary, "gold_receipt_status.csv")


# RECEIPT STATUS BY DEPARTMENT

department_status = pd.crosstab(
    df["Department"],
    df["Receipt_Status"],
    normalize="index"
) * 100

department_status = department_status.round(2).reset_index()

display_table(
    "7B. RECEIPT STATUS BY DEPARTMENT",
    department_status
)

save_report(department_status, "gold_status_by_department.csv")


# REFUND AND VOID LOSS AUDIT

loss_audit = df[
    df["Receipt_Status"].isin(["Refunded", "Voided"])
]


loss_audit = loss_audit.groupby(
    "Receipt_Status"
).agg(

    Gross_Sales_Lost=("Gross_Sales", "sum"),

    Receipt_Count=("Receipt_ID", "nunique")

).reset_index()


loss_audit = loss_audit.round(2)

display_table("7C. REFUND AND VOID SALES AUDIT", loss_audit)

save_report(loss_audit, "gold_refund_void_loss.csv")


# 11. CHECKOUT SPEED VS CASHIER RATING

correlation = df["Checkout_Seconds"].corr(
    df["Cashier_Rating"]
)


correlation_summary = pd.DataFrame({

    "Metric": ["Pearson Correlation"],

    "Value": [
        round(correlation, 4)
        if pd.notna(correlation)
        else np.nan
    ]

})


display_table(
    "8. CHECKOUT SPEED VS CASHIER RATING",
    correlation_summary
)

save_report(
    correlation_summary,
    "gold_checkout_correlation.csv"
)


# CHECKOUT SPEED BUCKET ANALYSIS

speed_order = [
    "<=30s",
    "31-60s",
    "61-120s",
    ">120s"
]


speed_analysis = df.groupby(
    "Checkout_Speed_Bucket",
    observed=False
).agg(

    Mean_Cashier_Rating=("Cashier_Rating", "mean"),

    Receipt_Count=("Receipt_ID", "nunique")

)


speed_analysis = speed_analysis.reindex(speed_order)

speed_analysis = speed_analysis.reset_index().round(2)

display_table("CHECKOUT SPEED BUCKET ANALYSIS", speed_analysis)

save_report(speed_analysis, "gold_checkout_speed.csv")


# 12. PROMO DISCOUNT TIER ANALYSIS

promo_order = [
    "0% (Full Price)",
    "1%–10% (Low)",
    "11%–20% (Medium)",
    ">20% (Deep)"
]


promo_analysis = settled.groupby(
    "Promo_Tier",
    observed=False
).agg(

    Average_Units_Per_Basket=("Units_Sold", "mean"),

    Average_Net_Sales_Per_Basket=("Net_Sales", "mean"),

    Receipt_Count=("Receipt_ID", "nunique")

)


promo_analysis = promo_analysis.reindex(promo_order)

promo_analysis = promo_analysis.reset_index().round(2)

display_table(
    "9. PROMO DISCOUNT TIER BASKET ANALYSIS",
    promo_analysis
)

save_report(
    promo_analysis,
    "gold_promo_tier_analysis.csv"
)


# 13. TENDER TYPE ADOPTION

tender_analysis = settled.groupby(
    "Tender_Type"
).agg(

    Receipt_Count=("Receipt_ID", "nunique"),

    Net_Sales=("Net_Sales", "sum")

).reset_index()


tender_analysis["Sales_Share_Percent"] = (
    tender_analysis["Net_Sales"] / net_sales * 100
)

tender_analysis["ABV"] = (
    tender_analysis["Net_Sales"] / tender_analysis["Receipt_Count"]
)

tender_analysis = tender_analysis.round(2)

display_table("10A. TENDER TYPE ADOPTION", tender_analysis)

save_report(tender_analysis, "gold_tender_adoption.csv")


# TENDER TYPE SHARE BY CITY

tender_city = pd.crosstab(
    settled["Tender_Type"],
    settled["Store_City"],
    normalize="columns"
) * 100

tender_city = tender_city.round(2).reset_index()

display_table("10B. TENDER TYPE SHARE BY CITY", tender_city)

save_report(tender_city, "gold_tender_by_city.csv")


# 14. COMPLETION MESSAGE

print("\n")
print("=" * 70)
print("CITY PULSE POS GOLD LAYER COMPLETED!")
print("=" * 70)

print("Selected City:", args.city)

print("Total Records:", len(df))

print("Settled Receipts:", total_receipts)

print("All Gold reports saved in the reports/ folder.")