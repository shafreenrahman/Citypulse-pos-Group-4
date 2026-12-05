# Capstone Project: City Pulse POS — In-Store Checkout & Terminal Analytics

## Team Information — Citypulse Group - 4

| S.No | Name | Roll No | Role |
| :--- | :--- | :--- | :--- |
| 1 | **Shafreen** | `AU25UG079` | Owner |
| 2 | **Lakshya R** | `AU25UG029` | Member |
| 3 | **Praneeth** | `AU25UG044` | Member |
| 4 | **Jashan** | `AU25UG022` | Member |
| 5 | **Aditya** | `AU25UG002` | Member |

---

## 1. Project Overview
- **Project Name:** City Pulse POS
- **Industry Domain:** Retail (Multi-City In-Store Point-of-Sale Operations)
- **Primary Technology:** Python (`pandas`, `numpy`)
- **Development Environment:** Visual Studio Code (VS Code)
- **Dataset:** `data/raw_data.csv` (1,235 raw POS receipt records across 5 major cities in 2025)

**Business Context:**  
City Pulse POS powers physical checkout lanes and mobile handheld registers across retail stores in **Mumbai, Pune, Bengaluru, Delhi, and Hyderabad**. Store operations exported a full year of register receipt logs (`raw_data.csv`), where barcode scanner double-taps, offline terminal sync delays, and manual cashier overrides introduced data anomalies. This repository implements a reproducible, CLI-enabled **Pandas data cleaning and store analytics pipeline** built in VS Code.

---

## 2. Project Structure

    city-pulse-pos/
    ├── readme.md
    ├── setup.sh
    ├── requirement.txt
    ├── data/
    │   ├── raw_data.csv
    │   ├── cleaned_pos_data.csv
    │   └── pos_kpi_summary.csv
    └── scripts/
        ├── clean.py
        └── analysis.py

*(Execution Outputs: `scripts/clean.py` exports `data/cleaned_pos_data.csv`, and `scripts/analysis.py` prints console KPI tables and exports `data/pos_kpi_summary.csv`.)*

---

## 3. VS Code Setup & Execution Guidelines

### Step 1: Initialize Workspace in VS Code
1. Clone or create a folder named `city-pulse-pos` and place `raw_data.csv` inside `city-pulse-pos/data/`.
2. Open VS Code, go to **File > Open Folder...**, and open `city-pulse-pos`.
3. Launch the VS Code Integrated Terminal with `Ctrl+`` (Windows/Linux) or `Cmd+`` (macOS).

### Step 2: Configure `requirement.txt`
Create `requirement.txt` in the project root:

    pandas>=2.0.0
    numpy>=1.24.0

### Step 3: Configure `setup.sh`
Create `setup.sh` in the project root to provision the folders, virtual environment, and dependencies:

    #!/usr/bin/env bash
    set -e

    echo "Initializing City Pulse POS workspace..."
    mkdir -p data scripts

    if [ ! -d ".venv" ]; then
        python3 -m venv .venv
        echo "Virtual environment created at .venv"
    fi

    source .venv/bin/activate
    pip install --upgrade pip
    pip install -r requirement.txt

    echo "Setup complete! Activate via: source .venv/bin/activate"

*(Windows users can execute `setup.sh` in Git Bash inside VS Code or activate via `.venv\Scripts\activate`.)*

### Step 4: Select Interpreter & Execute Pipeline in VS Code
1. Run `bash setup.sh` in the terminal.
2. Open the Command Palette (`Ctrl+Shift+P` / `Cmd+Shift+P`), select **Python: Select Interpreter**, and choose `./.venv/bin/python`.
3. Run the scripts sequentially (`analysis.py` supports an optional `--city` filter flag via `argparse`):

       python scripts/clean.py
       python scripts/analysis.py --city ALL

#### CLI Arguments (`scripts/analysis.py`)
- `--city`: Filters all analytical reports by store city (`Mumbai`, `Pune`, `Bengaluru`, `Delhi`, `Hyderabad`) or evaluates all cities combined (`ALL`, default).
  - Example: `python scripts/analysis.py --city Mumbai`

---

## 4. Dataset Schema (`data/raw_data.csv`)

| Column Name | Expected Type | Description & Known Data Anomalies |
| :--- | :--- | :--- |
| `Receipt_ID` | `str` | Unique POS receipt identifier (`RCP-20001` onward); contains exact duplicates and duplicate receipt IDs. |
| `Txn_Date` | `datetime64` | Transaction date in 2025; mixed formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `Mon DD, YYYY`, `YYYY/MM/DD`), nulls, and invalid dates (`2025-02-30`, `INVALID_DATE`). |
| `Store_City` | `str` | Retail store city; inconsistent casing, spaces, and typos (`Mumabi`, `Bangalore`, `New Delhi`, `hyd`). |
| `Store_Region` | `str` | Geographic region (`West`, `South`, `North`); ~8% missing values. |
| `Register_ID` | `str` | Checkout terminal ID (`POS-01` to `POS-08`); extra spaces and nulls representing roving handheld terminals. |
| `Shift_Name` | `str` | Store shift (`Morning`, `Afternoon`, `Evening`, `Weekend-Peak`); casing/spacing issues and nulls. |
| `Department` | `str` | Store department (`Electronics`, `Apparel`, `Fresh Produce`, `Home Goods`, `Personal Care`); inconsistent casing/spacing. |
| `Item_SKU` | `str` | Product barcode SKU (e.g., `POS-EL-101`). |
| `Units_Sold` | `int` | Quantity scanned; includes negative returns, zeros, text numbers (`two`, `three`), and scanner errors (`500`, `999`). |
| `Unit_Price` | `float` | Shelf price in USD; includes `$` signs, commas, negative entries, and missing values. |
| `Promo_Discount` | `float` | Coupon/promo discount; mixed formats (`0.15`, `15%`, `10`), invalid values (`-0.1`, `150`), and nulls. |
| `Tender_Type` | `str` | Payment tender (`UPI`, `Credit Card`, `Debit Card`, `Store Wallet`, `Cash`); abbreviations (`CC`, `DC`, `Wallet`), mixed case, and nulls. |
| `Receipt_Status` | `str` | Receipt state (`Settled`, `Refunded`, `Voided`, `Hold`); inconsistent casing. |
| `Cashier_Rating` | `float` | Pin-pad touchscreen rating (`1.0` to `5.0`); includes nulls and out-of-range values (`0.0`, `-1.0`, `6.5`, `7.5`). |
| `Checkout_Seconds` | `int` | Cashier scan-to-receipt duration in seconds; includes `' sec'` suffixes, negative values (`-15`), and nulls. |

---

## 5. Data Cleaning Pipeline (`scripts/clean.py`)

`scripts/clean.py` implements **10 sequential data cleaning and feature engineering rules** using `pandas`:

1. **Receipt Deduplication:** Removed exact duplicate rows (`drop_duplicates()`) and resolved duplicate `Receipt_ID` entries by keeping the first valid receipt.
2. **Whitespace & Text Standardization:** Stripped leading/trailing spaces across all string columns and converted `Shift_Name`, `Department`, and `Receipt_Status` to `Title Case` (preserving `'Weekend-Peak'`). Standardized `Tender_Type` abbreviations (`'cc'`/`'credit card'` -> `'Credit Card'`, `'dc'` -> `'Debit Card'`, `'wallet'` -> `'Store Wallet'`, `'upi'` -> `'UPI'`, `'cash'` -> `'Cash'`, and nulls -> `'Unknown'`).
3. **Store City Normalization:** Mapped all spelling variants and typos in `Store_City` to 5 canonical city names: `'Mumbai'` (`'Mumabi'`), `'Pune'`, `'Bengaluru'` (`'Bangalore'`), `'Delhi'` (`'New Delhi'`), and `'Hyderabad'` (`'hyd'`).
4. **Multi-Format Date Parsing:** Parsed `Txn_Date` across mixed date formats (`pd.to_datetime(..., format='mixed', dayfirst=True, errors='coerce')`) and dropped rows with `NaT`.
5. **Numeric String Sanitization:** Mapped text numbers in `Units_Sold` (`'two'` -> `2`, `'three'` -> `3`); stripped `$` and `,` from `Unit_Price`; stripped `' sec'` suffixes from `Checkout_Seconds`; coerced all three columns to numeric types.
6. **Promo Discount Normalization:** Normalized `Promo_Discount` into clean decimals (`0.0` to `0.80`) by parsing `%` strings (`'15%'` -> `0.15`), scaling whole numbers (`10` -> `0.10`), filling nulls with `0.0`, and resetting out-of-bounds values (`< 0` or `> 0.80`) to `0.0`.
7. **Domain-Driven Imputation:** Imputed missing `Store_Region` from `Store_City` (`Mumbai`/`Pune` -> `'West'`, `Bengaluru`/`Hyderabad` -> `'South'`, `Delhi` -> `'North'`); filled missing `Register_ID` with `'MOBILE-POS'`; filled missing `Shift_Name` with `'Afternoon'`; replaced `Unit_Price <= 0` with `NaN` and imputed using the median `Unit_Price` per `Item_SKU`.
8. **Units & Checkout Duration Outlier Filtering:** Dropped rows where `Units_Sold <= 0` or `Units_Sold > 100` and cast `Units_Sold` to `int`; replaced negative `Checkout_Seconds` (`< 0`) with `NaN` and imputed with the column median (`int`).
9. **Cashier Rating Validation & Imputation:** Set out-of-range `Cashier_Rating` values (`< 1.0` or `> 5.0`) to `NaN`, then imputed missing ratings using the median rating grouped by `Department` (rounded to 1 decimal place).
10. **Feature Engineering & Export:** Derived `Gross_Sales` (`Units_Sold * Unit_Price`), `Net_Sales` (`Gross_Sales * (1 - Promo_Discount)`), `Txn_Month` (`YYYY-MM`), and `Txn_DayOfWeek` (day name); asserted zero remaining nulls, printed a row-audit summary, and exported to `data/cleaned_pos_data.csv`.

---


## 6. Store Performance Findings

> **Note:** *Insert your exact console output values below after executing `python scripts/clean.py` and `python scripts/analysis.py --city ALL`.*

- **Data Hygiene Audit:** Out of `1,235` raw receipt logs, deduplication, invalid date filtering (`NaT`), and unit outlier removal (`<= 0` or `> 100`) retained **`[INSERT_CLEAN_ROWS]`** validated transactions with `0` remaining missing values.
- **Chain Topline Performance:** Settled transactions generated **`$[INSERT_NET_SALES]`** in Net Sales across **`[INSERT_SETTLED_COUNT]`** receipts, yielding an Average Basket Value (ABV) of **`$[INSERT_ABV]`**.
- **Top City & Region:** **`[INSERT_TOP_CITY]`** (`[INSERT_TOP_REGION]` region) led all retail locations with **`[INSERT_CITY_SHARE]%`** of total chain Net Sales.
- **Department & Shift Insights:** **`[INSERT_TOP_DEPT]`** generated the highest departmental revenue, while the **`[INSERT_TOP_SHIFT]`** shift recorded the highest transaction volume and basket size.
- **Checkout Speed & Customer Experience:** Fast checkouts (`<=30s`) achieved an average cashier rating of **`[INSERT_FAST_RATING]` / 5.0**, compared to **`[INSERT_SLOW_RATING]` / 5.0** for transactions exceeding `120s` (Pearson $r =$ **`[INSERT_CORR]`**).
- **Revenue Leakage & Payment Trends:** Voided and refunded receipts accounted for **`$[INSERT_LOST_SALES]`** in lost Gross Sales, while **`[INSERT_TOP_TENDER]`** was the dominant payment tender across all 5 cities.
