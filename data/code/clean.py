"""City Pulse POS - data cleaning pipeline.

Reads  : data/raw_data.csv
Writes : data/cleaned_pos_data.csv

Usage  : python scripts/clean.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw_data.csv"
CLEAN_PATH = ROOT / "data" / "cleaned_pos_data.csv"

CITY_MAP = {
    "mumbai": "Mumbai", "mumabi": "Mumbai",
    "pune": "Pune",
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru",
    "delhi": "Delhi", "new delhi": "Delhi",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
REGION_MAP = {
    "Mumbai": "West", "Pune": "West",
    "Bengaluru": "South", "Hyderabad": "South",
    "Delhi": "North",
}
TENDER_MAP = {
    "cc": "Credit Card", "credit card": "Credit Card",
    "dc": "Debit Card", "debit card": "Debit Card",
    "wallet": "Store Wallet", "store wallet": "Store Wallet",
    "upi": "UPI",
    "cash": "Cash",
}
WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}


def log(msg):
    print(msg)


def parse_promo(value):
    """Convert one raw Promo_Discount value into a decimal between 0 and 0.80."""
    if pd.isna(value):
        return 0.0
    text = str(value).strip()
    is_percent = text.endswith("%")
    try:
        number = float(text.rstrip("%"))
    except ValueError:
        return 0.0
    if is_percent or number > 1:          # '15%' -> 0.15, 10 -> 0.10, 150 -> 1.5
        number = number / 100
    if number < 0 or number > 0.80:       # out-of-bounds -> no discount
        return 0.0
    return round(number, 4)


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    audit = {"rows_raw": len(df)}

    # -- Objective 1: exact duplicates (on raw values) ------------------
    df = df.drop_duplicates()
    audit["after_exact_dedup"] = len(df)

    # -- Objective 2 (part 1): strip whitespace on every string column --
    for col in df.columns:
        df[col] = df[col].astype("string").str.strip()
        df[col] = df[col].replace("", pd.NA)

    # Duplicate Receipt_IDs: keep first (done after stripping so ' RCP-1' == 'RCP-1')
    df = df.drop_duplicates(subset="Receipt_ID", keep="first")
    audit["after_id_dedup"] = len(df)

    # -- Objective 2 (part 2): text standardisation ---------------------
    for col in ["Shift_Name", "Department", "Receipt_Status"]:
        df[col] = df[col].str.title()          # 'WEEKEND-PEAK' -> 'Weekend-Peak'
    df["Tender_Type"] = (
        df["Tender_Type"].str.lower().map(TENDER_MAP).fillna("Unknown")
    )

    # -- Objective 3: city normalisation --------------------------------
    df["Store_City"] = df["Store_City"].str.lower().map(CITY_MAP)
    df = df.dropna(subset=["Store_City"])      # safety: unmapped cities (none expected)

    # -- Objective 4: multi-format date parsing -------------------------
    df["Txn_Date"] = pd.to_datetime(
        df["Txn_Date"], format="mixed", dayfirst=True, errors="coerce"
    )
    df = df.dropna(subset=["Txn_Date"])
    audit["after_date_filter"] = len(df)

    # -- Objective 5: numeric string sanitisation -----------------------
    units = df["Units_Sold"].str.lower().replace(WORD_NUMBERS)
    df["Units_Sold"] = pd.to_numeric(units, errors="coerce")
    df["Unit_Price"] = pd.to_numeric(
        df["Unit_Price"].str.replace(r"[$,]", "", regex=True), errors="coerce"
    )
    df["Checkout_Seconds"] = pd.to_numeric(
        df["Checkout_Seconds"].str.replace(" sec", "", regex=False).str.strip(),
        errors="coerce",
    )
    df["Cashier_Rating"] = pd.to_numeric(df["Cashier_Rating"], errors="coerce")

    # -- Objective 6: promo discount normalisation ----------------------
    df["Promo_Discount"] = df["Promo_Discount"].apply(parse_promo)

    # -- Objective 7: domain-driven imputation --------------------------
    df["Store_Region"] = df["Store_Region"].fillna(df["Store_City"].map(REGION_MAP))
    df["Register_ID"] = df["Register_ID"].fillna("MOBILE-POS")
    df["Shift_Name"] = df["Shift_Name"].fillna("Afternoon")

    df.loc[df["Unit_Price"] <= 0, "Unit_Price"] = np.nan
    sku_median = df.groupby("Item_SKU")["Unit_Price"].transform("median")
    df["Unit_Price"] = df["Unit_Price"].fillna(sku_median)
    df["Unit_Price"] = df["Unit_Price"].fillna(df["Unit_Price"].median())  # SKU with no valid price

    # -- Objective 8: units outliers and checkout duration --------------
    df = df.dropna(subset=["Units_Sold"])
    df = df[(df["Units_Sold"] > 0) & (df["Units_Sold"] <= 100)]
    df["Units_Sold"] = df["Units_Sold"].astype(int)
    audit["after_units_filter"] = len(df)

    df.loc[df["Checkout_Seconds"] < 0, "Checkout_Seconds"] = np.nan
    df["Checkout_Seconds"] = df["Checkout_Seconds"].fillna(df["Checkout_Seconds"].median())
    df["Checkout_Seconds"] = df["Checkout_Seconds"].round().astype(int)

    # -- Objective 9: cashier rating validation -------------------------
    bad = (df["Cashier_Rating"] < 1.0) | (df["Cashier_Rating"] > 5.0)
    df.loc[bad, "Cashier_Rating"] = np.nan
    dept_median = df.groupby("Department")["Cashier_Rating"].transform("median")
    df["Cashier_Rating"] = df["Cashier_Rating"].fillna(dept_median).round(1)
    df["Cashier_Rating"] = df["Cashier_Rating"].fillna(round(df["Cashier_Rating"].median(), 1))

    # -- Objective 10: feature engineering ------------------------------
    df["Gross_Sales"] = (df["Units_Sold"] * df["Unit_Price"]).round(2)
    df["Net_Sales"] = (df["Gross_Sales"] * (1 - df["Promo_Discount"])).round(2)
    df["Txn_Month"] = df["Txn_Date"].dt.strftime("%Y-%m")
    df["Txn_DayOfWeek"] = df["Txn_Date"].dt.day_name()

    df = df.reset_index(drop=True)

    # Convert pandas 'string' columns back to plain object for clean CSV / downstream use
    for col in df.select_dtypes("string").columns:
        df[col] = df[col].astype(object)

    nulls = int(df.isna().sum().sum())
    assert nulls == 0, f"Cleaned data still has {nulls} null values:\n{df.isna().sum()}"

    audit["rows_final"] = len(df)
    print_audit(audit)
    return df


def print_audit(a):
    log("\n=== ROW AUDIT SUMMARY ===")
    log(f"Raw rows                         : {a['rows_raw']:>6}")
    log(f"Removed exact duplicates         : {a['rows_raw'] - a['after_exact_dedup']:>6}")
    log(f"Removed duplicate Receipt_IDs    : {a['after_exact_dedup'] - a['after_id_dedup']:>6}")
    log(f"Removed invalid/missing dates    : {a['after_id_dedup'] - a['after_date_filter']:>6}")
    log(f"Removed Units_Sold outliers      : {a['after_date_filter'] - a['after_units_filter']:>6}")
    log(f"Final rows                       : {a['rows_final']:>6}")
    log(f"Total rows removed               : {a['rows_raw'] - a['rows_final']:>6}"
        f"  ({(a['rows_raw'] - a['rows_final']) / a['rows_raw']:.1%})")
    log("Remaining nulls                  :      0  (assertion passed)")


def main():
    raw = pd.read_csv(RAW_PATH, dtype=str, keep_default_na=False)
    cleaned = clean(raw)
    cleaned.to_csv(CLEAN_PATH, index=False)
    log(f"\nSaved cleaned data -> {CLEAN_PATH.relative_to(ROOT)}  shape={cleaned.shape}")
    return cleaned


if __name__ == "__main__":
    main()
