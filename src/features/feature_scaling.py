"""
Feature Scaling and Normalization Utilities

Provides standardized scaling methods for demand signals:
- Min-Max normalization (0-100 scale)
- Z-score standardization
- Rolling window normalization
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from sklearn.preprocessing import MinMaxScaler, StandardScaler

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.utils.logger import get_logger

logger = get_logger("feature_scaling")


class FeatureScaler:
    """
    Handles normalization and scaling of demand features.
    All features are scaled to 0-100 range for consistency.
    """
    
    def __init__(self):
        self.scalers: Dict[str, MinMaxScaler] = {}
    
    def normalize_to_100(
        self,
        values: pd.Series,
        feature_min: float = None,
        feature_max: float = None
    ) -> pd.Series:
        """
        Normalize values to 0-100 scale.
        
        Args:
            values: Series of values to normalize
            feature_min: Optional minimum (uses data min if not specified)
            feature_max: Optional maximum (uses data max if not specified)
        
        Returns:
            Normalized series (0-100 scale)
        """
        if values.empty:
            return values
        
        min_val = feature_min if feature_min is not None else values.min()
        max_val = feature_max if feature_max is not None else values.max()
        
        if max_val == min_val:
            return pd.Series([50.0] * len(values), index=values.index)
        
        normalized = ((values - min_val) / (max_val - min_val)) * 100
        return normalized.clip(0, 100)
    
    def normalize_search_interest(self, interest: pd.Series) -> pd.Series:
        """
        Normalize Google Trends search interest.
        Already 0-100, but we ensure consistency.
        """
        return interest.clip(0, 100).astype(float)
    
    def normalize_price_score(
        self,
        current_price: pd.Series,
        list_price: pd.Series
    ) -> pd.Series:
        """
        Calculate price competitiveness score.
        Higher score = better value (more discount or lower relative price).
        
        Returns: 0-100 score where 100 = best value
        """
        if current_price.empty or list_price.empty:
            return pd.Series(dtype=float)
        
        # Calculate discount percentage
        discount_pct = ((list_price - current_price) / list_price) * 100
        discount_pct = discount_pct.clip(0, 100)
        
        # Higher discount = higher score
        price_score = self.normalize_to_100(discount_pct, 0, 50)  # Cap at 50% discount
        
        return price_score
    
    def normalize_rating_score(self, ratings: pd.Series) -> pd.Series:
        """
        Normalize product ratings (typically 1-5 scale).
        
        Returns: 0-100 score where 100 = 5 stars
        """
        # Convert 1-5 to 0-100
        normalized = ((ratings - 1) / 4) * 100
        return normalized.clip(0, 100)
    
    def normalize_review_momentum(
        self,
        review_counts: pd.Series,
        window: int = 7
    ) -> pd.Series:
        """
        Calculate review momentum - rate of new reviews.
        Measures customer engagement velocity.
        
        Args:
            review_counts: Series of cumulative review counts
            window: Days to calculate momentum over
        
        Returns: 0-100 score where 100 = high review velocity
        """
        if len(review_counts) < 2:
            return pd.Series([50.0] * len(review_counts), index=review_counts.index)
        
        # Calculate daily new reviews
        daily_new = review_counts.diff().clip(lower=0)
        
        # Rolling average of new reviews
        momentum = daily_new.rolling(window=window, min_periods=1).mean()
        
        # Normalize to 0-100 (assuming max 100 reviews/day is exceptional)
        normalized = self.normalize_to_100(momentum, 0, 100)
        
        return normalized.fillna(50)
    
    def normalize_rank_score(
        self,
        ranks: pd.Series,
        category_max: int = 1000
    ) -> pd.Series:
        """
        Normalize category rank to score.
        Lower rank = higher score (rank 1 is best).
        
        Args:
            ranks: Series of category ranks
            category_max: Maximum rank to consider (default 1000)
        
        Returns: 0-100 score where 100 = rank #1
        """
        if ranks.empty:
            return ranks
        
        # Cap ranks at max
        capped_ranks = ranks.clip(upper=category_max)
        
        # Invert and normalize (rank 1 -> 100, rank 1000 -> 0)
        inverted = category_max - capped_ranks + 1
        normalized = self.normalize_to_100(inverted, 1, category_max)
        
        return normalized
    
    def calculate_trend_direction(
        self,
        values: pd.Series,
        window: int = 7,
        threshold: float = 5.0
    ) -> pd.Series:
        """
        Determine trend direction based on rolling change.
        
        Args:
            values: Series of values (already normalized)
            window: Days to look back
            threshold: Minimum change % to be considered rising/falling
        
        Returns: Series with 'rising', 'stable', or 'falling'
        """
        if len(values) < window:
            return pd.Series(['stable'] * len(values), index=values.index)
        
        # Calculate percentage change over window
        pct_change = ((values - values.shift(window)) / values.shift(window)) * 100
        
        # Classify direction
        def classify(change):
            if pd.isna(change):
                return 'stable'
            elif change > threshold:
                return 'rising'
            elif change < -threshold:
                return 'falling'
            else:
                return 'stable'
        
        return pct_change.apply(classify)
    
    def calculate_confidence(
        self,
        data_points: int,
        data_completeness: float,
        trend_consistency: float
    ) -> float:
        """
        Calculate confidence score for predictions.
        
        Args:
            data_points: Number of data points available
            data_completeness: Fraction of expected data present (0-1)
            trend_consistency: How consistent the trend is (0-1)
        
        Returns: Confidence score 0-1
        """
        # Weight factors
        points_weight = min(data_points / 30, 1.0) * 0.3  # 30 days = full weight
        completeness_weight = data_completeness * 0.4
        consistency_weight = trend_consistency * 0.3
        
        confidence = points_weight + completeness_weight + consistency_weight
        return round(confidence, 2)


# Create singleton instance
feature_scaler = FeatureScaler()
