"""
SQLAlchemy Models for Smartphone Demand Forecasting

Defines the database schema for:
- Products: Phone models being tracked
- DailySnapshots: Daily Amazon data (price, ratings, reviews, rank)
- TrendsData: Google Trends search interest
- DemandIndex: Calculated demand scores and predictions
"""
from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, Float, Date, DateTime, 
    ForeignKey, Text, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from src.storage.database import Base


class Product(Base):
    """
    Phone models being tracked.
    Each product has a unique identifier and metadata.
    """
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)  # e.g., "iPhone 16 Pro Max"
    brand = Column(String(50), nullable=False)  # "Apple" or "Samsung"
    series = Column(String(50), nullable=False)  # "iPhone 16", "Galaxy S25", "Galaxy A"
    model = Column(String(50))  # "Pro Max", "Ultra", "A56"
    asin = Column(String(20), unique=True)  # Amazon Standard Identification Number
    search_term = Column(String(100))  # Google Trends search term
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    daily_snapshots = relationship("DailySnapshot", back_populates="product", cascade="all, delete-orphan")
    trends_data = relationship("TrendsData", back_populates="product", cascade="all, delete-orphan")
    demand_indices = relationship("DemandIndex", back_populates="product", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Product(id={self.id}, name='{self.name}', brand='{self.brand}')>"


class DailySnapshot(Base):
    """
    Daily data snapshot from Amazon.
    Captures price, ratings, reviews, and category rank.
    """
    __tablename__ = "daily_snapshots"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    date = Column(Date, nullable=False)
    
    # Amazon data points
    price = Column(Float)  # Current price
    list_price = Column(Float)  # Original MSRP
    discount_pct = Column(Float)  # Discount percentage
    rating = Column(Float)  # Average star rating (1-5)
    review_count = Column(Integer)  # Total number of reviews
    category_rank = Column(Integer)  # Best Sellers Rank
    availability = Column(String(50))  # "In Stock", "Out of Stock", etc.
    
    collected_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    product = relationship("Product", back_populates="daily_snapshots")
    
    # Ensure one snapshot per product per day
    __table_args__ = (
        UniqueConstraint('product_id', 'date', name='uq_product_date_snapshot'),
        Index('ix_daily_snapshot_date', 'date'),
    )
    
    def __repr__(self):
        return f"<DailySnapshot(product_id={self.product_id}, date={self.date}, price={self.price})>"


class TrendsData(Base):
    """
    Google Trends search interest data.
    Values range from 0-100 where 100 is peak popularity.
    """
    __tablename__ = "trends_data"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    date = Column(Date, nullable=False)
    
    search_interest = Column(Integer)  # 0-100 scale
    
    collected_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    product = relationship("Product", back_populates="trends_data")
    
    # Ensure one entry per product per day
    __table_args__ = (
        UniqueConstraint('product_id', 'date', name='uq_product_date_trends'),
        Index('ix_trends_date', 'date'),
    )
    
    def __repr__(self):
        return f"<TrendsData(product_id={self.product_id}, date={self.date}, interest={self.search_interest})>"


class DemandIndex(Base):
    """
    Calculated demand index and predictions.
    This is the main output of the forecasting system.
    """
    __tablename__ = "demand_index"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    date = Column(Date, nullable=False)
    
    # Demand metrics
    index_value = Column(Float)  # Composite demand score (0-100)
    direction = Column(String(20))  # "rising", "stable", "falling"
    confidence = Column(Float)  # Model confidence (0-1)
    
    # Component scores (for explainability)
    search_score = Column(Float)  # Normalized Google Trends
    price_score = Column(Float)  # Price competitiveness
    review_score = Column(Float)  # Review momentum
    rating_score = Column(Float)  # Rating stability
    rank_score = Column(Float)  # Category rank
    
    calculated_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    product = relationship("Product", back_populates="demand_indices")
    
    # Ensure one index per product per day
    __table_args__ = (
        UniqueConstraint('product_id', 'date', name='uq_product_date_index'),
        Index('ix_demand_index_date', 'date'),
    )
    
    def __repr__(self):
        return f"<DemandIndex(product_id={self.product_id}, date={self.date}, index={self.index_value}, direction='{self.direction}')>"
