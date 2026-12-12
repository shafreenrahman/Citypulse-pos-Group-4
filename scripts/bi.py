import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def load_data(city_filter):
    try:
        df = pd.read_csv("data/silver_data.csv")
        print(f"[INFO] Loaded data/silver_data.csv ({len(df)} rows)")
    except FileNotFoundError:
        df = pd.read_csv("data/cleaned_pos_data.csv")
        print(f"[INFO] Loaded data/cleaned_pos_data.csv ({len(df)} rows)")

    if "Gross_Sales" not in df.columns:
        df["Gross_Sales"] = df["Units_Sold"] * df["Unit_Price"]
    if "Net_Sales" not in df.columns:
        df["Net_Sales"] = df["Gross_Sales"] * (1.0 - df["Promo_Discount"])
    if "Txn_Month" not in df.columns and "Txn_Date" in df.columns:
        df["Txn_Month"] = pd.to_datetime(df["Txn_Date"]).dt.to_period("M").astype(str)
    if "Txn_DayOfWeek" not in df.columns and "Txn_Date" in df.columns:
        df["Txn_DayOfWeek"] = pd.to_datetime(df["Txn_Date"]).dt.day_name()

    if city_filter.upper() != "ALL":
        df = df[df["Store_City"].str.lower() == city_filter.lower()].copy()
        if df.empty:
            raise ValueError(f"No records found for city: {city_filter}")
        print(f"[INFO] Filtered to Store_City = {city_filter} ({len(df)} rows)")

    return df


def load_gold_summary():
    try:
        gold = pd.read_csv("reports/gold_kpi_summary.csv")
        print("[INFO] Loaded reports/gold_kpi_summary.csv")
        return gold
    except FileNotFoundError:
        try:
            gold = pd.read_csv("data/pos_kpi_summary.csv")
            print("[INFO] Loaded data/pos_kpi_summary.csv")
            return gold
        except FileNotFoundError:
            print("[WARN] Gold summary CSV not found; building all charts from Silver data.")
            return pd.DataFrame()


def save_figure(fig, filename):
    fig.tight_layout()
    fig.savefig(f"reports/{filename}", dpi=300)
    plt.close(fig)
    print(f"  -> Exported reports/{filename}")


def generate_charts(df, gold_df, suffix):
    settled = df[df["Receipt_Status"] == "Settled"].copy()
    if settled.empty:
        raise ValueError("No Settled receipts available to plot.")

    # 1. City & Region Sales Leaderboard
    city_sales = (
        settled.groupby("Store_City")["Net_Sales"]
        .sum()
        .sort_values(ascending=True)
    )
    ax = city_sales.plot(
        kind="barh",
        figsize=(9, 4.8),
        color="#1B365D",
        title="Net Sales by Store City (Settled)",
    )
    ax.set_xlabel("Net Sales ($)")
    ax.set_ylabel("Store City")
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    save_figure(ax.get_figure(), f"01_city_sales_leaderboard{suffix}.png")

    # 2. Monthly POS Sales Trend & MoM Growth
    monthly = (
        settled.groupby("Txn_Month", as_index=True)
        .agg(Net_Sales=("Net_Sales", "sum"))
        .sort_index()
    )
    monthly["MoM_Growth_Pct"] = monthly["Net_Sales"].pct_change() * 100

    ax1 = monthly["Net_Sales"].plot(
        kind="bar",
        figsize=(11, 5),
        color="#2B6CB0",
        title="Monthly Net Sales & Month-over-Month (MoM) Growth (2025)",
    )
    ax1.set_xlabel("Transaction Month")
    ax1.set_ylabel("Net Sales ($)", color="#2B6CB0")
    ax1.tick_params(axis="x", rotation=35)

    ax2 = ax1.twinx()
    monthly["MoM_Growth_Pct"].plot(
        kind="line",
        marker="o",
        color="#DD6B20",
        linewidth=2,
        ax=ax2,
    )
    ax2.set_ylabel("MoM Growth (%)", color="#DD6B20")
    save_figure(ax1.get_figure(), f"02_monthly_sales_mom_trend{suffix}.png")

    # 3. Department Net Sales & Top 5 SKUs
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    dept_sales = settled.groupby("Department")["Net_Sales"].sum().sort_values(ascending=False)
    dept_sales.plot(kind="bar", color="#319795", ax=ax1, title="Net Sales by Department")
    ax1.set_xlabel("Department")
    ax1.set_ylabel("Net Sales ($)")
    ax1.tick_params(axis="x", rotation=25)

    top_skus = (
        settled.groupby("Item_SKU")["Net_Sales"]
        .sum()
        .sort_values(ascending=False)
        .head(5)
        .sort_values(ascending=True)
    )
    top_skus.plot(kind="barh", color="#1B365D", ax=ax2, title="Top 5 Item SKUs by Net Sales")
    ax2.set_xlabel("Net Sales ($)")
    ax2.set_ylabel("Item SKU")
    save_figure(fig, f"03_department_and_top5_skus{suffix}.png")

    # 4. Day-of-Week & Shift Performance
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    shift_order = ["Morning", "Afternoon", "Evening", "Weekend-Peak"]
    day_shift = settled.pivot_table(
        index="Txn_DayOfWeek",
        columns="Shift_Name",
        values="Net_Sales",
        aggfunc="sum",
        fill_value=0,
    )
    day_shift = day_shift.reindex(index=[d for d in day_order if d in day_shift.index])
    day_shift = day_shift.reindex(columns=[s for s in shift_order if s in day_shift.columns])

    ax = day_shift.plot(
        kind="bar",
        stacked=True,
        figsize=(10.5, 5),
        title="Net Sales by Day of Week & Store Shift",
    )
    ax.set_xlabel("Day of Week")
    ax.set_ylabel("Net Sales ($)")
    ax.tick_params(axis="x", rotation=20)
    save_figure(ax.get_figure(), f"04_day_shift_performance{suffix}.png")

    # 5. Register Utilization & Median Checkout Speed
    reg_summary = (
        settled.groupby("Register_ID")
        .agg(Net_Sales=("Net_Sales", "sum"), Median_Seconds=("Checkout_Seconds", "median"))
        .sort_values("Net_Sales", ascending=False)
    )
    ax1 = reg_summary["Net_Sales"].plot(
        kind="bar",
        figsize=(10.5, 5),
        color="#2B6CB0",
        title="Register Utilization: Net Sales vs. Median Checkout Speed",
    )
    ax1.set_xlabel("Register ID")
    ax1.set_ylabel("Net Sales ($)", color="#2B6CB0")
    ax1.tick_params(axis="x", rotation=25)

    ax2 = ax1.twinx()
    reg_summary["Median_Seconds"].plot(
        kind="line",
        marker="s",
        color="#C53030",
        linewidth=2,
        ax=ax2,
    )
    ax2.set_ylabel("Median Checkout Duration (sec)", color="#C53030")
    save_figure(ax1.get_figure(), f"05_register_utilization_throughput{suffix}.png")

    # 6. Receipt Status & Void/Refund Loss Audit
    status_dept = df.pivot_table(
        index="Department",
        columns="Receipt_Status",
        values="Gross_Sales",
        aggfunc="sum",
        fill_value=0,
    )
    status_pct = status_dept.div(status_dept.sum(axis=1), axis=0) * 100
    ax = status_pct.plot(
        kind="bar",
        stacked=True,
        figsize=(10, 5),
        title="Gross Sales Share (%) by Receipt Status & Department",
    )
    ax.set_xlabel("Department")
    ax.set_ylabel("Share of Gross Sales (%)")
    ax.tick_params(axis="x", rotation=20)
    save_figure(ax.get_figure(), f"06_receipt_status_loss_audit{suffix}.png")

    # 7. Checkout Speed vs. Cashier Rating Correlation
    bins = [-np.inf, 30, 60, 120, np.inf]
    labels = ["<=30s", "31-60s", "61-120s", ">120s"]
    df["Speed_Bucket"] = pd.cut(df["Checkout_Seconds"], bins=bins, labels=labels)
    corr_val = df["Checkout_Seconds"].corr(df["Cashier_Rating"])
    speed_rating = df.groupby("Speed_Bucket", observed=False)["Cashier_Rating"].mean()

    ax = speed_rating.plot(
        kind="bar",
        figsize=(8.5, 4.8),
        color="#319795",
        ylim=(0, 5.5),
        title=f"Mean Cashier Rating by Checkout Speed (Pearson r = {corr_val:.3f})",
    )
    ax.set_xlabel("Checkout Speed Bucket")
    ax.set_ylabel("Mean Cashier Rating (1.0 - 5.0)")
    ax.tick_params(axis="x", rotation=0)
    save_figure(ax.get_figure(), f"07_checkout_speed_vs_rating{suffix}.png")

    # 8. Promo Discount Tier Basket Elasticity
    promo_bins = [-0.001, 0.0, 0.10, 0.20, 1.0]
    promo_labels = ["0% (Full Price)", "1%-10% (Low)", "11%-20% (Medium)", ">20% (Deep)"]
    settled["Promo_Tier"] = pd.cut(settled["Promo_Discount"], bins=promo_bins, labels=promo_labels)
    promo_summary = settled.groupby("Promo_Tier", observed=False).agg(
        Avg_Units=("Units_Sold", "mean"),
        Avg_Net_Sales=("Net_Sales", "mean"),
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    promo_summary["Avg_Units"].plot(
        kind="bar", color="#1B365D", ax=ax1, title="Avg Units per Basket by Promo Tier"
    )
    ax1.set_xlabel("Promo Tier")
    ax1.set_ylabel("Average Units")
    ax1.tick_params(axis="x", rotation=15)

    promo_summary["Avg_Net_Sales"].plot(
        kind="bar", color="#D69E2E", ax=ax2, title="Avg Net Sales per Basket by Promo Tier"
    )
    ax2.set_xlabel("Promo Tier")
    ax2.set_ylabel("Average Net Sales ($)")
    ax2.tick_params(axis="x", rotation=15)
    save_figure(fig, f"08_promo_discount_elasticity{suffix}.png")

    # 9. Tender Type Adoption & City Cross-Tabulation
    tender_ctab = pd.crosstab(settled["Store_City"], settled["Tender_Type"], normalize="index") * 100
    ax = tender_ctab.plot(
        kind="bar",
        stacked=True,
        figsize=(10, 5),
        title="Tender Type Adoption (%) Across Store Cities",
    )
    ax.set_xlabel("Store City")
    ax.set_ylabel("Receipt Share (%)")
    ax.tick_params(axis="x", rotation=0)
    save_figure(ax.get_figure(), f"09_tender_type_city_crosstab{suffix}.png")

    # 10. Gold Summary Chart (if gold CSV is available)
    if not gold_df.empty and len(gold_df.columns) >= 2:
        numeric_cols = gold_df.select_dtypes(include=[np.number]).columns
        non_num_cols = gold_df.select_dtypes(exclude=[np.number]).columns
        if len(numeric_cols) > 0 and len(non_num_cols) > 0:
            ax = gold_df.head(15).plot(
                kind="bar",
                x=non_num_cols[0],
                y=numeric_cols[0],
                figsize=(10, 4.8),
                color="#805AD5",
                title=f"Gold KPI Summary: {numeric_cols[0]} by {non_num_cols[0]}",
            )
            ax.tick_params(axis="x", rotation=25)
            save_figure(ax.get_figure(), f"10_gold_kpi_summary{suffix}.png")


def main():
    parser = argparse.ArgumentParser(description="City Pulse POS — BI Chart Generator")
    parser.add_argument(
        "--city",
        type=str,
        default="ALL",
        help="Store city filter (default: ALL)",
    )
    args = parser.parse_args()

    df = load_data(args.city)
    gold_df = load_gold_summary()
    suffix = "" if args.city.upper() == "ALL" else f"_{args.city.lower().replace(' ', '_')}"

    generate_charts(df, gold_df, suffix)
    print("[SUCCESS] BI charts exported to reports/")


if __name__ == "__main__":
    main()