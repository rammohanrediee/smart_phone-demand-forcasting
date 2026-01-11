"""
Demand Index Calculator

The demand index is a composite score (0-100) that represents
the overall health of a phone's market demand.

Formula:
    demand_index = (
        0.25 * search_score +      # Google Trends interest
        0.20 * review_score +      # Review momentum
        0.20 * rank_score +        # Category rank
        0.15 * rating_score +      # Star rating
        0.20 * price_score         # Price competitiveness
    )
"""
import pandas as pd
import numpy as np
from datetime import date, datetime, timedelta
from typing import Dict, Optional, Tuple

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.features.feature_scaling import feature_scaler
from src.storage.data_service import data_service
from src.storage.models import Product
from src.utils.logger import get_logger

logger = get_logger("demand_index")


# Demand Index Weights
WEIGHTS = {
    "search": 0.25,   # Google Trends search interest
    "review": 0.20,   # Review momentum
    "rank": 0.20,     # Category rank
    "rating": 0.15,   # Star rating
    "price": 0.20     # Price competitiveness
}


class DemandIndexCalculator:
    """
    Calculates the composite demand index for each phone.
    
    The index combines multiple signals into a single 0-100 score
    that represents demand health.
    """
    
    def __init__(self, weights: Dict[str, float] = None):
        """
        Initialize with optional custom weights.
        
        Args:
            weights: Dict with keys 'search', 'review', 'rank', 'rating', 'price'
        """
        self.weights = weights or WEIGHTS
        self._validate_weights()
    
    def _validate_weights(self):
        """Ensure weights sum to 1.0"""
        total = sum(self.weights.values())
        if abs(total - 1.0) > 0.001:
            logger.warning(f"Weights sum to {total}, normalizing to 1.0")
            for key in self.weights:
                self.weights[key] /= total
    
    def calculate_for_product(
        self,
        product_id: int,
        target_date: date = None,
        days_lookback: int = 30
    ) -> Optional[Dict]:
        """
        Calculate demand index for a single product.
        
        Args:
            product_id: Product ID
            target_date: Date to calculate for (default: today)
            days_lookback: Days of history to use for calculations
        
        Returns:
            Dict with index_value, direction, confidence, and component scores
        """
        target_date = target_date or date.today()
        
        # Get historical data
        trends_df = data_service.get_trends_history(product_id, days_lookback)
        snapshot_df = data_service.get_snapshot_history(product_id, days_lookback)
        
        # Calculate component scores
        scores = {}
        
        # 1. Search Score (Google Trends)
        if not trends_df.empty:
            search_normalized = feature_scaler.normalize_search_interest(
                trends_df['search_interest']
            )
            scores['search'] = float(search_normalized.iloc[-1]) if len(search_normalized) > 0 else 50.0
        else:
            scores['search'] = 50.0  # Neutral if no data
            logger.warning(f"No trends data for product {product_id}")
        
        # 2-5. Amazon-based scores
        if not snapshot_df.empty:
            latest = snapshot_df.iloc[-1]
            
            # Price Score
            if pd.notna(latest.get('price')) and pd.notna(latest.get('list_price')):
                price_series = pd.Series([latest['price']])
                list_series = pd.Series([latest['list_price']])
                price_normalized = feature_scaler.normalize_price_score(price_series, list_series)
                scores['price'] = float(price_normalized.iloc[0])
            else:
                scores['price'] = 50.0
            
            # Rating Score
            if pd.notna(latest.get('rating')):
                rating_normalized = feature_scaler.normalize_rating_score(
                    pd.Series([latest['rating']])
                )
                scores['rating'] = float(rating_normalized.iloc[0])
            else:
                scores['rating'] = 50.0
            
            # Review Momentum
            if 'review_count' in snapshot_df.columns:
                review_normalized = feature_scaler.normalize_review_momentum(
                    snapshot_df['review_count']
                )
                scores['review'] = float(review_normalized.iloc[-1])
            else:
                scores['review'] = 50.0
            
            # Rank Score
            if pd.notna(latest.get('category_rank')):
                rank_normalized = feature_scaler.normalize_rank_score(
                    pd.Series([latest['category_rank']])
                )
                scores['rank'] = float(rank_normalized.iloc[0])
            else:
                scores['rank'] = 50.0
        else:
            # No Amazon data - use neutral scores
            scores['price'] = 50.0
            scores['rating'] = 50.0
            scores['review'] = 50.0
            scores['rank'] = 50.0
            logger.warning(f"No snapshot data for product {product_id}")
        
        # Calculate weighted demand index
        index_value = sum(
            self.weights[key] * scores[key]
            for key in self.weights
        )
        
        # Determine direction
        direction = self._calculate_direction(product_id, index_value, days_lookback)
        
        # Calculate confidence
        data_points = len(trends_df) + len(snapshot_df)
        completeness = min(data_points / (days_lookback * 2), 1.0)
        confidence = feature_scaler.calculate_confidence(
            data_points=data_points,
            data_completeness=completeness,
            trend_consistency=0.7  # TODO: Calculate actual consistency
        )
        
        result = {
            'product_id': product_id,
            'date': target_date,
            'index_value': round(index_value, 2),
            'direction': direction,
            'confidence': confidence,
            'scores': scores
        }
        
        logger.info(f"Product {product_id}: index={index_value:.1f}, direction={direction}")
        return result
    
    def _calculate_direction(
        self,
        product_id: int,
        current_index: float,
        days_lookback: int
    ) -> str:
        """
        Determine if demand is rising, stable, or falling.
        Compares current index to historical average.
        """
        # Get historical demand indices
        history = data_service.get_demand_index_history(product_id, days_lookback)
        
        if history.empty or len(history) < 3:
            return 'stable'  # Not enough history
        
        # Compare to 7-day average
        recent_avg = history['index_value'].tail(7).mean()
        older_avg = history['index_value'].head(7).mean()
        
        if pd.isna(recent_avg) or pd.isna(older_avg):
            return 'stable'
        
        change_pct = ((recent_avg - older_avg) / older_avg) * 100
        
        if change_pct > 5:
            return 'rising'
        elif change_pct < -5:
            return 'falling'
        else:
            return 'stable'
    
    def calculate_all_products(
        self,
        target_date: date = None,
        save_to_db: bool = True
    ) -> pd.DataFrame:
        """
        Calculate demand index for all products.
        
        Args:
            target_date: Date to calculate for
            save_to_db: Whether to save results to database
        
        Returns:
            DataFrame with results for all products
        """
        target_date = target_date or date.today()
        products = data_service.get_all_products()
        
        results = []
        for product in products:
            result = self.calculate_for_product(product.id, target_date)
            if result:
                result['product_name'] = product.name
                result['brand'] = product.brand
                results.append(result)
                
                # Save to database
                if save_to_db:
                    data_service.store_demand_index(
                        product_id=product.id,
                        index_date=target_date,
                        index_value=result['index_value'],
                        direction=result['direction'],
                        confidence=result['confidence'],
                        component_scores=result['scores']
                    )
        
        if results:
            df = pd.DataFrame(results)
            return df.sort_values('index_value', ascending=False)
        
        return pd.DataFrame()
    
    def get_demand_summary(self) -> Dict:
        """
        Get a summary of current demand across all products.
        
        Returns:
            Dict with counts by direction and top/bottom products
        """
        df = self.calculate_all_products(save_to_db=False)
        
        if df.empty:
            return {"error": "No data available"}
        
        summary = {
            "total_products": len(df),
            "rising_count": len(df[df['direction'] == 'rising']),
            "stable_count": len(df[df['direction'] == 'stable']),
            "falling_count": len(df[df['direction'] == 'falling']),
            "avg_demand_index": round(df['index_value'].mean(), 1),
            "top_3": df.head(3)[['product_name', 'index_value', 'direction']].to_dict('records'),
            "bottom_3": df.tail(3)[['product_name', 'index_value', 'direction']].to_dict('records'),
        }
        
        return summary


# Create singleton instance
demand_calculator = DemandIndexCalculator()


# =============================================================================
# CLI / Test
# =============================================================================
if __name__ == "__main__":
    print("=" * 60)
    print("📊 Demand Index Calculator - Demo")
    print("=" * 60)
    
    # Calculate for all products
    print("\nCalculating demand index for all products...")
    results = demand_calculator.calculate_all_products(save_to_db=False)
    
    if not results.empty:
        print("\n📱 Demand Index Results:")
        print("-" * 60)
        for _, row in results.iterrows():
            direction_emoji = {"rising": "📈", "stable": "➡️", "falling": "📉"}.get(row['direction'], "❓")
            print(f"  {direction_emoji} {row['product_name']}: {row['index_value']:.1f} ({row['direction']})")
        print("-" * 60)
        
        print("\n📊 Summary:")
        summary = demand_calculator.get_demand_summary()
        print(f"  Average Index: {summary.get('avg_demand_index', 'N/A')}")
        print(f"  Rising: {summary.get('rising_count', 0)}")
        print(f"  Stable: {summary.get('stable_count', 0)}")
        print(f"  Falling: {summary.get('falling_count', 0)}")
    else:
        print("\n⚠️ No data available. Run data collection first!")
    
    print("\n" + "=" * 60)
