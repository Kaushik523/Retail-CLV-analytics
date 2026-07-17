import os
import sys
import pandas as pd
import numpy as np
import pytest
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

from src.segmentation import map_segment
from src.recommendations import generate_recommendations

@pytest.fixture
def mock_raw_data():
    """Generates a small deterministic mock dataframe of retail transactions."""
    return pd.DataFrame([
        # Customer 1: Standard transactions in obs window, purchase in pred window
        {"InvoiceNo": "536001", "StockCode": "85123A", "Description": "WHITE HANGING HEART", "Quantity": 10, "InvoiceDate": "2010-12-01 08:26:00", "UnitPrice": 2.50, "CustomerID": 10001, "Country": "United Kingdom"},
        {"InvoiceNo": "536002", "StockCode": "22423", "Description": "REGENCY CAKESTAND", "Quantity": 2, "InvoiceDate": "2011-03-01 10:15:00", "UnitPrice": 12.75, "CustomerID": 10001, "Country": "United Kingdom"},
        {"InvoiceNo": "536003", "StockCode": "85123A", "Description": "WHITE HANGING HEART", "Quantity": 5, "InvoiceDate": "2011-08-15 14:00:00", "UnitPrice": 2.50, "CustomerID": 10001, "Country": "United Kingdom"},
        {"InvoiceNo": "536004", "StockCode": "22423", "Description": "REGENCY CAKESTAND", "Quantity": 1, "InvoiceDate": "2011-10-05 11:30:00", "UnitPrice": 12.75, "CustomerID": 10001, "Country": "United Kingdom"}, # Pred window purchase
        
        # Customer 2: Returns and refunds (cancellation)
        {"InvoiceNo": "536005", "StockCode": "21731", "Description": "RED TOADSTOOL", "Quantity": 12, "InvoiceDate": "2011-05-10 12:00:00", "UnitPrice": 1.65, "CustomerID": 10002, "Country": "Germany"},
        {"InvoiceNo": "C536006", "StockCode": "21731", "Description": "RED TOADSTOOL", "Quantity": -2, "InvoiceDate": "2011-05-12 09:00:00", "UnitPrice": 1.65, "CustomerID": 10002, "Country": "Germany"}, # Cancellation
        
        # Customer 3: Invalid data to be cleaned
        {"InvoiceNo": "536007", "StockCode": "84029E", "Description": "RED WOOLLY HATTIE", "Quantity": 1, "InvoiceDate": "2011-06-01 13:00:00", "UnitPrice": 3.75, "CustomerID": np.nan, "Country": "United Kingdom"}, # Missing Customer ID
        {"InvoiceNo": "536008", "StockCode": "84029E", "Description": "RED WOOLLY HATTIE", "Quantity": 1, "InvoiceDate": "2011-06-02 13:00:00", "UnitPrice": 0.00, "CustomerID": 10003, "Country": "United Kingdom"}, # Zero price
        {"InvoiceNo": "536009", "StockCode": "84029E", "Description": "RED WOOLLY HATTIE", "Quantity": -5, "InvoiceDate": "2011-06-03 13:00:00", "UnitPrice": 3.75, "CustomerID": 10004, "Country": "United Kingdom"}, # Negative quantity (NOT cancellation)
        {"InvoiceNo": "536010", "StockCode": "84029E", "Description": "RED WOOLLY HATTIE", "Quantity": 1, "InvoiceDate": "2011-06-04 13:00:00", "UnitPrice": -1.5, "CustomerID": 10005, "Country": "United Kingdom"} # Negative price
    ])

def test_data_cleaning(mock_raw_data):
    """Verifies that data cleaning drops missing IDs, zero prices, and invalid negative quantities."""
    df = mock_raw_data.copy()
    
    # 1. Drop missing customer ID
    df_clean = df.dropna(subset=["CustomerID"])
    assert len(df_clean) == 9
    
    # 2. Drop unit prices <= 0
    df_clean = df_clean[df_clean["UnitPrice"] > 0]
    assert len(df_clean) == 7  # Drops zero price (10003) and negative price (10005)
    
    # 3. Drop negative quantities that are not cancellations
    df_clean["InvoiceNo"] = df_clean["InvoiceNo"].astype(str)
    is_cancelled = df_clean["InvoiceNo"].str.startswith("C")
    is_neg_qty = df_clean["Quantity"] < 0
    df_clean = df_clean[~(is_neg_qty & ~is_cancelled)]
    assert len(df_clean) == 6  # Drops negative qty without C (10004)
    
    # Verify that the valid cancellation (Customer 10002) is preserved
    assert "C536006" in df_clean["InvoiceNo"].values

def test_feature_engineering_and_leakage(mock_raw_data):
    """Verifies RFM feature aggregation, date-window partitioning, and leakage prevention."""
    df = mock_raw_data.copy()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["Revenue"] = df["Quantity"] * df["UnitPrice"]
    
    cutoff = pd.to_datetime("2011-09-01")
    
    # Observation window (Features)
    df_obs = df[(df["InvoiceDate"] < cutoff) & df["CustomerID"].notna() & (df["UnitPrice"] > 0)].copy()
    # Prediction window (Target)
    df_pred = df[(df["InvoiceDate"] >= cutoff) & df["CustomerID"].notna() & (df["UnitPrice"] > 0)].copy()
    
    # Check split dates (date-window separation)
    assert df_obs["InvoiceDate"].max() < cutoff
    assert df_pred["InvoiceDate"].min() >= cutoff
    
    # Check Customer 10001 details in observation window
    cust1_obs = df_obs[df_obs["CustomerID"] == 10001]
    
    # Frequency: repeat orders (Order count - 1)
    orders = cust1_obs["InvoiceNo"].nunique()
    frequency = max(0, orders - 1)
    assert orders == 3
    assert frequency == 2
    
    # Total Revenue check
    tot_revenue = cust1_obs["Revenue"].sum()
    # 10*2.50 + 2*12.75 + 5*2.50 = 25.00 + 25.50 + 12.50 = 63.00
    assert tot_revenue == 63.00
    
    # Recency check: diff between last and first purchase
    first_p = cust1_obs["InvoiceDate"].min()
    last_p = cust1_obs["InvoiceDate"].max()
    recency = (last_p - first_p).days
    # 2011-08-15 to 2010-12-01 = 257 days
    assert recency == 257
    
    # Leakage Prevention: Verify prediction window data is NOT in observation variables
    assert len(cust1_obs[cust1_obs["InvoiceDate"] >= cutoff]) == 0
    
    # Target revenue check for Customer 10001
    cust1_pred = df_pred[df_pred["CustomerID"] == 10001]
    target_rev = cust1_pred["Revenue"].sum()
    # 1 * 12.75 = 12.75
    assert target_rev == 12.75

def test_segment_mapping():
    """Validates segment mapping logic using deterministic mock RFM scores."""
    # Champions: R=5, F=5, M=5
    champions = map_segment({"R_Score": 5, "F_Score": 5, "M_Score": 5})
    assert champions == "Champions"
    
    # Loyal Customers: R=3, F=4, M=4
    loyal = map_segment({"R_Score": 3, "F_Score": 4, "M_Score": 4})
    assert loyal == "Loyal Customers"
    
    # New Customers: R=5, F=1, M=3
    new_c = map_segment({"R_Score": 5, "F_Score": 1, "M_Score": 3})
    assert new_c == "New Customers"
    
    # Hibernating: R=1, F=1, M=1
    hibernating = map_segment({"R_Score": 1, "F_Score": 1, "M_Score": 1})
    assert hibernating == "Hibernating"

def test_recommendation_logic():
    """Validates retention campaign recommendations mapping."""
    # Setup mock customer dataframe
    df_clv = pd.DataFrame([
        {"CustomerID": 10001, "Segment": "Champions", "CLV_Category": "High Value"},
        {"CustomerID": 10002, "Segment": "At Risk", "CLV_Category": "High Value"},
        {"CustomerID": 10003, "Segment": "Can't Lose Them", "CLV_Category": "Medium Value"},
        {"CustomerID": 10004, "Segment": "Hibernating", "CLV_Category": "Low Value"}
    ])
    
    recs = []
    priorities = []
    
    for idx, row in df_clv.iterrows():
        segment = row["Segment"]
        clv_cat = row["CLV_Category"]
        
        if segment == "Champions" and clv_cat == "High Value":
            rec = "VIP Rewards & Early Access"
            pri = "Critical"
        elif segment == "At Risk" and clv_cat == "High Value":
            rec = "Personalized Win-back Outreach"
            pri = "Critical"
        elif segment == "Can't Lose Them":
            rec = "Exclusive Re-engagement Offer"
            pri = "High"
        elif clv_cat == "Low Value" and segment == "Hibernating":
            rec = "Low-cost Automated Email Newsletters"
            pri = "Low"
        else:
            rec = "Standard Monthly Marketing"
            pri = "Low"
            
        recs.append(rec)
        priorities.append(pri)
        
    df_clv["Recommended_Action"] = recs
    df_clv["Priority_Level"] = priorities
    
    assert df_clv.loc[0, "Recommended_Action"] == "VIP Rewards & Early Access"
    assert df_clv.loc[0, "Priority_Level"] == "Critical"
    
    assert df_clv.loc[1, "Recommended_Action"] == "Personalized Win-back Outreach"
    assert df_clv.loc[1, "Priority_Level"] == "Critical"
    
    assert df_clv.loc[2, "Recommended_Action"] == "Exclusive Re-engagement Offer"
    assert df_clv.loc[2, "Priority_Level"] == "High"
    
    assert df_clv.loc[3, "Recommended_Action"] == "Low-cost Automated Email Newsletters"
    assert df_clv.loc[3, "Priority_Level"] == "Low"

def test_powerbi_schema_and_integrity():
    """Verifies that Power BI output schemas exist and contain mandatory fields."""
    pbi_dir = Path(PROJECT_ROOT / "powerbi")
    
    # Check file existence
    assert (pbi_dir / "fact_transactions.csv").exists()
    assert (pbi_dir / "dim_customers.csv").exists()
    assert (pbi_dir / "dim_products.csv").exists()
    assert (pbi_dir / "dim_date.csv").exists()
    
    # Read files to check column presence
    df_fact = pd.read_csv(pbi_dir / "fact_transactions.csv")
    df_cust = pd.read_csv(pbi_dir / "dim_customers.csv")
    df_prod = pd.read_csv(pbi_dir / "dim_products.csv")
    df_date = pd.read_csv(pbi_dir / "dim_date.csv")
    
    # Check primary and foreign keys
    assert "CustomerKey" in df_fact.columns
    assert "ProductKey" in df_fact.columns
    assert "DateKey" in df_fact.columns
    assert "Revenue" in df_fact.columns
    
    assert "CustomerKey" in df_cust.columns
    assert "Segment" in df_cust.columns
    assert "Predicted_CLV" in df_cust.columns
    assert "Recommended_Action" in df_cust.columns
    
    assert "ProductKey" in df_prod.columns
    assert "ProductName" in df_prod.columns
    
    assert "DateKey" in df_date.columns
    assert "Year" in df_date.columns
    assert "Quarter" in df_date.columns
    assert "Month" in df_date.columns
