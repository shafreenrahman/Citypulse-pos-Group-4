import pandas as pd
import numpy as np
import argparse


# 1. COMMAND LINE ARGUMENT

parser = argparse.ArgumentParser()

parser.add_argument(
    "--city",
    type=str,
    default="ALL"
)

args = parser.parse_args()


# 2. LOAD CLEANED DATA

df = pd.read_csv("data/cleaned_pos_data.csv")

# Check city filter

if args.city.upper() != "ALL":

    city = args.city.strip().title()

    if city not in df["Store_City"].unique():
        print("City not found!")
        exit()

    df = df[df["Store_City"] == city]


# Filter settled receipts

settled = df[df["Receipt_Status"] == "Settled"]

if len(settled) == 0:
    print("No settled receipts found!")
    exit()


# List to store KPI results

summary_records = []


# Function to save KPI results

def save_summary(analysis, metric, value):

    record = {
        "Analysis": analysis,
        "Metric": metric,
        "Value": value
    }

    summary_records.append(record)


# Function to display tables

def display_table(title, table):

    print("\n")
    print("=" * 70)
    print(title)
    print("=" * 70)

    print(table.to_string(index=False))


# 3. EXECUTIVE POS TOPLINE KPIs

total_receipts = settled["Receipt_ID"].nunique()

total_units = settled["Units_Sold"].sum()

gross_sales = settled["Gross_Sales"].sum()

net_sales = settled["Net_Sales"].sum()

total_discount = gross_sales - net_sales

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


for index, row in topline.iterrows():

    save_summary(
        "Executive KPIs",
        row["KPI"],
        row["Value"]
    )


# 4. CITY AND REGION LEADERBOARD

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


for index, row in city_sales.iterrows():

    save_summary(
        "City Leaderboard",
        row["Store_City"] + " Net Sales",
        row["Net_Sales"]
    )


# 5. DEPARTMENT AND TOP 5 SKU PERFORMANCE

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
)


department_sales = department_sales.round(2)


display_table(
    "3A. DEPARTMENT PERFORMANCE",
    department_sales
)


# Top 5 products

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


display_table(
    "3B. TOP 5 PRODUCTS BY NET SALES",
    top_skus
)


for index, row in department_sales.iterrows():

    save_summary(
        "Department Performance",
        row["Department"] + " Net Sales",
        row["Net_Sales"]
    )


for index, row in top_skus.iterrows():

    save_summary(
        "Top 5 SKUs",
        row["Item_SKU"] + " Net Sales",
        row["Net_Sales"]
    )


# 6. MONTHLY SALES TREND AND MOM GROWTH

monthly_sales = settled.groupby(
    "Txn_Month"
).agg(

    Net_Sales=("Net_Sales", "sum"),

    Receipt_Count=("Receipt_ID", "nunique")

)


# All 12 months of 2025

months = [
    "2025-01",
    "2025-02",
    "2025-03",
    "2025-04",
    "2025-05",
    "2025-06",
    "2025-07",
    "2025-08",
    "2025-09",
    "2025-10",
    "2025-11",
    "2025-12"
]


monthly_sales = monthly_sales.reindex(
    months,
    fill_value=0
)


monthly_sales.index.name = "Txn_Month"


# Calculate month-over-month growth

monthly_sales["MoM_Growth_Percent"] = (
    monthly_sales["Net_Sales"].pct_change() * 100
)


monthly_sales = monthly_sales.reset_index()


monthly_sales = monthly_sales.round(2)


display_table(
    "4. MONTHLY POS SALES AND MOM GROWTH",
    monthly_sales
)


for index, row in monthly_sales.iterrows():

    save_summary(
        "Monthly Sales",
        row["Txn_Month"] + " Net Sales",
        row["Net_Sales"]
    )

    save_summary(
        "Monthly Sales",
        row["Txn_Month"] + " MoM Growth",
        row["MoM_Growth_Percent"]
    )


# 7. DAY AND SHIFT PERFORMANCE

day_order = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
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


day_sales = day_sales.reindex(
    day_order
).fillna(0)


day_sales = day_sales.reset_index()


day_sales = day_sales.round(2)


display_table(
    "5A. DAY-OF-WEEK PERFORMANCE",
    day_sales
)


# Shift performance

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


shift_sales = shift_sales.reindex(
    shift_order
).fillna(0)


shift_sales = shift_sales.reset_index()


shift_sales = shift_sales.round(2)


display_table(
    "5B. SHIFT PERFORMANCE",
    shift_sales
)

# 8. REGISTER UTILIZATION


register_order = [
    "POS-01",
    "POS-02",
    "POS-03",
    "POS-04",
    "POS-05",
    "POS-06",
    "POS-07",
    "POS-08",
    "MOBILE-POS"
]


register_sales = settled.groupby(
    "Register_ID"
).agg(

    Total_Settled_Receipts=("Receipt_ID", "nunique"),

    Net_Sales=("Net_Sales", "sum"),

    Median_Checkout_Seconds=("Checkout_Seconds", "median")

)


register_sales = register_sales.reindex(
    register_order
).fillna(0)


register_sales = register_sales.reset_index()


register_sales = register_sales.round(2)


display_table(
    "6. REGISTER UTILIZATION AND TERMINAL THROUGHPUT",
    register_sales
)


# 9. RECEIPT STATUS AUDIT

status_order = [
    "Settled",
    "Refunded",
    "Voided",
    "Hold"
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


display_table(
    "7A. RECEIPT STATUS BREAKDOWN",
    status_summary
)


# Receipt status by department

department_status = pd.crosstab(
    df["Department"],
    df["Receipt_Status"],
    normalize="index"
) * 100


department_status = department_status.round(2)


display_table(
    "7B. RECEIPT STATUS BY DEPARTMENT",
    department_status.reset_index()
)


# Gross sales lost through refunds and voids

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


display_table(
    "7C. REFUND AND VOID SALES AUDIT",
    loss_audit
)

# 10. CHECKOUT SPEED AND CASHIER RATING

correlation = df["Checkout_Seconds"].corr(
    df["Cashier_Rating"]
)


print("\n")
print("=" * 70)
print("8. CHECKOUT SPEED VS CASHIER RATING")
print("=" * 70)


print(
    "Pearson Correlation:",
    round(correlation, 4)
)


save_summary(
    "Checkout Correlation",
    "Pearson Correlation",
    correlation
)


# Create checkout speed categories

speed_bins = [
    0,
    30,
    60,
    120,
    np.inf
]


speed_labels = [
    "<=30s",
    "31-60s",
    "61-120s",
    ">120s"
]


df["Checkout_Speed_Bucket"] = pd.cut(
    df["Checkout_Seconds"],
    bins=speed_bins,
    labels=speed_labels,
    include_lowest=True
)


speed_analysis = df.groupby(
    "Checkout_Speed_Bucket",
    observed=False
).agg(

    Mean_Cashier_Rating=("Cashier_Rating", "mean"),

    Receipt_Count=("Receipt_ID", "nunique")

).reset_index()


speed_analysis = speed_analysis.round(2)


display_table(
    "CHECKOUT SPEED BUCKET ANALYSIS",
    speed_analysis
)

# 11. PROMO DISCOUNT TIER ANALYSIS

promo_bins = [
    -0.001,
    0,
    0.10,
    0.20,
    np.inf
]


promo_labels = [
    "0% (Full Price)",
    "1%-10% (Low)",
    "11%-20% (Medium)",
    ">20% (Deep)"
]


settled["Promo_Tier"] = pd.cut(
    settled["Promo_Discount"],
    bins=promo_bins,
    labels=promo_labels,
    include_lowest=True
)


promo_analysis = settled.groupby(
    "Promo_Tier",
    observed=False
).agg(

    Average_Units_Per_Basket=("Units_Sold", "mean"),

    Average_Net_Sales_Per_Basket=("Net_Sales", "mean"),

    Receipt_Count=("Receipt_ID", "nunique")

).reset_index()


promo_analysis = promo_analysis.round(2)


display_table(
    "9. PROMO DISCOUNT TIER BASKET ANALYSIS",
    promo_analysis
)

# 12. TENDER TYPE ADOPTION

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


display_table(
    "10A. TENDER TYPE ADOPTION",
    tender_analysis
)


# Tender type share across cities

tender_city = pd.crosstab(
    settled["Tender_Type"],
    settled["Store_City"],
    normalize="columns"
) * 100


tender_city = tender_city.round(2)


display_table(
    "10B. TENDER TYPE SHARE BY CITY",
    tender_city.reset_index()
)

# 13. EXPORT KPI SUMMARY

summary_df = pd.DataFrame(summary_records)


summary_df.to_csv(
    "data/pos_kpi_summary.csv",
    index=False
)

# 14. COMPLETION MESSAGE

print("\n")
print("=" * 70)
print("CITY PULSE POS ANALYSIS COMPLETED!")
print("=" * 70)


print("Selected City:", args.city)

print("Total Records:", len(df))

print("Settled Receipts:", total_receipts)

print("KPI Summary Saved Successfully!")
