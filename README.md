# City Pulse POS — In-Store Checkout & Terminal Analytics

## Team Information — Citypulse Group 4

| S.No | Name | Roll No | Role |
|---:|---|---|---|
| 1 | Shafreen | `AU25UG079` | Owner |
| 2 | Lakshya R | `AU25UG029` | Member |
| 3 | Praneeth | `AU25UG044` | Member |
| 4 | Jashan | `AU25UG022` | Member |
| 5 | Aditya | `AU25UG002` | Member |

---

## 1. Project Overview

- **Project Name:** City Pulse POS
- **Industry:** Retail
- **Main Language:** Python
- **Libraries:** pandas, numpy and matplotlib
- **IDE:** Visual Studio Code
- **Dataset:** `data/raw_data.csv`
- **Raw Records:** 1,235 POS receipt records from 2025

City Pulse POS is a Python project that works with checkout data from retail stores in Mumbai, Pune, Bengaluru, Delhi and Hyderabad.

The original data contains problems such as duplicate receipts, incorrect city names, missing values, invalid dates and incorrect numbers.

The project cleans this data, adds useful columns, creates business reports and displays the results using charts.

## 2. Project Structure

```text
city_pulse_pos_v2/
│
├── data/
│   ├── raw_data.csv
│   ├── bronze_data.csv
│   └── silver_data.csv
│
├── scripts/
│   ├── bronze.py
│   ├── silver.py
│   ├── gold.py
│   └── bi.py
│
├── reports/
│   ├── gold_*.csv
│   └── *.png
│
├── scale_check/
│   └── raw_data_70k.csv
│
├── capstone_instructions.md
├── readme.md
├── requirement.txt
└── setup.sh
```

### What are these files?

- `raw_data.csv` contains the original checkout records.
- `bronze.py` cleans the original data.
- `silver.py` adds useful columns and calculations.
- `gold.py` creates business reports.
- `bi.py` creates charts.
- `reports/` stores the generated CSV reports and chart images.
- `scale_check/` contains an additional large dataset for testing.

## 3. Tools and Libraries

- **Python:** Used to write the program.
- **Pandas:** Used to read, clean and analyse CSV data.
- **NumPy:** Included as a supporting data library.
- **Matplotlib:** Used to create charts.
- **VS Code:** Used to write and run the Python files.

## 4. Dataset Information

The raw dataset contains 1,235 receipt records and 15 columns.

Some important columns are:

| Column | Meaning |
|---|---|
| `Receipt_ID` | Receipt number |
| `Txn_Date` | Date of the transaction |
| `Store_City` | City of the store |
| `Store_Region` | Region of the store |
| `Register_ID` | Checkout register number |
| `Shift_Name` | Store shift |
| `Department` | Product department |
| `Item_SKU` | Product code |
| `Units_Sold` | Number of units sold |
| `Unit_Price` | Price of one unit |
| `Promo_Discount` | Discount applied |
| `Tender_Type` | Payment method |
| `Receipt_Status` | Receipt status |
| `Cashier_Rating` | Customer rating for the cashier |
| `Checkout_Seconds` | Time taken for checkout |

The data includes different date formats, spelling mistakes, duplicate records, missing values and invalid numeric values.

## 5. How the Project Works

The project has four steps.

### Step 1: Bronze — Data Cleaning

File: `scripts/bronze.py`

This file cleans the original CSV data.

It performs tasks such as:

1. Removes duplicate records.
2. Removes extra spaces.
3. Corrects city names.
4. Converts dates into a common format.
5. Changes text numbers into numeric values.
6. Corrects discount values.
7. Fills missing values.
8. Removes invalid quantities.
9. Checks cashier ratings.
10. Saves the cleaned data.

**Output:** `data/bronze_data.csv`

### Step 2: Silver — Adding Useful Information

File: `scripts/silver.py`

This file reads the cleaned data and adds new columns.

It calculates:

- Gross sales
- Net sales
- Promotion amount
- Transaction month
- Transaction weekday
- Weekend information
- Promotion category
- Checkout speed category
- Mobile POS information
- Sales lost from refunds and voids

**Output:** `data/silver_data.csv`

### Step 3: Gold — Business Reports

File: `scripts/gold.py`

This file analyses the data and creates CSV reports.

The reports cover:

1. Overall business performance.
2. Sales by city and region.
3. Sales by department.
4. Top five products.
5. Monthly sales.
6. Weekday and shift performance.
7. Register usage.
8. Receipt status and lost sales.
9. Checkout speed and cashier ratings.
10. Promotion and payment method analysis.

The program also supports a city filter using `--city`.

**Output:** CSV reports saved in the `reports/` folder.

### Step 4: BI — Charts

File: `scripts/bi.py`

This file uses Matplotlib to create 11 charts.

The charts show:

1. Overall business performance.
2. Sales by city.
3. Department sales.
4. Top five products.
5. Monthly sales.
6. Weekday and shift performance.
7. Register usage.
8. Receipt status.
9. Checkout speed and cashier ratings.
10. Promotion categories.
11. Payment methods by city.

**Output:** 11 PNG chart images saved in the `reports/` folder.

## 6. VS Code Setup and Execution

### Step 1: Open the Project

1. Extract the project ZIP file.
2. Open VS Code.
3. Select **File → Open Folder**.
4. Select the `city_pulse_pos_v2` folder.
5. Open the terminal in VS Code.

### Step 2: Install the Requirements

Run:

```bash
bash setup.sh
```

Activate the virtual environment:

```bash
source .venv/bin/activate
```

### Step 3: Run the Python Files

Run the files one by one in this order:

```bash
python scripts/bronze.py
```

```bash
python scripts/silver.py
```

```bash
python scripts/gold.py --city ALL
```

```bash
python scripts/bi.py
```

To create reports for only Bengaluru, run:

```bash
python scripts/gold.py --city Bengaluru
```

Other supported city names are Mumbai, Pune, Delhi and Hyderabad.

## 7. Project Results

The following results were obtained by running the project on the supplied dataset.

### Data Cleaning Results

- Original records: **1,235**
- Records after cleaning: **1,119**
- Missing values after cleaning: **0**
- Columns in the Silver dataset: **25**

### Business Analysis Results

- Total settled receipts: **914**
- Total units sold: **2,411**
- Gross sales: **$318,615.25**
- Promotion discounts: **$23,313.56**
- Net sales: **$295,301.66**
- Average basket value: **$323.09**

### Store Performance Findings

- **Top city:** Bengaluru, with net sales of **$80,001.50** and a **27.09%** share of chain net sales.
- **Top department:** Electronics, with net sales of **$174,357.74**.
- **Shift performance:** Afternoon and Evening both had the highest number of settled receipts, with **281** each. Evening had the highest shift net sales at **$94,462.35**.
- **Highest average basket value by shift:** Morning, at **$347.04**.
- **Checkout ratings:** Checkouts of 30 seconds or less had an average rating of **4.60/5**, while checkouts over 120 seconds had an average rating of **3.54/5**.
- **Checkout time and rating:** The Pearson correlation was **-0.6798**, showing a negative relationship in this dataset.
- **Refund and void sales:** These receipts represented **$76,665.08** in gross sales.
- **Most used payment method:** UPI, with **298** settled receipts.

## 8. Conclusion

City Pulse POS shows how Python can be used to work with real-world checkout data.

The project cleans the data, calculates sales information, compares store performance and creates charts. It also helped us practise Python, Pandas, CSV handling, data analysis and data visualization.

The reports can help a retail business understand sales, payment methods, checkout speed and store performance across different cities.
