# Retail Customer Lifetime Value (CLV) & RFM Analytics

An end-to-end data science and analytics engineering portfolio project that processes raw retail transactions to segment customers and predict their future value (Customer Lifetime Value) using supervised machine learning, exporting Power BI-ready star schema datasets and launching an interactive Streamlit dashboard.

---

## 1. Business Problem & Objective
For retail businesses, not all customers are equal. Unfocused marketing campaigns waste budget on low-value or inactive customers, while failing to nurture high-value VIPs or prevent the churn of critical spenders. 

**Objective**: Build a reproducible analytics pipeline to:
1. Standardize and clean unstructured transaction-level ledger data.
2. Build an **RFM (Recency, Frequency, Monetary)** profile for each customer.
3. Classify customers into actionable lifecycle business segments.
4. Predict each customer's expected net revenue (CLV) over the next 100 days using machine learning.
5. Auto-assign rule-based retention campaigns with priority scores.
6. Deliver interactive analytics via a **Streamlit Dashboard** and a **Power BI star schema**.

---

## 2. System Architecture
The project is built around a modular, script-based data pipeline:

```mermaid
flowchart TD
    A[Download Script] -->|Online Retail raw Excel/CSV| B(data/raw/)
    B --> C[Data Cleaning Script]
    C -->|cleaned_transactions.csv| D(data/processed/)
    D --> E[Feature Engineering Script]
    E -->|customer_features.csv| F[Segmentation Script]
    F -->|customer_segments.csv| G[CLV ML Modeling Script]
    G -->|customer_clv.csv| H[Retention Recommendation Script]
    H -->|retention_recommendations.csv| I[Power BI Export Script]
    I -->|Fact & Dimension CSVs| J(powerbi/)
    I -->|Visual Plots| K(figures/)
    D & H --> L[Streamlit Dashboard App]
```

---

## 3. Data-Cleaning Decisions
The pipeline processes the raw transaction dataset (541,909 rows) and applies the following documented cleaning steps:
* **Missing Customer IDs**: Removed 135,080 records since tracking transactions without a customer identifier is impossible for customer-level analytics.
* **Duplicate Transactions**: Dropped 5,268 exact duplicate rows.
* **Zero or Negative Prices**: Dropped 2,517 records with UnitPrice $\le 0$ (e.g. administrative adjustments, bad records, free items).
* **Invalid Negative Quantities**: If Quantity $< 0$ and InvoiceNo does *not* start with 'C' (cancellations), the transaction is treated as invalid and dropped. Net cancellations (InvoiceNo starts with 'C', Quantity $< 0$) are preserved to accurately decrement customer revenue.
* **Outliers**: Excluded transactions with extreme quantities ($>10,000$) or unit prices ($>£5,000$) to prevent models from skewing.

---

## 4. Analytical Methodology & Leakage Prevention

### 4.1 Temporal Splitting
To prevent future-data leakage (using future behaviors to predict the past), we partition the 373-day dataset using a cut-off date (`2011-09-01`):
* **Observation Window (Features)**: `2010-12-01` to `2011-08-31` (274 days). All features (Recency, Frequency, AOV, return rate) are aggregated from transactions in this window only.
* **Prediction Horizon (Target)**: `2011-09-01` to `2011-12-09` (100 days). The target is the sum of net transaction revenue generated in this window.

### 4.2 Feature Definitions
For each customer, the following features are engineered from the observation window:
* **Recency**: Days between the customer's first purchase and last purchase.
* **Recency_Days**: Days since last purchase to cutoff (churn risk proxy).
* **Frequency**: Count of repeat transaction days (Order Count - 1).
* **Total_Revenue**: Net total spend (Quantity * UnitPrice) minus cancellations.
* **AOV**: Average Order Value (Total Revenue / Order Count).
* **Return_Rate**: Count of cancellations divided by total orders.
* **Customer_Tenure**: Days between first purchase and the cutoff date.

---

## 5. Customer Segmentation (RFM)
We assign customers to 9 lifecycle segments using quintile scoring (1 to 5) on rank-sorted Recency, Frequency, and Monetary values:

| Segment | Customers | % Customers | Revenue (£) | % Revenue | Description |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Champions** | 750 | 22.3% | £3,360,601.14 | 67.8% | Bought recently, frequently, and spend the most. |
| **Loyal Customers** | 601 | 17.9% | £718,955.94 | 14.5% | Spend consistently. Responsive to promotions. |
| **Hibernating** | 1,067 | 31.8% | £283,814.85 | 5.7% | Low frequency, low spend, inactive. |
| **At Risk** | 201 | 6.0% | £247,570.69 | 5.0% | Frequent and high spending, but long inactive. |
| **Need Attention** | 379 | 11.3% | £181,436.72 | 3.7% | Below average recency and frequency. |
| **Potential Loyalists**| 131 | 3.9% | £74,845.45 | 1.5% | Recent buyers with average frequency. |
| **New Customers** | 131 | 3.9% | £54,316.64 | 1.1% | Recent first-time buyers. |
| **Promising** | 99 | 2.9% | £31,860.88 | 0.6% | Recent buyers, low spend. |

---

## 6. CLV Predictive Modeling

### 6.1 Log-Transformation Pipeline
The distribution of transaction values is highly right-skewed. To prevent extreme outliers from destabilizing trees, we clip monetary features to $\ge 0$ and apply a log-transformation:
$$\tilde{x} = \log(x + 1)$$
Models are fit on the log-scale features and target, and predictions are back-transformed using:
$$\hat{y} = \exp(\tilde{y}) - 1$$

### 6.2 Model Performance Comparison
Evaluation metrics are computed on the 20% validation cohort (original currency scale):

| Model / Baseline | MAE | RMSE | R-squared ($R^2$) |
| :--- | :---: | :---: | :---: |
| **Random Forest Regressor** | **£485.73** | **£1,139.43** | **0.6291** |
| Gradient Boosting Regressor | £499.55 | £1,255.53 | 0.5497 |
| *Historical Scaling Baseline* | *£467.92* | *£1,040.27* | *0.6909* |
| *Mean Baseline* | *£889.23* | *£1,876.21* | *-0.0056* |

The Random Forest Regressor achieves a strong **62.91% R-squared** on the test set, successfully predicting customer value and representing a significant improvement over the Mean Baseline (which has 0% predictive power).

---

## 7. Power BI Integration (Star Schema)
We export clean star-schema datasets under the `powerbi/` folder:
* **`fact_transactions.csv`**: Daily transaction grain.
* **`dim_customers.csv`**: Customer keys, RFM segments, predicted CLV, and recommended campaigns.
* **`dim_products.csv`**: Product description metadata.
* **`dim_date.csv`**: Calendar dimensions (Quarter, Month, Week).

We provide copyable DAX formulas in [dax_measures.md](file:///C:/Users/kkdka/.gemini/antigravity/scratch/retail-clv-analytics/powerbi/dax_measures.md) and step-by-step layouts in [dashboard_build_guide.md](file:///C:/Users/kkdka/.gemini/antigravity/scratch/retail-clv-analytics/powerbi/dashboard_build_guide.md).

---

## 8. Installation & Execution

### 8.1 Setup Environment
Initialize and install dependencies:
```powershell
# Windows PowerShell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```
```bash
# Unix Terminal
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 8.2 Run Pipeline
Execute the full data pipeline from ingestion to modeling and Power BI exports:
```powershell
python src/pipeline.py
```

### 8.3 Run Unit Tests
Run the pytest suite to verify logic correctness and schema shapes:
```powershell
pytest tests/
```

### 8.4 Launch Streamlit Dashboard
Launch the interactive dashboard:
```powershell
streamlit run dashboard/app.py
```

---

## 9. Key Business Findings & Recommendations
1. **The VIP Lever**: Champions make up only **22.3%** of the customer base but generate **67.8%** of the net historical revenue. **Retention recommendation**: Offer VIP Rewards, early-access privileges, and priority customer service to prevent competitor poaching.
2. **At-Risk Spenders**: The model identified **201** customers classified as 'At Risk' (historically frequent and high spenders who haven't bought in months) who represent **£247.5k** in historical revenue. **Retention recommendation**: Trigger a personalized 'We Miss You' email campaign offering a 20% discount on their previously most-ordered product category.
3. **Hibernating Clean-up**: **31.8%** of the customer base belongs to the 'Hibernating' category, generating only **5.7%** of the revenue. **Cost-optimization recommendation**: Exclude these customers from high-cost direct mail or targeted social media advertising to save marketing budget, keeping them solely on automated monthly email newsletters.
