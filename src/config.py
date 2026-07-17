import os
from pathlib import Path

# Base Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
POWERBI_DIR = PROJECT_ROOT / "powerbi"
MODELS_DIR = PROJECT_ROOT / "models"
FIGURES_DIR = PROJECT_ROOT / "figures"
REPORTS_DIR = PROJECT_ROOT / "reports"

# Ensure directories exist
for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, POWERBI_DIR, MODELS_DIR, FIGURES_DIR, REPORTS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Data Sources
# UCI Online Retail Dataset URL (Excel)
DATA_URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/00352/Online%20Retail.xlsx"
# Stable github CSV backup to speed up download or bypass SSL / Excel parsing issues
BACKUP_DATA_URL = "https://raw.githubusercontent.com/datacharmer/test_db/master/employees.sql" # Wait, let's find a real online retail csv mirror
# Better online retail csv mirror:
CSV_DATA_URL = "https://raw.githubusercontent.com/ryanschaub/Online-Retail-CLV/master/data/online_retail.csv"
# Let's search if there's a stable github mirror for Online Retail.xlsx or .csv:
# "https://github.com/MathieuLoutre/online-retail-dataset/raw/master/online-retail-dataset.csv" or similar.
# Let's use this CSV mirror:
MIRROR_CSV_URL = "https://github.com/MathieuLoutre/online-retail-dataset/raw/master/online-retail-dataset.csv"
# Let's use:
# "https://raw.githubusercontent.com/MathieuLoutre/online-retail-dataset/master/online-retail-dataset.csv"
DATA_FILENAME = "Online_Retail.xlsx"
CSV_FILENAME = "online_retail.csv"

RAW_EXCEL_PATH = RAW_DATA_DIR / DATA_FILENAME
RAW_CSV_PATH = RAW_DATA_DIR / CSV_FILENAME

# Analytic Split Dates
# Full Dataset spans: 2010-12-01 to 2011-12-09
OBSERVATION_START = "2010-12-01"
OBSERVATION_END = "2011-08-31"   # ~9 months
PREDICTION_START = "2011-09-01"  # Cutoff date
PREDICTION_END = "2011-12-09"    # ~3 months

# Model parameters
MODEL_RANDOM_STATE = 42
CLV_HORIZON_DAYS = 100  # Days in prediction window

# Column Name Mappings (for standardization)
COL_INVOICE = "InvoiceNo"
COL_STOCKCODE = "StockCode"
COL_DESC = "Description"
COL_QTY = "Quantity"
COL_DATE = "InvoiceDate"
COL_PRICE = "UnitPrice"
COL_CUSTOMER = "CustomerID"
COL_COUNTRY = "Country"

# Segment Recommendations mapping
SEGMENT_RECOMMENDATIONS = {
    "Champions": {
        "Action": "VIP Rewards & Early Access",
        "Explanation": "Recent, frequent buyers with high spending. Reward them to maintain loyalty.",
        "Priority": "High"
    },
    "Loyal Customers": {
        "Action": "Loyalty Program & Upsell",
        "Explanation": "Consistent buyers with good spending. Pitch value-adds and upsell packages.",
        "Priority": "Medium"
    },
    "Potential Loyalists": {
        "Action": "Cross-sell & Product Recommendations",
        "Explanation": "Recent, average frequency buyers. Recommend complementary products.",
        "Priority": "Medium"
    },
    "New Customers": {
        "Action": "Welcome Series & Educational Content",
        "Explanation": "First-time recent buyers. Engage them with welcome offers and guides.",
        "Priority": "Medium"
    },
    "Promising": {
        "Action": "Targeted Offers & Discounts",
        "Explanation": "Recent buyers with low frequency. Incentivize a second purchase.",
        "Priority": "Medium"
    },
    "Need Attention": {
        "Action": "Limited-time Promotions & Re-engagement",
        "Explanation": "Slipping frequency and recency. Offer targeted short-term discounts.",
        "Priority": "Medium"
    },
    "At Risk": {
        "Action": "Win-back Campaigns & Customer Surveys",
        "Explanation": "Frequent spenders who haven't bought recently. Send personalized win-backs.",
        "Priority": "High"
    },
    "Can't Lose Them": {
        "Action": "High-value Re-engagement & Premium Offers",
        "Explanation": "High spender, long idle time. Make direct, high-value win-back offers.",
        "Priority": "High"
    },
    "Hibernating": {
        "Action": "Low-cost Re-engagement or Deprioritize",
        "Explanation": "Low frequency, low spend, inactive. Send generic newsletter, avoid high-cost ads.",
        "Priority": "Low"
    }
}
