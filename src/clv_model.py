import os
import sys
import json
import joblib
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score

# Add src to python path if run directly
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.config import PROCESSED_DATA_DIR, MODELS_DIR, REPORTS_DIR, MODEL_RANDOM_STATE

def train_clv_model():
    """Trains regression models using log-transformations to predict customer lifetime value."""
    segmented_path = PROCESSED_DATA_DIR / "customer_segments.csv"
    if not segmented_path.exists():
        raise FileNotFoundError(f"Segmented customer features file not found at {segmented_path}. Run segmentation.py first.")
        
    print(f"Loading segmented customer features from {segmented_path}...")
    df = pd.read_csv(segmented_path)
    
    # 1. Define Features and Target
    feature_cols = [
        "Recency", "Recency_Days", "Frequency", "Total_Revenue", "Total_Quantity",
        "Unique_Products", "Active_Months", "AOV", "Return_Rate", "Avg_Days_Between",
        "Customer_Tenure"
    ]
    target_col = "Target_Revenue"
    
    # Preprocess features: clip negative features (like revenue/AOV/quantity if negative due to refunds) to 0
    X = df[feature_cols].copy()
    for col in ["Total_Revenue", "Total_Quantity", "AOV"]:
        X[col] = X[col].clip(lower=0)
    X = X.fillna(0)
    
    # Preprocess target: clip target to 0 (future CLV cannot be negative for prediction purposes)
    y = df[target_col].clip(lower=0).fillna(0)
    
    # Apply log-transformation
    X_log = np.log1p(X)
    y_log = np.log1p(y)
    
    # 2. Train/Test Split on Log Data
    X_train, X_test, y_train, y_test = train_test_split(
        X_log, y_log, test_size=0.20, random_state=MODEL_RANDOM_STATE
    )
    
    # Also keep y in original scale for evaluation
    y_test_orig = y.loc[y_test.index]
    
    print(f"Train size: {X_train.shape[0]} customers")
    print(f"Test size: {X_test.shape[0]} customers")
    
    # 3. Train Models on Log Scale
    print("Training Random Forest Regressor (on log data)...")
    rf_model = RandomForestRegressor(n_estimators=100, random_state=MODEL_RANDOM_STATE, max_depth=6)
    rf_model.fit(X_train, y_train)
    
    print("Training Gradient Boosting Regressor (on log data)...")
    gb_model = GradientBoostingRegressor(n_estimators=100, random_state=MODEL_RANDOM_STATE, max_depth=4, learning_rate=0.05)
    gb_model.fit(X_train, y_train)
    
    # 4. Predictions on Log Scale and Back-transformation
    rf_preds_log = rf_model.predict(X_test)
    gb_preds_log = gb_model.predict(X_test)
    
    rf_preds_orig = np.expm1(rf_preds_log)
    gb_preds_orig = np.expm1(gb_preds_log)
    
    # 5. Baselines (on original scale)
    # Baseline 1: Historical average scaled (Prediction window ~100 days, Observation window ~274 days)
    # Scaling factor = 100 / 274 = 0.365
    scale_factor = 100.0 / 274.0
    hist_test_rev = df.loc[y_test.index, "Total_Revenue"].clip(lower=0)
    baseline_hist_preds = hist_test_rev * scale_factor
    
    # Baseline 2: Mean baseline
    mean_val = np.expm1(y_train).mean()
    baseline_mean_preds = np.full_like(y_test_orig, fill_value=mean_val)
    
    # 6. Evaluate Models (on original scale)
    metrics = {}
    models = {
        "Random Forest": rf_preds_orig,
        "Gradient Boosting": gb_preds_orig,
        "Historical Scaling Baseline": baseline_hist_preds,
        "Mean Baseline": baseline_mean_preds
    }
    
    for name, preds in models.items():
        # Ensure non-negative predictions
        preds_clean = np.clip(preds, a_min=0, a_max=None)
        
        mae = mean_absolute_error(y_test_orig, preds_clean)
        rmse = root_mean_squared_error(y_test_orig, preds_clean)
        r2 = r2_score(y_test_orig, preds_clean)
        
        metrics[name] = {
            "MAE": float(mae),
            "RMSE": float(rmse),
            "R2": float(r2)
        }
        
    print("\nModel Evaluation on Test Set (Original Scale):")
    for name, m in metrics.items():
        print(f"{name:30} | MAE: {m['MAE']:8.2f} | RMSE: {m['RMSE']:8.2f} | R2: {m['R2']:8.4f}")
        
    # Select Best Model based on R2
    best_model_name = "Random Forest" if metrics["Random Forest"]["R2"] > metrics["Gradient Boosting"]["R2"] else "Gradient Boosting"
    best_model = rf_model if best_model_name == "Random Forest" else gb_model
    print(f"\nBest Model selected: {best_model_name}")
    
    # Save the best model
    model_path = MODELS_DIR / "clv_model.joblib"
    joblib.dump(best_model, model_path)
    print(f"Saved best model to {model_path}")
    
    # 7. Apply Best Model to All Customers
    all_preds_log = best_model.predict(X_log)
    df["Predicted_CLV"] = np.expm1(all_preds_log)
    df["Residual"] = df["Target_Revenue"] - df["Predicted_CLV"]
    
    # 8. Define CLV Categories based on Predicted CLV Percentiles
    # High Value: Top 15%
    # Medium Value: Next 35%
    # Low Value: Bottom 50%
    high_thresh = df["Predicted_CLV"].quantile(0.85)
    med_thresh = df["Predicted_CLV"].quantile(0.50)
    
    print(f"\nCLV Categorization Thresholds (Predicted CLV):")
    print(f"High Value Threshold (85th percentile): {high_thresh:.2f}")
    print(f"Medium Value Threshold (50th percentile): {med_thresh:.2f}")
    
    def categorize_clv(val):
        if val >= high_thresh:
            return "High Value"
        elif val >= med_thresh:
            return "Medium Value"
        else:
            return "Low Value"
            
    df["CLV_Category"] = df["Predicted_CLV"].apply(categorize_clv)
    
    # Save predictions
    clv_path = PROCESSED_DATA_DIR / "customer_clv.csv"
    df.to_csv(clv_path, index=False)
    print(f"Saved customer CLV predictions to {clv_path}")
    
    # Save metrics reports
    metrics_json_path = REPORTS_DIR / "model_metrics.json"
    with open(metrics_json_path, "w") as f:
        json.dump({
            "best_model": best_model_name,
            "thresholds": {
                "high_value_85pct": float(high_thresh),
                "medium_value_50pct": float(med_thresh)
            },
            "eval_metrics": metrics
        }, f, indent=4)
        
    metrics_md_path = REPORTS_DIR / "model_metrics.md"
    with open(metrics_md_path, "w") as f:
        f.write("# Model Performance & Evaluation Report\n\n")
        f.write(f"This report details the evaluation of the machine learning pipeline used to predict Customer Lifetime Value (revenue in the 100-day prediction window).\n\n")
        
        f.write("## Test Set Performance Comparison (Original Currency Scale)\n")
        f.write("| Model / Baseline | MAE | RMSE | R-squared (R²) |\n")
        f.write("| :--- | :--- | :--- | :--- |\n")
        for name, m in metrics.items():
            bold = "**" if name == best_model_name else ""
            f.write(f"| {bold}{name}{bold} | £{m['MAE']:.2f} | £{m['RMSE']:.2f} | {m['R2']:.4f} |\n")
            
        f.write(f"\n* **Best Model**: {best_model_name}\n\n")
        
        f.write("## CLV Categorization Scheme\n")
        f.write("We group customers into Value Categories using predicted CLV percentiles:\n\n")
        f.write(f"* **High Value** (Top 15%): Predicted CLV $\\ge$ £{high_thresh:.2f}\n")
        f.write(f"* **Medium Value** (Next 35%): Predicted CLV between £{med_thresh:.2f} and £{high_thresh:.2f}\n")
        f.write(f"* **Low Value** (Bottom 50%): Predicted CLV < £{med_thresh:.2f}\n\n")
        
        f.write("## Feature Importances (Best Model)\n")
        importances = best_model.feature_importances_
        feat_imp_df = pd.DataFrame({
            "Feature": feature_cols,
            "Importance": importances
        }).sort_values(by="Importance", ascending=False)
        
        f.write("| Feature | Relative Importance |\n")
        f.write("| :--- | :--- |\n")
        for idx, row in feat_imp_df.iterrows():
            f.write(f"| {row['Feature']} | {row['Importance']:.4f} |\n")
            
    print(f"Saved model metrics report (Markdown) to {metrics_md_path}")
    
if __name__ == "__main__":
    train_clv_model()
