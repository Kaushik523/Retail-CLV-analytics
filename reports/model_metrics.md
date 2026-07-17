# Model Performance & Evaluation Report

This report details the evaluation of the machine learning pipeline used to predict Customer Lifetime Value (revenue in the 100-day prediction window).

## Test Set Performance Comparison (Original Currency Scale)
| Model / Baseline | MAE | RMSE | R-squared (R²) |
| :--- | :--- | :--- | :--- |
| **Random Forest** | £485.73 | £1139.43 | 0.6291 |
| Gradient Boosting | £499.55 | £1255.53 | 0.5497 |
| Historical Scaling Baseline | £467.92 | £1040.27 | 0.6909 |
| Mean Baseline | £889.23 | £1876.21 | -0.0056 |

* **Best Model**: Random Forest

## CLV Categorization Scheme
We group customers into Value Categories using predicted CLV percentiles:

* **High Value** (Top 15%): Predicted CLV $\ge$ £306.62
* **Medium Value** (Next 35%): Predicted CLV between £27.58 and £306.62
* **Low Value** (Bottom 50%): Predicted CLV < £27.58

## Feature Importances (Best Model)
| Feature | Relative Importance |
| :--- | :--- |
| Total_Revenue | 0.4769 |
| Total_Quantity | 0.1254 |
| Recency_Days | 0.0725 |
| Unique_Products | 0.0685 |
| Active_Months | 0.0662 |
| Recency | 0.0567 |
| AOV | 0.0394 |
| Avg_Days_Between | 0.0342 |
| Customer_Tenure | 0.0277 |
| Frequency | 0.0202 |
| Return_Rate | 0.0123 |
