"""
Google Trends Data Collector for Smartphone Demand Forecasting

This module collects search interest data from Google Trends for all phone models.
It tracks how often people search for each phone, which indicates consumer interest.
"""
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd

try:
    from pytrends.request import TrendReq
except ImportError:
    raise ImportError("Please install pytrends: pip install pytrends")

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from config.settings import PHONE_MODELS, TRENDS_CONFIG
from src.utils.logger import get_logger

logger = get_logger("trends_collector")


class GoogleTrendsCollector:
    """
    Collects Google Trends data for smartphone models.
    
    Tracks search interest over time (0-100 scale) which indicates
    how popular each phone is in people's minds.
    """
    
    def __init__(self, geo: str = None, timeframe: str = None):
        """
        Initialize the Google Trends collector.
        
        Args:
            geo: Geographic location (default: from config, e.g., 'IN' for India)
            timeframe: Time range for trends (default: from config, e.g., 'today 3-m')
        """
        self.geo = geo or TRENDS_CONFIG.get("geo", "IN")
        self.timeframe = timeframe or TRENDS_CONFIG.get("timeframe", "today 3-m")
        self.language = TRENDS_CONFIG.get("language", "en-US")
        
        # Initialize pytrends with minimal parameters for compatibility
        self.pytrends = TrendReq(
            hl=self.language,
            tz=330  # IST timezone offset (5.5 hours = 330 minutes)
        )
        
        logger.info(f"Initialized GoogleTrendsCollector for geo={self.geo}, timeframe={self.timeframe}")
    
    def get_search_interest(
        self,
        keywords: List[str],
        category: int = 0,
        max_retries: int = 3
    ) -> Optional[pd.DataFrame]:
        """
        Get search interest over time for given keywords.
        
        Google Trends returns values from 0-100, where 100 is peak popularity.
        
        Args:
            keywords: List of search terms (max 5 at a time)
            category: Google Trends category (0 = all categories)
            max_retries: Number of retry attempts for rate limiting
        
        Returns:
            DataFrame with date index and columns for each keyword
        """
        if len(keywords) > 5:
            logger.warning("Google Trends allows max 5 keywords at once. Using first 5.")
            keywords = keywords[:5]
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Fetching trends for: {keywords} (attempt {attempt + 1}/{max_retries})")
                
                # Build payload
                self.pytrends.build_payload(
                    kw_list=keywords,
                    cat=category,
                    timeframe=self.timeframe,
                    geo=self.geo
                )
                
                # Get interest over time
                interest_df = self.pytrends.interest_over_time()
                
                if interest_df.empty:
                    logger.warning(f"No data returned for keywords: {keywords}")
                    return None
                
                # Remove 'isPartial' column if present
                if 'isPartial' in interest_df.columns:
                    interest_df = interest_df.drop(columns=['isPartial'])
                
                logger.info(f"Retrieved {len(interest_df)} data points for {len(keywords)} keywords")
                return interest_df
                
            except Exception as e:
                error_msg = str(e)
                if "429" in error_msg:
                    # Rate limited - wait with exponential backoff
                    wait_time = (2 ** attempt) * 10  # 10s, 20s, 40s
                    logger.warning(f"Rate limited (429). Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Error fetching trends data: {e}")
                    return None
        
        logger.error(f"Failed after {max_retries} attempts")
        return None
    
    def collect_all_phones(self, batch_delay: float = 2.0) -> Dict[str, pd.DataFrame]:
        """
        Collect Google Trends data for all phone models.
        
        Since Google Trends limits to 5 keywords per request, we batch them
        and add delays to avoid rate limiting.
        
        Args:
            batch_delay: Seconds to wait between API calls
        
        Returns:
            Dictionary mapping phone_id to DataFrame with trends data
        """
        results = {}
        
        # Get search terms for each phone
        phone_keywords = {
            phone_id: config["search_term"]
            for phone_id, config in PHONE_MODELS.items()
        }
        
        # Process each phone individually for accurate comparison
        for phone_id, search_term in phone_keywords.items():
            logger.info(f"Collecting trends for {phone_id}: '{search_term}'")
            
            try:
                df = self.get_search_interest([search_term])
                
                if df is not None and not df.empty:
                    # Rename column to phone_id for consistency
                    df.columns = [phone_id]
                    results[phone_id] = df
                    logger.info(f"✓ Collected data for {phone_id}")
                else:
                    logger.warning(f"✗ No data for {phone_id}")
                
                # Rate limiting delay
                time.sleep(batch_delay)
                
            except Exception as e:
                logger.error(f"Error collecting {phone_id}: {e}")
                time.sleep(batch_delay)
        
        return results
    
    def get_comparison_data(self, phone_ids: List[str] = None) -> Optional[pd.DataFrame]:
        """
        Compare search interest between multiple phones.
        
        This allows direct comparison since all values are relative
        to the same scale within one request.
        
        Args:
            phone_ids: List of phone IDs to compare (max 5)
        
        Returns:
            DataFrame with date index and columns for each phone
        """
        if phone_ids is None:
            # Default: compare flagships
            phone_ids = ["iphone_16_pro", "galaxy_s25_ultra", "galaxy_a56"]
        
        if len(phone_ids) > 5:
            logger.warning("Can only compare 5 phones at once. Using first 5.")
            phone_ids = phone_ids[:5]
        
        keywords = [
            PHONE_MODELS[pid]["search_term"]
            for pid in phone_ids
            if pid in PHONE_MODELS
        ]
        
        df = self.get_search_interest(keywords)
        
        if df is not None:
            # Rename columns to phone IDs
            df.columns = phone_ids[:len(df.columns)]
        
        return df
    
    def get_latest_interest(self) -> Dict[str, int]:
        """
        Get the most recent search interest value for each phone.
        
        Returns:
            Dictionary mapping phone_id to latest interest score (0-100)
        """
        latest = {}
        results = self.collect_all_phones()
        
        for phone_id, df in results.items():
            if df is not None and not df.empty:
                # Get the most recent value
                latest[phone_id] = int(df.iloc[-1].values[0])
        
        return latest
    
    def save_to_csv(self, output_dir: str = "data/raw") -> str:
        """
        Collect all trends data and save to CSV file.
        
        Args:
            output_dir: Directory to save the CSV file
        
        Returns:
            Path to the saved CSV file
        """
        # Create output directory if needed
        os.makedirs(output_dir, exist_ok=True)
        
        # Collect all data
        results = self.collect_all_phones()
        
        if not results:
            logger.error("No data collected!")
            return None
        
        # Combine all dataframes
        combined_df = pd.concat(results.values(), axis=1)
        
        # Save with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"google_trends_{timestamp}.csv"
        filepath = os.path.join(output_dir, filename)
        
        combined_df.to_csv(filepath)
        logger.info(f"Saved trends data to {filepath}")
        
        return filepath


# =============================================================================
# QUICK TEST / DEMO
# =============================================================================
if __name__ == "__main__":
    print("=" * 60)
    print("📊 Google Trends Collector - Demo")
    print("=" * 60)
    
    # Initialize collector
    collector = GoogleTrendsCollector()
    
    # Test with a single phone first
    print("\n🔍 Testing with iPhone 16 Pro...")
    test_df = collector.get_search_interest(["iPhone 16 Pro"])
    
    if test_df is not None:
        print(f"\n✅ Successfully retrieved {len(test_df)} data points!")
        print("\nLast 5 days of search interest:")
        print(test_df.tail())
        
        # Show summary stats
        print("\n📈 Summary Statistics:")
        print(f"  - Average Interest: {test_df['iPhone 16 Pro'].mean():.1f}")
        print(f"  - Max Interest: {test_df['iPhone 16 Pro'].max()}")
        print(f"  - Min Interest: {test_df['iPhone 16 Pro'].min()}")
        print(f"  - Latest Interest: {test_df['iPhone 16 Pro'].iloc[-1]}")
    else:
        print("❌ Failed to retrieve data. Check your internet connection.")
    
    print("\n" + "=" * 60)
    print("💡 To collect all phones, run: collector.collect_all_phones()")
    print("💡 To save to CSV, run: collector.save_to_csv()")
    print("=" * 60)
