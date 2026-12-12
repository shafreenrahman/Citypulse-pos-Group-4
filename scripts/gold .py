"""Gold layer: store KPIs. Usage: python scripts/gold.py --city ALL|Mumbai|Pune|Bengaluru|Delhi|Hyderabad"""
import argparse
import pandas as pd

IN = "data/silver_data.csv"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SHIFTS = ["Morning", "Afternoon", "Evening", "Weekend-Peak"]
SPEED = ["<=30s", "31-60s", "61-120s", ">120s"]
TIERS = ["0% (Full Price)", "1%–10% (Low)", "11%–20% (Medium)", ">20% (Deep)"]


def show(title, df, name):
    print(f"\n=== {title} ===")
    print(df.round(2).to_string())
    df.round(2).to_csv(f"reports/gold_{name}.csv")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", default="ALL", help="City filter (default ALL)")
    args = ap.parse_args()

    df = pd.read_csv(IN)
    if args.city.upper() != "ALL":
        df = df[df["Store_City"].str.lower() == args.city.lower()]
        if df.empty:
            raise SystemExit(f"No rows for city '{args.city}'")
    settled = df[df["Receipt_Status"] == "Settled"]
    print(f"City filter: {args.city} | receipts: {len(df)} | settled: {len(settled)}")

    # 1. Topline KPIs
    kpi = pd.Series({
        "Total Settled Receipts": len(settled),
        "Total Units Sold": settled["Units_Sold"].sum(),
        "Gross Sales": settled["Gross_Sales"].sum(),
        "Total Promo Discount": settled["Promo_Amount"].sum(),
        "Net Sales": settled["Net_Sales"].sum(),
        "Average Basket Value": settled["Net_Sales"].mean(),
    }, name="Value").to_frame()
    show("1. Topline KPIs", kpi, "kpis")

    # 2. City & region leaderboard
    city = settled.groupby(["Store_Region", "Store_City"]).agg(
        Net_Sales=("Net_Sales", "sum"), Receipts=("Receipt_ID", "count"),
        ABV=("Net_Sales", "mean"))
    city["Share_%"] = city["Net_Sales"] / city["Net_Sales"].sum() * 100
    city = city.sort_values("Net_Sales", ascending=False)
    show("2. City & Region Leaderboard", city, "city_leaderboard")

    # 3. Department & top 5 SKUs
    dept = settled.groupby("Department").agg(
        Net_Sales=("Net_Sales", "sum"), Units=("Units_Sold", "sum"),
        Avg_Promo_Pct=("Promo_Discount", lambda s: s.mean() * 100)
    ).sort_values("Net_Sales", ascending=False)
    show("3a. Department Performance", dept, "department")
    sku = (settled.groupby("Item_SKU")["Net_Sales"].sum()
           .sort_values(ascending=False).head(5).to_frame())
    show("3b. Top 5 SKUs", sku, "top5_skus")

    # 4. Monthly trend + MoM
    month = settled.groupby("Txn_Month").agg(
        Net_Sales=("Net_Sales", "sum"), Receipts=("Receipt_ID", "count"))
    month["MoM_Growth_%"] = month["Net_Sales"].pct_change() * 100
    show("4. Monthly Trend", month, "monthly_trend")

    # 5. Day of week & shift
    def perf(col, order):
        g = settled.groupby(col).agg(Net_Sales=("Net_Sales", "sum"),
                                     Receipts=("Receipt_ID", "count"),
                                     ABV=("Net_Sales", "mean"))
        return g.reindex(order)
    show("5a. Day of Week", perf("Txn_DayOfWeek", DAYS), "day_of_week")
    show("5b. Shift", perf("Shift_Name", SHIFTS), "shift")

    # 6. Register utilisation
    reg = settled.groupby("Register_ID").agg(
        Settled_Receipts=("Receipt_ID", "count"), Net_Sales=("Net_Sales", "sum"),
        Median_Checkout_Sec=("Checkout_Seconds", "median"))
    show("6. Register Utilization", reg, "register")

    # 7. Status & loss audit (all statuses)
    status = df["Receipt_Status"].value_counts(normalize=True).mul(100).to_frame("Share_%")
    status["Gross_Sales_Lost"] = df.groupby("Receipt_Status")["Sales_Lost"].sum()
    show("7a. Receipt Status", status, "receipt_status")
    by_dept = pd.crosstab(df["Department"], df["Receipt_Status"], normalize="index") * 100
    by_dept["Gross_Sales_Lost"] = df.groupby("Department")["Sales_Lost"].sum()
    show("7b. Status by Department", by_dept, "status_by_department")

    # 8. Speed vs rating
    corr = df["Checkout_Seconds"].corr(df["Cashier_Rating"])
    print(f"\nPearson correlation (Checkout_Seconds vs Cashier_Rating): {corr:.3f}")
    speed = df.groupby("Checkout_Speed_Bucket").agg(
        Mean_Rating=("Cashier_Rating", "mean"), Receipts=("Receipt_ID", "count")
    ).reindex(SPEED)
    show("8. Speed vs Rating", speed, "speed_vs_rating")

    # 9. Promo tier elasticity
    promo = settled.groupby("Promo_Tier").agg(
        Avg_Units_per_Basket=("Units_Sold", "mean"),
        Avg_Net_Sales_per_Basket=("Net_Sales", "mean")
    ).reindex(TIERS)
    show("9. Promo Tier Elasticity", promo, "promo_tier")

    # 10. Tender adoption + crosstab
    tender = df.groupby("Tender_Type").agg(
        Receipts=("Receipt_ID", "count"), Net_Sales=("Net_Sales", "sum"),
        ABV=("Net_Sales", "mean"))
    tender["Sales_Share_%"] = tender["Net_Sales"] / tender["Net_Sales"].sum() * 100
    show("10a. Tender Adoption", tender, "tender")
    ct = pd.crosstab(df["Tender_Type"], df["Store_City"], normalize="columns") * 100
    show("10b. Tender Share % by City", ct, "tender_by_city")


if __name__ == "__main__":
    main()
