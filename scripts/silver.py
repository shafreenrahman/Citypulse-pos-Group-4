"""Silver layer: enrich data/bronze_data.csv -> data/silver_data.csv (7 objectives)."""
import pandas as pd

IN = "data/bronze_data.csv"
OUT = "data/silver_data.csv"


def main():
    df = pd.read_csv(IN, parse_dates=["Txn_Date"])

    # 1. Sales features
    df["Gross_Sales"] = df["Units_Sold"] * df["Unit_Price"]
    df["Net_Sales"] = df["Gross_Sales"] * (1 - df["Promo_Discount"])
    df["Promo_Amount"] = df["Gross_Sales"] - df["Net_Sales"]

    # 2. Calendar features
    df["Txn_Month"] = df["Txn_Date"].dt.strftime("%Y-%m")
    df["Txn_DayOfWeek"] = df["Txn_Date"].dt.day_name()
    df["Is_Weekend"] = df["Txn_DayOfWeek"].isin(["Saturday", "Sunday"])

    # 3. Promo tier
    def promo_tier(d):
        if d == 0:
            return "0% (Full Price)"
        if d <= 0.10:
            return "1%–10% (Low)"
        if d <= 0.20:
            return "11%–20% (Medium)"
        return ">20% (Deep)"
    df["Promo_Tier"] = df["Promo_Discount"].apply(promo_tier)


if __name__ == "__main__":
    main()
