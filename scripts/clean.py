from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw_data.csv"
CLEAN_PATH = ROOT / "data" / "cleaned_pos_data.csv"

CITY_MAP = {
    "mumbai": "Mumbai", "mumabi": "Mumbai", "pune": "Pune",
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru",
    "delhi": "Delhi", "new delhi": "Delhi",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",}

REGION_MAP = {
    "Mumbai": "West", "Pune": "West",
    "Bengaluru": "South", "Hyderabad": "South", "Delhi": "North",}

TENDER_MAP = {
    "cc": "Credit Card", "credit card": "Credit Card",
    "dc": "Debit Card", "debit card": "Debit Card",
    "wallet": "Store Wallet", "store wallet": "Store Wallet",
    "upi": "UPI", "cash": "Cash",}


# 1. Remove duplicates 
def remove_duplicates(df):
    df = df.drop_duplicates()                                   # identical rows
    df = df.drop_duplicates(subset="Receipt_ID", keep="first")  # same receipt ID
    return df

# 2. Clean text 
def clean_text(df):
    for col in ["Shift_Name", "Department", "Receipt_Status"]:
        df[col] = df[col].str.title()                           # 'EVENING' -> 'Evening'
    df["Tender_Type"] = df["Tender_Type"].str.lower().map(TENDER_MAP).fillna("Unknown")
    return df


# 3. Fix city names
def fix_cities(df):
    df["Store_City"] = df["Store_City"].str.lower().map(CITY_MAP)
    return df.dropna(subset=["Store_City"])

# 4. Fix dates
def fix_dates(df):
    df["Txn_Date"] = pd.to_datetime(
        df["Txn_Date"], format="mixed", dayfirst=True, errors="coerce")
    return df.dropna(subset=["Txn_Date"])                       # drop invalid dates

# 5. Turn text into numbers
def fix_numbers(df):
    words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
    df["Units_Sold"] = pd.to_numeric(df["Units_Sold"].str.lower().replace(words), errors="coerce")
    df["Unit_Price"] = pd.to_numeric(df["Unit_Price"].str.replace(r"[$,]", "", regex=True), errors="coerce")
    df["Checkout_Seconds"] = pd.to_numeric(df["Checkout_Seconds"].str.replace(" sec", ""), errors="coerce")
    df["Cashier_Rating"] = pd.to_numeric(df["Cashier_Rating"], errors="coerce")
    return df

# 6. Fix promo discount 
def promo_to_decimal(value):
    if pd.isna(value):
        return 0.0
    text = str(value)
    try:
        number = float(text.replace("%", ""))
    except ValueError:
        return 0.0
    if "%" in text or number > 1:      # '15%' -> 0.15, 10 -> 0.10
        number = number / 100
    if number < 0 or number > 0.80:    # invalid -> no discount
        return 0.0
    return number

def fix_promo(df):
    df["Promo_Discount"] = df["Promo_Discount"].apply(promo_to_decimal)
    return df

# 7. Fill missing values
def fill_missing(df):
    df["Store_Region"] = df["Store_Region"].fillna(df["Store_City"].map(REGION_MAP))
    df["Register_ID"] = df["Register_ID"].fillna("MOBILE-POS")
    df["Shift_Name"] = df["Shift_Name"].fillna("Afternoon")

    df.loc[df["Unit_Price"] <= 0, "Unit_Price"] = np.nan        # bad price -> missing
    sku_median = df.groupby("Item_SKU")["Unit_Price"].transform("median")
    df["Unit_Price"] = df["Unit_Price"].fillna(sku_median)
    df["Unit_Price"] = df["Unit_Price"].fillna(df["Unit_Price"].median())  # backup
    return df

# 8. Remove outliers
def fix_outliers(df):
    df = df.dropna(subset=["Units_Sold"])
    df = df[(df["Units_Sold"] > 0) & (df["Units_Sold"] <= 100)]
    df["Units_Sold"] = df["Units_Sold"].astype(int)

    df.loc[df["Checkout_Seconds"] < 0, "Checkout_Seconds"] = np.nan
    df["Checkout_Seconds"] = df["Checkout_Seconds"].fillna(df["Checkout_Seconds"].median())
    df["Checkout_Seconds"] = df["Checkout_Seconds"].astype(int)
    return df

# 9. Fix cashier ratings
def fix_ratings(df):
    out_of_range = (df["Cashier_Rating"] < 1.0) | (df["Cashier_Rating"] > 5.0)
    df.loc[out_of_range, "Cashier_Rating"] = np.nan
    dept_median = df.groupby("Department")["Cashier_Rating"].transform("median")
    df["Cashier_Rating"] = df["Cashier_Rating"].fillna(dept_median).round(1)
    return df

# 10. Add new columns 
def add_features(df):
    df["Gross_Sales"] = (df["Units_Sold"] * df["Unit_Price"]).round(2)
    df["Net_Sales"] = (df["Gross_Sales"] * (1 - df["Promo_Discount"])).round(2)
    df["Txn_Month"] = df["Txn_Date"].dt.strftime("%Y-%m")
    df["Txn_DayOfWeek"] = df["Txn_Date"].dt.day_name()
    return df

def clean(raw):
    df = raw.copy()
    # Strip spaces from every column and treat empty text as missing
    for col in df.columns:
        df[col] = df[col].str.strip().replace("", np.nan)

    steps = [remove_duplicates, clean_text, fix_cities, fix_dates, fix_numbers,
             fix_promo, fill_missing, fix_outliers, fix_ratings, add_features]
    for step in steps:
        before = len(df)
        df = step(df.copy())
        print(f"{step.__name__:<20} rows: {before} -> {len(df)}")

    df = df.reset_index(drop=True)
    assert df.isna().sum().sum() == 0, "Cleaned data still has missing values!"
    return df

def main():
    raw = pd.read_csv(RAW_PATH, dtype=str, keep_default_na=False)
    print(f"Raw rows: {len(raw)}\n")
    cleaned = clean(raw)
    cleaned.to_csv(CLEAN_PATH, index=False)
    print(f"\nFinal rows: {len(cleaned)} | nulls: 0 | saved to {CLEAN_PATH.name}")

if __name__ == "__main__":
    main()
