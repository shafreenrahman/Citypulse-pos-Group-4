"""Bronze layer: clean data/raw_data.csv -> data/bronze_data.csv (10 objectives)."""
import numpy as np
import pandas as pd

RAW = "data/raw_data.csv"
OUT = "data/bronze_data.csv"

CITY_MAP = {
    "mumbai": "Mumbai", "mumabi": "Mumbai",
    "pune": "Pune",
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru",
    "delhi": "Delhi", "new delhi": "Delhi",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
REGION_MAP = {"Mumbai": "West", "Pune": "West", "Bengaluru": "South",
              "Hyderabad": "South", "Delhi": "North"}
TENDER_MAP = {
    "cc": "Credit Card", "credit card": "Credit Card",
    "dc": "Debit Card", "debit card": "Debit Card",
    "wallet": "Store Wallet", "store wallet": "Store Wallet",
    "upi": "UPI", "cash": "Cash",
}
WORD_NUMS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%b %d, %Y", "%Y/%m/%d"]

audit = []


def log(step, df):
    audit.append((step, len(df)))
    print(f"{step:<45} rows = {len(df)}")


def parse_dates(series):
    """Try each known format; anything unparseable becomes NaT."""
    out = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    for fmt in DATE_FORMATS:
        mask = out.isna()
        out[mask] = pd.to_datetime(series[mask], format=fmt, errors="coerce")
    return out


def parse_promo(v):
    if pd.isna(v):
        return 0.0
    s = str(v).strip()
    try:
        x = float(s[:-1]) / 100 if s.endswith("%") else float(s)
    except ValueError:
        return 0.0
    if x > 1:               # whole numbers like 10 -> 0.10
        x = x / 100
    return x if 0 <= x <= 0.80 else 0.0


def main():
    df = pd.read_csv(RAW, dtype=str)
    log("Start (raw)", df)

    # 2 (done first so duplicates compare fairly): strip whitespace
    str_cols = df.columns
    for c in str_cols:
        df[c] = df[c].str.strip()

    # 1. Deduplication
    df = df.drop_duplicates()
    log("1a. Exact duplicates removed", df)
    df = df.drop_duplicates(subset="Receipt_ID", keep="first")
    log("1b. Duplicate Receipt_ID removed", df)

    # 2. Text standardisation
    for c in ["Shift_Name", "Department", "Receipt_Status"]:
        df[c] = df[c].str.title()
    df["Tender_Type"] = (df["Tender_Type"].str.lower().map(TENDER_MAP)
                         .fillna("Unknown"))
    log("2. Text standardised", df)

    # 3. City normalisation
    df["Store_City"] = df["Store_City"].str.lower().map(CITY_MAP)
    df = df.dropna(subset=["Store_City"])
    log("3. City normalised", df)

    # 4. Dates
    df["Txn_Date"] = parse_dates(df["Txn_Date"])
    df = df.dropna(subset=["Txn_Date"])
    log("4. Invalid dates dropped", df)

    # 5. Numeric sanitisation
    df["Units_Sold"] = (df["Units_Sold"].str.lower().replace(WORD_NUMS))
    df["Units_Sold"] = pd.to_numeric(df["Units_Sold"], errors="coerce")
    df["Unit_Price"] = pd.to_numeric(
        df["Unit_Price"].str.replace(r"[$,]", "", regex=True), errors="coerce")
    df["Checkout_Seconds"] = pd.to_numeric(
        df["Checkout_Seconds"].str.replace(" sec", "", regex=False), errors="coerce")
    df["Cashier_Rating"] = pd.to_numeric(df["Cashier_Rating"], errors="coerce")
    log("5. Numeric columns coerced", df)

    # 6. Promo discount
    df["Promo_Discount"] = df["Promo_Discount"].apply(parse_promo)
    log("6. Promo discount normalised", df)

    # 7. Domain imputation
    df["Store_Region"] = df["Store_Region"].fillna(df["Store_City"].map(REGION_MAP))
    df["Register_ID"] = df["Register_ID"].fillna("MOBILE-POS")
    df["Shift_Name"] = df["Shift_Name"].fillna("Afternoon")
    df.loc[df["Unit_Price"] <= 0, "Unit_Price"] = np.nan
    sku_median = df.groupby("Item_SKU")["Unit_Price"].transform("median")
    df["Unit_Price"] = df["Unit_Price"].fillna(sku_median)
    df["Unit_Price"] = df["Unit_Price"].fillna(df["Unit_Price"].median())  # SKU with no price at all
    log("7. Domain imputation", df)

    # 8. Units & checkout outliers
    df = df.dropna(subset=["Units_Sold"])
    df = df[(df["Units_Sold"] > 0) & (df["Units_Sold"] <= 100)]
    df["Units_Sold"] = df["Units_Sold"].astype(int)
    df.loc[df["Checkout_Seconds"] < 0, "Checkout_Seconds"] = np.nan
    df["Checkout_Seconds"] = df["Checkout_Seconds"].fillna(
        df["Checkout_Seconds"].median()).astype(int)
    log("8. Outliers filtered", df)

    # 9. Cashier rating
    df.loc[(df["Cashier_Rating"] < 1.0) | (df["Cashier_Rating"] > 5.0), "Cashier_Rating"] = np.nan
    dept_median = df.groupby("Department")["Cashier_Rating"].transform("median")
    df["Cashier_Rating"] = df["Cashier_Rating"].fillna(dept_median).round(1)
    log("9. Cashier rating imputed", df)

    # 10. Verify + export
    df = df.sort_values("Txn_Date").reset_index(drop=True)
    assert df.isna().sum().sum() == 0, f"Nulls remain:\n{df.isna().sum()}"
    df.to_csv(OUT, index=False)
    log("10. Exported", df)
    print(f"\nSaved {OUT}  shape={df.shape}")


if __name__ == "__main__":
    main()