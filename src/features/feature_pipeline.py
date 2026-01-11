"""
Feature Engineering Pipeline

Orchestrates the complete feature engineering process:
1. Collect raw data from storage
2. Apply feature scaling/normalization
3. Calculate demand index
4. Store results
"""
import pandas as pd
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.features.feature_scaling import feature_scaler
from src.features.demand_index import demand_calculator
from src.storage.data_service import data_service
from src.utils.logger import get_logger

logger = get_logger("feature_pipeline")


class FeaturePipeline:
    """
    End-to-end feature engineering pipeline.
    
    Workflow:
    1. Load raw data from database
    2. Engineer features (scaling, momentum, trends)
    3. Calculate demand index
    4. Store processed features
    """
    
    def __init__(self):
        self.scaler = feature_scaler
        self.calculator = demand_calculator
    
    def run_daily_pipeline(self, target_date: date = None) -> Dict:
        """
        Run the complete daily feature engineering pipeline.
        
        Args:
            target_date: Date to process (default: today)
        
        Returns:
            Summary dict with processing results
        """
        target_date = target_date or date.today()
        logger.info(f"Starting feature pipeline for {target_date}")
        
        results = {
            "date": target_date,
            "products_processed": 0,
            "success": [],
            "errors": []
        }
        
        # Get all products
        products = data_service.get_all_products()
        
        for product in products:
            try:
                # Calculate demand index (this does all the feature work)
                index_result = self.calculator.calculate_for_product(
                    product.id,
                    target_date
                )
                
                if index_result:
                    # Store to database
                    data_service.store_demand_index(
                        product_id=product.id,
                        index_date=target_date,
                        index_value=index_result['index_value'],
                        direction=index_result['direction'],
                        confidence=index_result['confidence'],
                        component_scores=index_result['scores']
                    )
                    
                    results["success"].append({
                        "product": product.name,
                        "index": index_result['index_value'],
                        "direction": index_result['direction']
                    })
                    results["products_processed"] += 1
                    
            except Exception as e:
                logger.error(f"Error processing {product.name}: {e}")
                results["errors"].append({
                    "product": product.name,
                    "error": str(e)
                })
        
        logger.info(f"Pipeline complete: {results['products_processed']} products processed")
        return results
    
    def get_feature_matrix(
        self,
        days: int = 30,
        products: List[int] = None
    ) -> pd.DataFrame:
        """
        Get a feature matrix for ML model training.
        
        Args:
            days: Number of days of history
            products: List of product IDs (default: all)
        
        Returns:
            DataFrame with features for each product-day combination
        """
        all_products = data_service.get_all_products()
        if products:
            all_products = [p for p in all_products if p.id in products]
        
        all_features = []
        
        for product in all_products:
            # Get trends data
            trends = data_service.get_trends_history(product.id, days)
            
            # Get snapshot data
            snapshots = data_service.get_snapshot_history(product.id, days)
            
            # Get demand index history
            demand = data_service.get_demand_index_history(product.id, days)
            
            # Combine into feature matrix
            if not trends.empty:
                features = trends.copy()
                features['product_id'] = product.id
                features['product_name'] = product.name
                features['brand'] = product.brand
                
                # Merge with snapshots if available
                if not snapshots.empty:
                    features = features.join(snapshots, how='left')
                
                # Merge with demand index if available
                if not demand.empty:
                    features = features.join(demand, how='left')
                
                all_features.append(features.reset_index())
        
        if all_features:
            return pd.concat(all_features, ignore_index=True)
        
        return pd.DataFrame()
    
    def compute_lagged_features(
        self,
        df: pd.DataFrame,
        columns: List[str],
        lags: List[int] = [1, 7, 14]
    ) -> pd.DataFrame:
        """
        Add lagged features for time series modeling.
        
        Args:
            df: DataFrame with time series data
            columns: Columns to create lags for
            lags: List of lag periods
        
        Returns:
            DataFrame with additional lagged columns
        """
        for col in columns:
            if col in df.columns:
                for lag in lags:
                    df[f"{col}_lag_{lag}"] = df.groupby('product_id')[col].shift(lag)
        
        return df
    
    def compute_rolling_features(
        self,
        df: pd.DataFrame,
        columns: List[str],
        windows: List[int] = [7, 14, 30]
    ) -> pd.DataFrame:
        """
        Add rolling mean/std features.
        
        Args:
            df: DataFrame with time series data
            columns: Columns to compute rolling stats for
            windows: List of window sizes
        
        Returns:
            DataFrame with additional rolling columns
        """
        for col in columns:
            if col in df.columns:
                for window in windows:
                    df[f"{col}_mean_{window}d"] = (
                        df.groupby('product_id')[col]
                        .transform(lambda x: x.rolling(window, min_periods=1).mean())
                    )
                    df[f"{col}_std_{window}d"] = (
                        df.groupby('product_id')[col]
                        .transform(lambda x: x.rolling(window, min_periods=1).std())
                    )
        
        return df


# Create singleton instance
feature_pipeline = FeaturePipeline()


# =============================================================================
# CLI
# =============================================================================
if __name__ == "__main__":
    print("=" * 60)
    print("🔧 Feature Engineering Pipeline")
    print("=" * 60)
    
    # Run daily pipeline
    print("\nRunning daily feature pipeline...")
    results = feature_pipeline.run_daily_pipeline()
    
    print(f"\n📊 Results:")
    print(f"  Date: {results['date']}")
    print(f"  Products Processed: {results['products_processed']}")
    
    if results['success']:
        print("\n✅ Successful:")
        for item in results['success'][:5]:  # Show first 5
            emoji = {"rising": "📈", "stable": "➡️", "falling": "📉"}.get(item['direction'], "❓")
            print(f"    {emoji} {item['product']}: {item['index']:.1f}")
    
    if results['errors']:
        print("\n❌ Errors:")
        for item in results['errors']:
            print(f"    {item['product']}: {item['error']}")
    
    print("\n" + "=" * 60)
