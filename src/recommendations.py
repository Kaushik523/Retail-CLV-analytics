import os
import sys
import pandas as pd
from pathlib import Path

# Add src to python path if run directly
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.config import PROCESSED_DATA_DIR

def generate_recommendations():
    """Generates rule-based retention recommendations for customers using segment and CLV categories."""
    clv_path = PROCESSED_DATA_DIR / "customer_clv.csv"
    if not clv_path.exists():
        raise FileNotFoundError(f"Customer CLV file not found at {clv_path}. Run clv_model.py first.")
        
    print(f"Loading CLV predictions from {clv_path}...")
    df = pd.read_csv(clv_path)
    
    recs = []
    explanations = []
    priorities = []
    
    for idx, row in df.iterrows():
        segment = row["Segment"]
        clv_cat = row["CLV_Category"]
        
        # Rule 1: VIP Champions
        if segment == "Champions" and clv_cat == "High Value":
            rec = "VIP Rewards & Early Access"
            expl = "Customer is an active Champion with high expected future value. Provide premium rewards, dedicated support, and preview invites."
            pri = "Critical"
            
        # Rule 2: At-Risk High Value
        elif segment == "At Risk" and clv_cat == "High Value":
            rec = "Personalized Win-back Outreach"
            expl = "Historically frequent and high-value customer who hasn't purchased recently. Send targeted direct mail or high-value coupon."
            pri = "Critical"
            
        # Rule 3: Can't Lose Them
        elif segment == "Can't Lose Them":
            rec = "Exclusive Re-engagement Offer"
            expl = "Slipping high-value customer. Send a premium 'We Miss You' discount (e.g., 25% off) to prevent permanent churn."
            pri = "High"
            
        # Rule 4: Regular Champions and Loyalists (Cross-sell/Up-sell)
        elif segment in ["Champions", "Loyal Customers"]:
            rec = "Loyalty Program & Product Cross-sell"
            expl = "Highly active customer. Focus on loyalty program advancement and cross-selling related product lines."
            pri = "Medium"
            
        # Rule 5: Potential Loyalists
        elif segment == "Potential Loyalists":
            rec = "Nurture Campaign & Recommendations"
            expl = "Recent buyer showing interest. Send recommended products based on past categories to build habit."
            pri = "Medium"
            
        # Rule 6: New or Promising
        elif segment in ["New Customers", "Promising"]:
            rec = "Welcome Onboarding & First-purchase Discount"
            expl = "Recent first-time buyer. Enroll in welcome email journey and offer a discount on their second purchase."
            pri = "Medium"
            
        # Rule 7: Need Attention
        elif segment == "Need Attention":
            rec = "Limited-time Promotion Re-activation"
            expl = "Customer engagement is slipping. Offer a limited-time incentive to create urgency."
            pri = "Medium"
            
        # Rule 8: Inactive Low Value
        elif clv_cat == "Low Value" and segment == "Hibernating":
            rec = "Low-cost Automated Email Newsletters"
            expl = "Historically low spender who is inactive. Minimize advertising spend. Include only in automated low-cost channels."
            pri = "Low"
            
        # Default fallback
        else:
            rec = "Standard Monthly Marketing"
            expl = "Average value customer. Keep engaged via standard monthly newsletters and promotions."
            pri = "Low"
            
        recs.append(rec)
        explanations.append(expl)
        priorities.append(pri)
        
    df["Recommended_Action"] = recs
    df["Recommendation_Explanation"] = explanations
    df["Priority_Level"] = priorities
    
    # Save the updated recommendations file
    rec_path = PROCESSED_DATA_DIR / "retention_recommendations.csv"
    df.to_csv(rec_path, index=False)
    print(f"Saved retention recommendations to {rec_path}")
    
    # Print sample to console
    print("\nRecommendations Priority Distribution:")
    print(df["Priority_Level"].value_counts())
    
    return df

if __name__ == "__main__":
    generate_recommendations()
