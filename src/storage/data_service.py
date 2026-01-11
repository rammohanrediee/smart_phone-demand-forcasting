"""
Data Service Layer - Business Logic for Data Operations

Provides high-level methods to:
- Store Google Trends data
- Store Amazon data
- Retrieve historical data
- Calculate demand metrics
"""
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd

from src.storage.database import get_db_session
from src.storage.models import Product, DailySnapshot, TrendsData, DemandIndex
from src.utils.logger import get_logger

logger = get_logger("data_service")


class DataService:
    """
    High-level data operations for the forecasting system.
    Abstracts database operations behind simple methods.
    """
    
    # =========================================================================
    # PRODUCT OPERATIONS
    # =========================================================================
    
    def get_all_products(self) -> List[Product]:
        """Get all tracked phone models."""
        with get_db_session() as session:
            products = session.query(Product).all()
            # Detach from session for use outside
            for p in products:
                session.expunge(p)
            return products
    
    def get_product_by_id(self, product_id: int) -> Optional[Product]:
        """Get a specific product by ID."""
        with get_db_session() as session:
            product = session.query(Product).filter(Product.id == product_id).first()
            if product:
                session.expunge(product)
            return product
    
    def get_product_by_name(self, name: str) -> Optional[Product]:
        """Get a product by name (case-insensitive partial match)."""
        with get_db_session() as session:
            product = session.query(Product).filter(
                Product.name.ilike(f"%{name}%")
            ).first()
            if product:
                session.expunge(product)
            return product
    
    # =========================================================================
    # GOOGLE TRENDS OPERATIONS
    # =========================================================================
    
    def store_trends_data(
        self,
        product_id: int,
        trends_df: pd.DataFrame,
        column_name: str = None
    ) -> int:
        """
        Store Google Trends data for a product.
        
        Args:
            product_id: ID of the product
            trends_df: DataFrame with date index and interest values
            column_name: Column name in DataFrame (uses first if not specified)
        
        Returns:
            Number of records inserted
        """
        if trends_df is None or trends_df.empty:
            logger.warning(f"No trends data to store for product {product_id}")
            return 0
        
        column = column_name or trends_df.columns[0]
        inserted = 0
        
        with get_db_session() as session:
            for idx, row in trends_df.iterrows():
                # Convert index to date
                trend_date = idx.date() if hasattr(idx, 'date') else idx
                interest_value = int(row[column])
                
                # Check if entry exists
                existing = session.query(TrendsData).filter(
                    TrendsData.product_id == product_id,
                    TrendsData.date == trend_date
                ).first()
                
                if existing:
                    # Update existing
                    existing.search_interest = interest_value
                    existing.collected_at = datetime.utcnow()
                else:
                    # Insert new
                    entry = TrendsData(
                        product_id=product_id,
                        date=trend_date,
                        search_interest=interest_value
                    )
                    session.add(entry)
                    inserted += 1
        
        logger.info(f"Stored {inserted} new trends records for product {product_id}")
        return inserted
    
    def get_trends_history(
        self,
        product_id: int,
        days: int = 90
    ) -> pd.DataFrame:
        """
        Get historical trends data for a product.
        
        Args:
            product_id: ID of the product
            days: Number of days of history to retrieve
        
        Returns:
            DataFrame with date index and search_interest column
        """
        start_date = date.today() - timedelta(days=days)
        
        with get_db_session() as session:
            records = session.query(TrendsData).filter(
                TrendsData.product_id == product_id,
                TrendsData.date >= start_date
            ).order_by(TrendsData.date).all()
            
            if not records:
                return pd.DataFrame()
            
            data = [{"date": r.date, "search_interest": r.search_interest} for r in records]
            df = pd.DataFrame(data)
            df.set_index("date", inplace=True)
            return df
    
    # =========================================================================
    # AMAZON SNAPSHOT OPERATIONS
    # =========================================================================
    
    def store_daily_snapshot(
        self,
        product_id: int,
        snapshot_date: date,
        price: float = None,
        list_price: float = None,
        rating: float = None,
        review_count: int = None,
        category_rank: int = None,
        availability: str = None
    ) -> bool:
        """
        Store a daily Amazon snapshot for a product.
        
        Returns:
            True if successful, False otherwise
        """
        # Calculate discount percentage
        discount_pct = None
        if price and list_price and list_price > 0:
            discount_pct = ((list_price - price) / list_price) * 100
        
        with get_db_session() as session:
            # Check if entry exists
            existing = session.query(DailySnapshot).filter(
                DailySnapshot.product_id == product_id,
                DailySnapshot.date == snapshot_date
            ).first()
            
            if existing:
                # Update existing
                existing.price = price
                existing.list_price = list_price
                existing.discount_pct = discount_pct
                existing.rating = rating
                existing.review_count = review_count
                existing.category_rank = category_rank
                existing.availability = availability
                existing.collected_at = datetime.utcnow()
                logger.info(f"Updated snapshot for product {product_id} on {snapshot_date}")
            else:
                # Insert new
                snapshot = DailySnapshot(
                    product_id=product_id,
                    date=snapshot_date,
                    price=price,
                    list_price=list_price,
                    discount_pct=discount_pct,
                    rating=rating,
                    review_count=review_count,
                    category_rank=category_rank,
                    availability=availability
                )
                session.add(snapshot)
                logger.info(f"Created snapshot for product {product_id} on {snapshot_date}")
        
        return True
    
    def get_snapshot_history(
        self,
        product_id: int,
        days: int = 90
    ) -> pd.DataFrame:
        """Get historical Amazon snapshots for a product."""
        start_date = date.today() - timedelta(days=days)
        
        with get_db_session() as session:
            records = session.query(DailySnapshot).filter(
                DailySnapshot.product_id == product_id,
                DailySnapshot.date >= start_date
            ).order_by(DailySnapshot.date).all()
            
            if not records:
                return pd.DataFrame()
            
            data = [{
                "date": r.date,
                "price": r.price,
                "list_price": r.list_price,
                "discount_pct": r.discount_pct,
                "rating": r.rating,
                "review_count": r.review_count,
                "category_rank": r.category_rank
            } for r in records]
            
            df = pd.DataFrame(data)
            df.set_index("date", inplace=True)
            return df
    
    # =========================================================================
    # DEMAND INDEX OPERATIONS
    # =========================================================================
    
    def store_demand_index(
        self,
        product_id: int,
        index_date: date,
        index_value: float,
        direction: str,
        confidence: float = None,
        component_scores: Dict[str, float] = None
    ) -> bool:
        """Store calculated demand index for a product."""
        
        with get_db_session() as session:
            # Check if entry exists
            existing = session.query(DemandIndex).filter(
                DemandIndex.product_id == product_id,
                DemandIndex.date == index_date
            ).first()
            
            scores = component_scores or {}
            
            if existing:
                existing.index_value = index_value
                existing.direction = direction
                existing.confidence = confidence
                existing.search_score = scores.get("search")
                existing.price_score = scores.get("price")
                existing.review_score = scores.get("review")
                existing.rating_score = scores.get("rating")
                existing.rank_score = scores.get("rank")
                existing.calculated_at = datetime.utcnow()
            else:
                entry = DemandIndex(
                    product_id=product_id,
                    date=index_date,
                    index_value=index_value,
                    direction=direction,
                    confidence=confidence,
                    search_score=scores.get("search"),
                    price_score=scores.get("price"),
                    review_score=scores.get("review"),
                    rating_score=scores.get("rating"),
                    rank_score=scores.get("rank")
                )
                session.add(entry)
        
        return True
    
    def get_demand_index_history(
        self,
        product_id: int,
        days: int = 90
    ) -> pd.DataFrame:
        """Get historical demand index for a product."""
        start_date = date.today() - timedelta(days=days)
        
        with get_db_session() as session:
            records = session.query(DemandIndex).filter(
                DemandIndex.product_id == product_id,
                DemandIndex.date >= start_date
            ).order_by(DemandIndex.date).all()
            
            if not records:
                return pd.DataFrame()
            
            data = [{
                "date": r.date,
                "index_value": r.index_value,
                "direction": r.direction,
                "confidence": r.confidence
            } for r in records]
            
            df = pd.DataFrame(data)
            df.set_index("date", inplace=True)
            return df
    
    def get_latest_demand_status(self) -> pd.DataFrame:
        """
        Get the latest demand status for all products.
        Useful for dashboard overview.
        """
        with get_db_session() as session:
            # Subquery to get latest date per product
            from sqlalchemy import func
            
            subq = session.query(
                DemandIndex.product_id,
                func.max(DemandIndex.date).label("max_date")
            ).group_by(DemandIndex.product_id).subquery()
            
            # Join to get full records
            records = session.query(DemandIndex, Product).join(
                subq,
                (DemandIndex.product_id == subq.c.product_id) &
                (DemandIndex.date == subq.c.max_date)
            ).join(Product).all()
            
            if not records:
                return pd.DataFrame()
            
            data = [{
                "product_id": idx.product_id,
                "product_name": prod.name,
                "brand": prod.brand,
                "series": prod.series,
                "date": idx.date,
                "index_value": idx.index_value,
                "direction": idx.direction,
                "confidence": idx.confidence
            } for idx, prod in records]
            
            return pd.DataFrame(data)


# Create a singleton instance
data_service = DataService()
