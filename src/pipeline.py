import os
import sys
import time
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

# Import module functions
from src.download_data import main as download_main
from src.clean_data import clean_data
from src.feature_engineering import engineer_features
from src.segmentation import segment_customers
from src.clv_model import train_clv_model
from src.recommendations import generate_recommendations
from src.export_powerbi import main as export_main

def run_pipeline():
    """Runs the full Retail CLV Analytics pipeline end-to-end."""
    print("==================================================================")
    print("🚀 STARTING RETAIL CUSTOMER LIFETIME VALUE ANALYTICS PIPELINE")
    print("==================================================================")
    
    start_time = time.time()
    
    # Step 1: Download
    print("\n--- STEP 1: DOWNLOADING RAW DATA ---")
    download_main()
    
    # Step 2: Clean
    print("\n--- STEP 2: CLEANING & QA TRANSACTION DATA ---")
    clean_data()
    
    # Step 3: Feature Engineering
    print("\n--- STEP 3: FEATURE ENGINEERING (OBSERVATION/HOLDONT SPLIT) ---")
    engineer_features()
    
    # Step 4: RFM Segmentation
    print("\n--- STEP 4: RFM CUSTOMER SEGMENTATION ---")
    segment_customers()
    
    # Step 5: CLV Modeling
    print("\n--- STEP 5: TRAINING ML CLV MODEL ---")
    train_clv_model()
    
    # Step 6: Actionable Recommendations
    print("\n--- STEP 6: GENERATING RETENTION CAMPAIGN RECOMMENDATIONS ---")
    generate_recommendations()
    
    # Step 7: Export Star Schema & Figures
    print("\n--- STEP 7: EXPORTING POWER BI CSVs & GENERATING STATIC FIGURES ---")
    export_main()
    
    duration = time.time() - start_time
    print("\n==================================================================")
    print(f"🎉 PIPELINE COMPLETED SUCCESSFULLY IN {duration:.2f} SECONDS!")
    print("==================================================================")

if __name__ == "__main__":
    run_pipeline()
